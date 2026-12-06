"""Yalnızca uygulama ve kurulum dosyalarını dağıtım arşivine koyar."""
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = [ROOT / "app.py", ROOT / "requirements.txt", ROOT / "data/demo.json", ROOT / "scripts/send_orders.py"]
for directory in ("static", "templates", "deploy/iaas"):
    FILES.extend(path for path in (ROOT / directory).rglob("*")
                 if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc")

target = ROOT / "dist/bulut-market-iaas.tar.gz"
target.parent.mkdir(exist_ok=True)
with tarfile.open(target, "w:gz") as archive:
    for path in sorted(FILES):
        archive.add(path, arcname=path.relative_to(ROOT), recursive=False)
print(f"Hazır: {target} ({target.stat().st_size:,} bayt)")
