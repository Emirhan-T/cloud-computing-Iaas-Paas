"""Excel'in küçük bir bölümünden tekrar üretilebilir demo verisi hazırlar."""
import json
import re
from collections import Counter
from decimal import Decimal
from itertools import islice
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parents[1]


def category(name):
    name = name.upper()
    if "HOT WATER BOTTLE" in name or "HOTTIE" in name or "HAND WARMER" in name:
        return "Ev & Yaşam"
    if any(word in name for word in ("BAG", "SHOPPER", "PURSE")):
        return "Çanta & Aksesuar"
    if any(word in name for word in ("CUP", "MUG", "CAKE", "PLATE", "BOWL", "LUNCH", "TEA", "BOTTLE", "JAM", "POPCORN")):
        return "Mutfak"
    return "Ev & Yaşam"


def main():
    workbook = openpyxl.load_workbook(ROOT / "data/online_retail_II.xlsx", read_only=True, data_only=True)
    sheet = workbook["Year 2010-2011"]
    rows = []
    for row_number, row in enumerate(islice(sheet.values, 1, 12001), start=2):
        invoice, code, description, quantity, date, price, customer, country = row
        code = str(code).strip()
        if (str(invoice).upper().startswith("C") or not re.fullmatch(r"\d{5}[A-Za-z]?", code)
                or not description or not isinstance(quantity, (int, float)) or quantity <= 0
                or not isinstance(price, (int, float)) or price <= 0 or not date):
            continue
        rows.append({"invoice": str(invoice), "code": code, "name": str(description).strip(),
                     "quantity": int(quantity), "unit_cents": int((Decimal(str(price)) * 100).quantize(Decimal("1"))),
                     "date": date.isoformat(), "country": country or "Bilinmiyor", "row": row_number})
    workbook.close()
    selected = {code for code, _ in Counter(row["code"] for row in rows).most_common(24)}
    invoices = {}
    products = {}
    for row in sorted(rows, key=lambda item: (item["date"], item["invoice"], item["row"])):
        if row["code"] not in selected:
            continue
        products.setdefault(row["code"], {"id": row["code"], "name": row["name"],
            "category": category(row["name"]), "price_cents": row["unit_cents"]})
        invoice = invoices.setdefault(row["invoice"], {"invoice": row["invoice"],
            "source_date": row["date"], "country": row["country"], "items": []})
        invoice["items"].append({"product_id": row["code"], "quantity": row["quantity"],
                                  "unit_cents": row["unit_cents"]})
    events = list(invoices.values())[:120]
    demand = Counter()
    for event in events:
        for item in event["items"]:
            demand[item["product_id"]] += item["quantity"]
    for product in products.values():
        product["initial_stock"] = max(200, demand[product["id"]] + 50)
    result = {"source": "Online Retail II / Year 2010-2011", "currency": "GBP",
              "note": "İlk 12.000 satırdan seçilen 24 ürünün bulunduğu en fazla 120 faturanın ilgili kalemleri. Tam tarihsel fatura toplamı değildir. Stoklar demo için üretilmiştir.",
              "products": list(products.values()), "events": events}
    target = ROOT / "data/demo.json"
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Hazır: {len(products)} ürün, {len(events)} örnek sipariş → {target}")


if __name__ == "__main__":
    main()
