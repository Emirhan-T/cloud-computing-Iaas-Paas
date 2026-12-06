"""Cloud Shell: küçük PostgreSQL oluşturur ve Container Apps'e secret ile bağlar."""
import json
import os
import secrets
import subprocess
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import urlopen

GROUP = 'rg-bulut-market-paas'
APP = 'bulut-market-web'
SERVER = 'pg-bulut-market-pl-9e7b4803'
ADMIN = 'bulutadmin'
DATABASE = 'bulut_market'
STATE = Path.home() / '.bulut-paas-db.json'
REDACT = []


def az(*args, missing=False):
    proc = subprocess.run(['az', *args, '--only-show-errors', '-o', 'json'], capture_output=True, text=True)
    if proc.returncode:
        error = proc.stderr.strip()
        for secret in REDACT:
            error = error.replace(secret, '[GİZLİ]')
        if missing and any(code in error for code in ['ResourceNotFound', 'ServerNotFound']):
            return None
        raise RuntimeError(error[-2500:])
    return json.loads(proc.stdout) if proc.stdout.strip() else None


def health(url):
    for _ in range(36):
        try:
            with urlopen(url + '/health', timeout=15) as response:
                if json.load(response).get('status') == 'ok':
                    return
        except (HTTPError, URLError, TimeoutError, OSError, ValueError):
            pass
        time.sleep(5)
    raise RuntimeError('HTTPS sağlık kontrolü geçmedi. Yeni işlem yapmadan çıktıyı paylaşın.')


def main():
    if az('account', 'show')['id'] != '9e7b4803-05ee-4755-96fd-4399c200a1ca':
        raise RuntimeError('Beklenen öğrenci aboneliği seçili değil.')
    app = az('containerapp', 'show', '-g', GROUP, '-n', APP)
    url = 'https://' + app['properties']['configuration']['ingress']['fqdn']
    print('PaaS uygulamasının HTTPS sağlık kontrolü yapılıyor...', flush=True)
    health(url)
    server = az('postgres', 'flexible-server', 'show', '-g', GROUP, '-n', SERVER, missing=True)
    if not STATE.exists():
        if server:
            raise RuntimeError('Sunucu var fakat bu oturumda parola dosyası yok; parola sıfırlanmadı. Durumu paylaşın.')
        state = {'server': SERVER, 'password': secrets.token_urlsafe(36) + 'Aa1!'}
        fd = os.open(STATE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w') as f:
            json.dump(state, f)
    else:
        STATE.chmod(0o600)
        state = json.loads(STATE.read_text())
    if state.get('server') != SERVER:
        raise RuntimeError('Parola dosyası farklı sunucuya ait.')
    password = state['password']
    REDACT.extend([password, quote(password, safe='')])
    if not server:
        print('PostgreSQL B1ms / 32 GiB oluşturuluyor. Bu adım ücretlidir ve birkaç dakika sürebilir...', flush=True)
        az('postgres', 'flexible-server', 'create', '-g', GROUP, '-n', SERVER,
           '--location', 'polandcentral', '--tier', 'Burstable', '--sku-name', 'Standard_B1ms',
           '--storage-size', '32', '--version', '16', '--backup-retention', '7',
           '--geo-redundant-backup', 'Disabled',
           '--admin-user', ADMIN, '--admin-password', password, '--public-access', '0.0.0.0', '--yes',
           '--query', '{name:name}')
        server = az('postgres', 'flexible-server', 'show', '-g', GROUP, '-n', SERVER)
    if server.get('state') != 'Ready':
        raise RuntimeError('Veritabanı sunucusu Ready değil; çıktıyı paylaşın.')
    print('Veritabanı hazırlanıp uygulamaya bağlanıyor...', flush=True)
    az('postgres', 'flexible-server', 'db', 'create', '-g', GROUP, '-s', SERVER,
       '--name', DATABASE, '--query', '{name:name}')
    fqdn = server['fullyQualifiedDomainName']
    db_url = f'postgresql+psycopg://{ADMIN}:{quote(password, safe="")}@{fqdn}:5432/{DATABASE}?sslmode=require'
    REDACT.append(db_url)
    az('containerapp', 'secret', 'set', '-g', GROUP, '-n', APP,
       '--secrets', 'database-url=' + db_url, '--query', '[].name')
    az('containerapp', 'update', '-g', GROUP, '-n', APP,
       '--set-env-vars', 'DATABASE_URL=secretref:database-url',
       '--query', '{state:properties.provisioningState}')
    connected = az('containerapp', 'show', '-g', GROUP, '-n', APP)
    env = connected['properties']['template']['containers'][0].get('env', [])
    if not any(e.get('name') == 'DATABASE_URL' and e.get('secretRef') == 'database-url' for e in env):
        raise RuntimeError('DATABASE_URL secret bağlantısı doğrulanmadı.')
    health(url)
    print('PaaS + PostgreSQL hazır. HTTPS sağlık kontrolü: ok')
    print('Mağaza: ' + url)
    print('PostgreSQL: ' + SERVER + ' / Standard_B1ms / 32 GiB')
    print('Yeni veritabanı başlangıç verileriyle açıldı; IaaS siparişleri taşınmadı.')
    print('Parola ekrana yazdırılmadı. Demo sonunda veritabanının maliyetini ayrıca durdurmalıyız.')


if __name__ == '__main__':
    try:
        main()
    except (RuntimeError, ValueError, KeyError) as exc:
        message = str(exc)
        for secret in REDACT:
            message = message.replace(secret, '[GİZLİ]')
        raise SystemExit(message) from None
