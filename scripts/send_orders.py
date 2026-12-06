"""Excel örnek siparişlerini ayrı süreçten gerçek HTTP POST ile gönderir."""
import argparse
import json
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]


def request_json(url, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = Request(url, data=data, headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=15) as response:
        return response.status, json.load(response)


def send_next(url, events):
    _, state = request_json(url + "/api/state")
    sim = state["simulation"]
    if not sim["running"] or sim["position"] >= len(events):
        return False
    event = events[sim["position"]]
    status, result = request_json(url + "/api/ingest", event)
    print(f"POST /api/ingest → HTTP {status} | Fatura {event['invoice']} | Sipariş #{result['id']}", flush=True)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--interval", type=float, default=3)
    args = parser.parse_args()
    if args.interval <= 0:
        parser.error("--interval sıfırdan büyük olmalı")
    url = args.url.rstrip("/")
    events = json.loads((ROOT / "data/demo.json").read_text())["events"]
    print(f"Hedef: {url} | Panelden akışı başlatın. Durdurmak: Ctrl+C", flush=True)
    try:
        while True:
            try:
                send_next(url, events)
            except HTTPError as exc:
                print(f"HTTP {exc.code}: {exc.read().decode()[:300]}", flush=True)
            except (URLError, TimeoutError, OSError) as exc:
                print(f"Bağlantı hatası, tekrar denenecek: {exc}", flush=True)
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nGönderici durduruldu.")


if __name__ == "__main__":
    main()
