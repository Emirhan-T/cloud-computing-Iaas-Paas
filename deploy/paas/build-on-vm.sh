#!/usr/bin/env bash
# Cloud Shell: mevcut VM üzerinde Docker build/push. ACR Tasks kullanılmaz.
set -euo pipefail
SOURCE_DIR="${1:-$HOME/bulut-paas}"
SUBSCRIPTION=9e7b4803-05ee-4755-96fd-4399c200a1ca
VM_GROUP=rg-bulut-market-iaas
VM_NAME=vm-bulut-market
REGISTRY=cabd5d3f62f0acr
PAAS_GROUP=rg-bulut-market-paas
[[ "$(az account show --query id -o tsv)" == "$SUBSCRIPTION" ]] || { echo 'Yanlış abonelik.' >&2; exit 1; }
[[ -f "$SOURCE_DIR/Dockerfile" && -f "$SOURCE_DIR/app.py" ]] || { echo 'Kaynak klasörü eksik.' >&2; exit 1; }
REGISTRY_ID="$(az acr show -g "$PAAS_GROUP" -n "$REGISTRY" --query id -o tsv)"
LOGIN_SERVER="$(az acr show -g "$PAAS_GROUP" -n "$REGISTRY" --query loginServer -o tsv)"
az vm identity assign -g "$VM_GROUP" -n "$VM_NAME" --only-show-errors -o none
# CLI sürümleri arasında dönüş alanı farklı olabileceğinden VM'den tekrar oku.
PRINCIPAL="$(az vm show -g "$VM_GROUP" -n "$VM_NAME" --query identity.principalId -o tsv)"
az role assignment create --assignee-object-id "$PRINCIPAL" --assignee-principal-type ServicePrincipal \
 --role AcrPush --scope "$REGISTRY_ID" --only-show-errors -o none
BOOTSTRAP="$(mktemp /tmp/bulut-docker-build.XXXXXX)"
RESULT="$(mktemp /tmp/bulut-docker-result.XXXXXX)"
VM_STARTED=0
cleanup() {
 result=$?
 trap - EXIT
 rm -f "$BOOTSTRAP" "$RESULT"
 if [[ "$VM_STARTED" == 1 ]]; then
  echo 'Derleme VM’si serbest bırakılarak durduruluyor...'
  if ! az vm deallocate -g "$VM_GROUP" -n "$VM_NAME" --only-show-errors; then
   echo 'VM durdurulamadı; portalda durdurun.' >&2
   exit 1
  fi
  az vm show -g "$VM_GROUP" -n "$VM_NAME" --show-details --query powerState -o tsv
 fi
 exit "$result"
}
trap cleanup EXIT
python3 - "$SOURCE_DIR" "$BOOTSTRAP" "$LOGIN_SERVER" <<'PY'
import base64, io, shlex, sys, tarfile
from pathlib import Path
root = Path(sys.argv[1])
blob = io.BytesIO()
with tarfile.open(fileobj=blob, mode='w:gz') as t:
    for name in ['Dockerfile', 'app.py', 'requirements.txt', 'data/demo.json', 'static', 'templates']:
        t.add(root/name, arcname=name)
payload = base64.b64encode(blob.getvalue()).decode()
image = shlex.quote(sys.argv[3] + '/bulut-market:http-v3')
remote = '''#!/usr/bin/env bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
mkdir -p /opt/bulut-container-source
base64 -d > /tmp/bulut-container.tar.gz <<'PAKET'
''' + payload + '''
PAKET
tar -xzf /tmp/bulut-container.tar.gz -C /opt/bulut-container-source
cd /opt/bulut-container-source
apt-get update
apt-get install -y docker.io curl ca-certificates
systemctl enable --now docker
if ! command -v az >/dev/null 2>&1; then
 curl --fail --silent --show-error --location https://aka.ms/InstallAzureCLIDeb -o /tmp/bulut-install-az.sh
 bash /tmp/bulut-install-az.sh
fi
az login --identity --output none
az account set --subscription 9e7b4803-05ee-4755-96fd-4399c200a1ca
LOGIN_OK=0
for i in $(seq 1 12); do
 if az acr login --name cabd5d3f62f0acr --only-show-errors; then
  LOGIN_OK=1
  break
 fi
 sleep 10
done
[[ "$LOGIN_OK" == 1 ]] || exit 1
docker build -t ''' + image + ''' .
# İzole konteynerde gerçek açılış/health kontrolü, dışarıya port açmadan.
TEST_CONTAINER="$(docker run --detach ''' + image + ''')"
trap 'docker rm -f "$TEST_CONTAINER" >/dev/null 2>&1 || true' EXIT
HEALTHY=0
for i in $(seq 1 30); do
 if docker exec "$TEST_CONTAINER" python -c 'import urllib.request; print(urllib.request.urlopen("http://127.0.0.1:8000/health", timeout=3).read().decode())'; then
  HEALTHY=1
  break
 fi
 sleep 2
done
if [[ "$HEALTHY" != 1 ]]; then
 docker logs --tail 30 "$TEST_CONTAINER"
 exit 1
fi
docker push ''' + image + '''
echo BULUT_IMAGE_PUSH_OK
'''
# Run Command Linux ilk betiği sh ile çağırabildiğinden içeriği açıkça bash'e ver.
wrapper = "cat > /tmp/bulut-build-inner.sh <<'BULUT_SCRIPT'\n" + remote + "\nBULUT_SCRIPT\nbash /tmp/bulut-build-inner.sh\n"
Path(sys.argv[2]).write_text(wrapper)
PY
VM_STARTED=1
echo 'Mevcut VM açılıyor; Docker ve Azure CLI hazırlanıp konteyner derlenecek...'
az vm start -g "$VM_GROUP" -n "$VM_NAME" --only-show-errors -o none
az vm run-command invoke -g "$VM_GROUP" -n "$VM_NAME" --command-id RunShellScript \
 --scripts "@$BOOTSTRAP" --only-show-errors -o json > "$RESULT"
python3 - "$RESULT" <<'PY'
import json, sys
response = json.load(open(sys.argv[1]))
messages = '\n'.join(v.get('message', '') for v in response.get('value', []))
print(messages)
if 'BULUT_IMAGE_PUSH_OK' not in messages:
    raise SystemExit('Derleme/yükleme doğrulanmadı. Yukarıdaki çıktıyı paylaşın.')
PY
echo "Hazır imaj: $LOGIN_SERVER/bulut-market:http-v3"
