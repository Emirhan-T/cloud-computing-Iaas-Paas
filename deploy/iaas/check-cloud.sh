#!/usr/bin/env bash
# Azure Cloud Shell / Bash içinde çalıştırılır. Yalnızca uygunluk bilgisi okur.
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
EXPECTED_SUBSCRIPTION=9e7b4803-05ee-4755-96fd-4399c200a1ca
CATALOG=/tmp/bulut-all-skus.json

if ! command -v az >/dev/null 2>&1; then
  echo 'Bu komutu Azure portalındaki Cloud Shell > Bash içinde çalıştırın.' >&2
  exit 1
fi
if [[ "$(az account show --query id -o tsv)" != "$EXPECTED_SUBSCRIPTION" ]]; then
  echo 'Projenin Azure for Students aboneliğini seçip yeniden çalıştırın.' >&2
  exit 1
fi

if ! python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); assert isinstance(d,list) and len(d)>0' "$CATALOG" 2>/dev/null; then
  echo 'Azure VM kataloğu indiriliyor; bu adım birkaç dakika sürebilir...'
  CATALOG_TEMP="$(mktemp /tmp/bulut-skus.XXXXXX)"
  trap 'rm -f "$CATALOG_TEMP"' EXIT
  az vm list-skus --resource-type virtualMachines --all -o json > "$CATALOG_TEMP"
  python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); assert isinstance(d,list) and len(d)>0' "$CATALOG_TEMP"
  mv "$CATALOG_TEMP" "$CATALOG"
  trap - EXIT
fi

echo 'Beş izinli bölgenin makine ailesi kotaları kontrol ediliyor...'
python3 "$PROJECT_DIR/deploy/iaas/find_vm.py"
