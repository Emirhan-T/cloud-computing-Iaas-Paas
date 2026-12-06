#!/usr/bin/env bash
# Ubuntu 22.04/24.04 üzerinde, açılmış uygulama paketinin kökünden çalıştırılır.
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo 'Bu betiği sudo bash deploy/iaas/install.sh ile çalıştırın.' >&2
  exit 1
fi

SOURCE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
APP_DIR=/opt/bulut-market
ENV_FILE=/etc/bulut-market.env
if [[ ! -f "$SOURCE_DIR/data/demo.json" || ! -f "$SOURCE_DIR/app.py" ]]; then
  echo 'Uygulama dosyaları eksik. Önce dağıtım arşivini açın.' >&2
  exit 1
fi

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y python3-venv python3-pip postgresql nginx curl
systemctl enable --now postgresql

if ! id bulut-market >/dev/null 2>&1; then
  useradd --system --home-dir "$APP_DIR" --shell /usr/sbin/nologin bulut-market
fi
install -d -o bulut-market -g bulut-market -m 750 "$APP_DIR" "$APP_DIR/instance"
if [[ "$SOURCE_DIR" != "$APP_DIR" ]]; then
  for file in app.py requirements.txt; do
    install -o root -g bulut-market -m 640 "$SOURCE_DIR/$file" "$APP_DIR/$file"
  done
  for dir in static templates; do
    install -d -o root -g bulut-market -m 750 "$APP_DIR/$dir"
    cp -R "$SOURCE_DIR/$dir/." "$APP_DIR/$dir/"
    chown -R root:bulut-market "$APP_DIR/$dir"
    chmod -R g+rX,o-rwx "$APP_DIR/$dir"
  done
  install -d -o root -g bulut-market -m 750 "$APP_DIR/data"
  install -o root -g bulut-market -m 640 "$SOURCE_DIR/data/demo.json" "$APP_DIR/data/demo.json"
fi

# Parola yalnızca VM üzerinde oluşturulur; kaynak pakete veya çıktıya yazılmaz.
if [[ ! -f "$ENV_FILE" ]]; then
  (
    umask 077
  python3 -c 'import secrets; p=secrets.token_hex(24); print("BULUT_DB_PASSWORD="+p); print("DATABASE_URL=postgresql+psycopg://bulut_market:"+p+"@127.0.0.1:5432/bulut_market")' > "$ENV_FILE"
  )
fi
chmod 600 "$ENV_FILE"
chown root:root "$ENV_FILE"
set -a
# shellcheck disable=SC1090
source "$ENV_FILE"
set +a
[[ "$BULUT_DB_PASSWORD" =~ ^[a-f0-9]{48}$ ]] || { echo 'Veritabanı parola biçimi geçersiz.' >&2; exit 1; }

if ! runuser -u postgres -- psql -tAc "SELECT 1 FROM pg_roles WHERE rolname='bulut_market'" | grep -q 1; then
  printf "CREATE ROLE bulut_market LOGIN PASSWORD '%s';\n" "$BULUT_DB_PASSWORD" | runuser -u postgres -- psql -v ON_ERROR_STOP=1 >/dev/null
else
  printf "ALTER ROLE bulut_market PASSWORD '%s';\n" "$BULUT_DB_PASSWORD" | runuser -u postgres -- psql -v ON_ERROR_STOP=1 >/dev/null
fi
if ! runuser -u postgres -- psql -tAc "SELECT 1 FROM pg_database WHERE datname='bulut_market'" | grep -q 1; then
  runuser -u postgres -- createdb --owner=bulut_market bulut_market
fi

python3 -m venv "$APP_DIR/.venv"
"$APP_DIR/.venv/bin/pip" install --disable-pip-version-check -r "$APP_DIR/requirements.txt"
# Servis kullanıcısı ortamı okuyup çalıştırabilmeli; kodu değiştirememeli.
chown -R root:bulut-market "$APP_DIR/.venv"
chmod -R g+rX,o-rwx "$APP_DIR/.venv"
(cd "$APP_DIR" && runuser -u bulut-market -- "$APP_DIR/.venv/bin/gunicorn" --version)
install -o root -g root -m 644 "$SOURCE_DIR/deploy/iaas/bulut-market.service" /etc/systemd/system/bulut-market.service
install -o root -g root -m 644 "$SOURCE_DIR/deploy/iaas/nginx.conf" /etc/nginx/sites-available/bulut-market
ln -sf /etc/nginx/sites-available/bulut-market /etc/nginx/sites-enabled/bulut-market
if [[ -L /etc/nginx/sites-enabled/default ]]; then
  rm /etc/nginx/sites-enabled/default
fi
nginx -t
systemctl daemon-reload
systemctl enable --now bulut-market nginx
systemctl restart bulut-market
systemctl reload nginx

for attempt in {1..30}; do
  if curl --fail --silent http://127.0.0.1/health; then
    printf '\nBulut Market hazır. Tarayıcıdan http://VM_IP adresini açın.\n'
    exit 0
  fi
  sleep 2
done
echo 'Uygulama başlamadı. Kontrol: sudo journalctl -u bulut-market -n 40 --no-pager' >&2
exit 1
