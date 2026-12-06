"""Bulut Market: tek süreçli, küçük IaaS → PaaS ders demosu."""
import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, jsonify, render_template, request
from sqlalchemy import Boolean, ForeignKey, Integer, String, create_engine, delete, func, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

ROOT = Path(__file__).resolve().parent


class Base(DeclarativeBase):
    pass


class Product(Base):
    __tablename__ = "products"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(240))
    category: Mapped[str] = mapped_column(String(64))
    price_cents: Mapped[int] = mapped_column(Integer)
    stock: Mapped[int] = mapped_column(Integer)
    initial_stock: Mapped[int] = mapped_column(Integer)


class Order(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_key: Mapped[str] = mapped_column(String(96), unique=True)
    source: Mapped[str] = mapped_column(String(20))
    country: Mapped[str] = mapped_column(String(80))
    source_date: Mapped[str] = mapped_column(String(40))
    created_at: Mapped[str] = mapped_column(String(40))
    total_cents: Mapped[int] = mapped_column(Integer)


class OrderItem(Base):
    __tablename__ = "order_items"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"))
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"))
    quantity: Mapped[int] = mapped_column(Integer)
    unit_cents: Mapped[int] = mapped_column(Integer)


class Simulation(Base):
    __tablename__ = "simulation"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    running: Mapped[bool] = mapped_column(Boolean, default=False)
    position: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str] = mapped_column(String(300), default="")


