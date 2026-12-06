"""App Service ZIP ve Cloud Shell hazırlık paketini üretir; sır içermez."""
import tarfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
files = [ROOT/'app.py', ROOT/'requirements.txt', ROOT/'data/demo.json', ROOT/'deploy/paas/startup.sh']
for directory in ['static', 'templates']:
    files.extend(p for p in (ROOT/directory).rglob('*') if p.is_file())
out = ROOT/'dist'
out.mkdir(exist_ok=True)
with zipfile.ZipFile(out/'bulut-market-paas-app.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    for p in files:
        z.write(p, p.relative_to(ROOT))
bundle = files + [ROOT/'scripts/send_orders.py', ROOT/'deploy/paas/check_cloud.py', ROOT/'deploy/paas/README.md', out/'bulut-market-paas-app.zip']
with tarfile.open(out/'bulut-market-paas.tar.gz', 'w:gz') as t:
    for p in bundle:
        t.add(p, arcname=p.relative_to(ROOT), recursive=False)
print(out/'bulut-market-paas.tar.gz')
