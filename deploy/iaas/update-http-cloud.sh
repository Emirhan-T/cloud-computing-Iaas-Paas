#!/usr/bin/env bash
# Cloud Shell'de güncel paket yolu ile çalıştırılır; mevcut siparişleri korur.
set -euo pipefail
ARCHIVE="${1:?Güncel tar.gz paketini belirtin}"
[[ "$(az account show --query id -o tsv)" == 9e7b4803-05ee-4755-96fd-4399c200a1ca ]] || exit 1
BOOTSTRAP="$(mktemp /tmp/bulut-http-update.XXXXXX)"
trap 'rm -f "$BOOTSTRAP"' EXIT
python3 - "$ARCHIVE" "$BOOTSTRAP" <<'PY'
import base64, sys
from pathlib import Path
payload = base64.b64encode(Path(sys.argv[1]).read_bytes()).decode()
script = '''set -eu
mkdir -p /opt/bulut-market-http-release
base64 -d > /tmp/bulut-market-http.tar.gz <<'PAKET'
''' + payload + '''
PAKET
tar -xzf /tmp/bulut-market-http.tar.gz -C /opt/bulut-market-http-release
cd /opt/bulut-market-http-release
install -o root -g bulut-market -m 640 app.py /opt/bulut-market/app.py
install -o root -g bulut-market -m 640 static/app.js /opt/bulut-market/static/app.js
install -o root -g bulut-market -m 640 templates/index.html /opt/bulut-market/templates/index.html
systemctl restart bulut-market
for i in $(seq 1 30); do
 if curl --fail --silent http://127.0.0.1/health; then
  echo
  echo 'HTTP akış sürümü hazır.'
  exit 0
 fi
 sleep 2
done
journalctl -u bulut-market -n 25 --no-pager
exit 1
'''
Path(sys.argv[2]).write_text(script)
PY
az vm start -g rg-bulut-market-iaas -n vm-bulut-market --only-show-errors -o none
az vm run-command invoke -g rg-bulut-market-iaas -n vm-bulut-market \
 --command-id RunShellScript --scripts "@$BOOTSTRAP" --query 'value[].message' -o tsv
