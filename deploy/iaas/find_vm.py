"""Cloud Shell'de SKU uygunluğunu bölge ve gerçek aile kotasıyla eşleştirir."""
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REGIONS = ["italynorth", "denmarkeast", "switzerlandnorth", "polandcentral", "germanywestcentral"]


def quota_for(region):
    result = subprocess.run(["az", "vm", "list-usage", "-l", region, "-o", "json"],
                            check=True, capture_output=True, text=True)
    records = json.loads(result.stdout)
    return region, {row["name"]["value"].lower(): row for row in records}


def main():
    skus = json.loads(Path("/tmp/bulut-all-skus.json").read_text())
    with ThreadPoolExecutor(max_workers=5) as pool:
        quotas = dict(pool.map(quota_for, REGIONS))
    candidates = []
    for sku in skus:
        if sku.get("resourceType") != "virtualMachines":
            continue
        caps = {row["name"]: row["value"] for row in sku.get("capabilities", [])}
        cpu = float(caps.get("vCPUs", "999"))
        ram = float(caps.get("MemoryGB", "0"))
        if not (1 <= cpu <= 2 and 1 <= ram <= 16):
            continue
        for location in sku.get("locations", []):
            region = location.lower()
            if region not in quotas:
                continue
            restrictions = sku.get("restrictions", [])
            location_denied = any(
                item.get("type", "").lower() == "location"
                and region in [value.lower() for value in item.get("restrictionInfo", {}).get("locations", item.get("values", []))]
                for item in restrictions)
            if location_denied:
                continue
            zones = set()
            for info in sku.get("locationInfo", []):
                if info.get("location", "").lower() == region:
                    zones.update(info.get("zones", []))
            denied_zones = set()
            for item in restrictions:
                info = item.get("restrictionInfo", {})
                if item.get("type", "").lower() == "zone" and region in [value.lower() for value in info.get("locations", [])]:
                    denied_zones.update(info.get("zones", []))
            allowed_zones = sorted(zones - denied_zones)
            if denied_zones and not allowed_zones:
                continue
            quota = quotas[region].get(sku.get("family", "").lower())
            if not quota or float(quota["limit"]) - float(quota["currentValue"]) < cpu:
                continue
            candidates.append({"region": region, "name": sku["name"], "family": sku["family"],
                "cpu": cpu, "ram": ram, "architecture": caps.get("CpuArchitectureType", "x64"),
                "generation": caps.get("HyperVGenerations", ""),
                "zones": allowed_zones,
                "family_quota": quota["limit"], "used": quota["currentValue"]})
    candidates.sort(key=lambda item: (item["cpu"], item["ram"], item["name"], item["region"]))
    Path("/tmp/bulut-vm-candidates.json").write_text(json.dumps(candidates, indent=2))
    print(f"\nUygun aday sayısı: {len(candidates)}")
    if candidates:
        print(f"{'Bölge':22} {'VM boyutu':27} {'CPU':>3} {'RAM':>5} {'Mimari':8} {'Nesil':8} Alanlar")
        for item in candidates[:12]:
            print(f"{item['region']:22} {item['name']:27} {item['cpu']:3g} {item['ram']:5g} "
                  f"{item['architecture']:8} {item['generation']:8} {','.join(item['zones']) or '-'}")
        print("Tam liste: /tmp/bulut-vm-candidates.json")
    print("Bölgesel toplam çekirdek kotaları:")
    for region, rows in quotas.items():
        for key, row in rows.items():
            if key in ("cores", "totalregionalvcpus"):
                print(f"  {region}: kullanılan {row['currentValue']}, kota {row['limit']}")


if __name__ == "__main__":
    main()