def create_app(database_url=None):
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
    (ROOT / "instance").mkdir(exist_ok=True)
    database_url = database_url or os.environ.get("DATABASE_URL", f"sqlite:///{ROOT / 'instance/shop.db'}")
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql+psycopg://", 1)
    elif database_url.startswith("postgresql://"):
        database_url = database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    engine = create_engine(database_url, pool_pre_ping=True,
        connect_args={"check_same_thread": False} if database_url.startswith("sqlite") else {})
    Base.metadata.create_all(engine)
    dataset = json.loads((ROOT / "data/demo.json").read_text(encoding="utf-8"))
    lock = threading.RLock()
    with Session(engine) as session, session.begin():
        if session.get(Simulation, 1) is None:
            session.add(Simulation(id=1, running=False, position=0, error=""))
        for product in dataset["products"]:
            existing = session.get(Product, product["id"])
            if existing is None:
                session.add(Product(**{k: v for k, v in product.items() if k != "initial_stock"},
                                    initial_stock=product["initial_stock"], stock=product["initial_stock"]))
            else:
                existing.name = product["name"]
                existing.category = product["category"]
                existing.price_cents = product["price_cents"]

    def record_order(session, items, source, source_key, country, source_date):
        existing = session.scalar(select(Order).where(Order.source_key == source_key))
        if existing:
            return existing
        quantities = {}
        for item in items:
            product = session.get(Product, item["product_id"])
            if product is None:
                raise ValueError("Ürün bulunamadı.")
            quantities[product.id] = quantities.get(product.id, 0) + item["quantity"]
        for product_id, quantity in quantities.items():
            product = session.get(Product, product_id)
            if quantity > product.stock:
                raise ValueError(f"Yetersiz stok: {product.name}")
        total = sum(item["quantity"] * item["unit_cents"] for item in items)
        order = Order(source=source, source_key=source_key, country=country, source_date=source_date,
                      created_at=datetime.now(timezone.utc).isoformat(), total_cents=total)
        session.add(order)
        session.flush()
        for item in items:
            session.add(OrderItem(order_id=order.id, **item))
        for product_id, quantity in quantities.items():
            session.get(Product, product_id).stock -= quantity
        return order

    @app.post("/api/ingest")
    def ingest():
        # Demo endpoint: yalnızca kaynak dosyadaki sıradaki faturayı kabul eder.
        body = request.get_json(silent=True)
        if not isinstance(body, dict) or not isinstance(body.get("invoice"), str):
            return {"error": "Geçersiz fatura."}, 400
        with lock, Session(engine) as session, session.begin():
            existing = session.scalar(select(Order).where(Order.source_key == "excel:" + body["invoice"]))
            if existing:
                return {"id": existing.id, "duplicate": True}, 200
            sim = session.get(Simulation, 1)
            if not sim.running or sim.position >= len(dataset["events"]):
                return {"error": "Akış duraklatıldı veya tamamlandı."}, 409
            event = dataset["events"][sim.position]
            if body != event:
                return {"error": "Beklenen kaynak faturasıyla eşleşmiyor."}, 409
            try:
                order = record_order(session, event["items"], "simulation", "excel:" + event["invoice"],
                                     event["country"], event["source_date"])
            except ValueError as exc:
                return {"error": str(exc)}, 400
            sim.position += 1
            if sim.position >= len(dataset["events"]):
                sim.running = False
            return {"id": order.id, "duplicate": False}, 201

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/health")
    def health():
        with engine.connect() as connection:
            connection.execute(select(1))
        return {"status": "ok"}

    @app.get("/api/state")
    def state():
        with lock, Session(engine) as session:
            products = session.scalars(select(Product).order_by(Product.name)).all()
            orders = session.scalars(select(Order).order_by(Order.id.desc()).limit(15)).all()
            sim = session.get(Simulation, 1)
            top = session.execute(select(Product.name, func.sum(OrderItem.quantity).label("quantity"))
                .join(OrderItem, Product.id == OrderItem.product_id).group_by(Product.id, Product.name)
                .order_by(func.sum(OrderItem.quantity).desc()).limit(5)).all()
            payload = {"products": [{"id": p.id, "name": p.name, "category": p.category,
                "price_cents": p.price_cents, "stock": p.stock} for p in products],
                "orders": [{"id": o.id, "source_key": o.source_key, "source": o.source,
                    "country": o.country, "source_date": o.source_date, "created_at": o.created_at,
                    "total_cents": o.total_cents} for o in orders],
                "metrics": {"orders": session.scalar(select(func.count()).select_from(Order)),
                    "revenue_cents": session.scalar(select(func.coalesce(func.sum(Order.total_cents), 0))),
                    "units": session.scalar(select(func.coalesce(func.sum(OrderItem.quantity), 0))),
                    "stock": sum(p.stock for p in products)},
                "top_products": [{"name": name, "quantity": qty} for name, qty in top],
                "simulation": {"running": sim.running, "position": sim.position,
                    "total": len(dataset["events"]), "error": sim.error},
                "currency": "GBP"}
        response = jsonify(payload)
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.post("/api/orders")
    def checkout():
        body = request.get_json(silent=True)
        if not isinstance(body, dict) or not isinstance(body.get("items"), list) or not 1 <= len(body["items"]) <= 24:
            return {"error": "Sepet boş veya geçersiz."}, 400
        key = body.get("request_id")
        if not isinstance(key, str) or not 8 <= len(key) <= 64:
            return {"error": "Geçerli bir sipariş kimliği gerekli."}, 400
        try:
            with lock, Session(engine) as session, session.begin():
                existing = session.scalar(select(Order).where(Order.source_key == "web:" + key))
                if existing:
                    return {"id": existing.id, "total_cents": existing.total_cents}, 200
                items = []
                for item in body["items"]:
                    if not isinstance(item, dict) or not isinstance(item.get("product_id"), str):
                        raise ValueError("Geçersiz ürün.")
                    qty = item.get("quantity")
                    if type(qty) is not int or not 1 <= qty <= 999:
                        raise ValueError("Adet 1 ile 999 arasında tam sayı olmalı.")
                    product = session.get(Product, item["product_id"])
                    if product is None:
                        raise ValueError("Ürün bulunamadı.")
                    items.append({"product_id": product.id, "quantity": qty, "unit_cents": product.price_cents})
                order = record_order(session, items, "web", "web:" + key, "Türkiye", "")
                result = {"id": order.id, "total_cents": order.total_cents}
            return result, 201
        except ValueError as exc:
            return {"error": str(exc)}, 400

    @app.post("/api/simulation")
    def simulation():
        body = request.get_json(silent=True)
        action = body.get("action") if isinstance(body, dict) else None
        if action not in ("start", "pause", "reset"):
            return {"error": "Geçersiz işlem."}, 400
        with lock, Session(engine) as session, session.begin():
            sim = session.get(Simulation, 1)
            if action == "reset":
                session.execute(delete(OrderItem))
                session.execute(delete(Order))
                for product in session.scalars(select(Product)):
                    product.stock = product.initial_stock
                sim.running, sim.position, sim.error = False, 0, ""
            elif action == "pause":
                sim.running = False
            else:
                if sim.position >= len(dataset["events"]):
                    return {"error": "Akış tamamlandı. Yeniden başlatmak için demoyu sıfırlayın."}, 400
                sim.running, sim.error = True, ""
        return {"ok": True}

    app.extensions["demo"] = {"engine": engine}
    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=int(os.environ.get("PORT", "8000")), debug=False)
