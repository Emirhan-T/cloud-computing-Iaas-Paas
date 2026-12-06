"""Cloud Shell'de PaaS katalog kontrolü. Kaynak oluşturmaz."""
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor

REGIONS = ['switzerlandnorth', 'germanywestcentral', 'polandcentral', 'italynorth', 'denmarkeast']


def az(*args):
    result = subprocess.run(['az', *args, '--only-show-errors', '-o', 'json'],
                            capture_output=True, text=True, timeout=180)
    if result.returncode:
        raise RuntimeError(result.stderr.strip()[-700:])
    return json.loads(result.stdout)


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for child in value.values():
            yield from strings(child)
    elif isinstance(value, list):
        for child in value:
            yield from strings(child)


def check(task):
    kind, value = task
    try:
        if kind == 'app':
            data = az('appservice', 'list-locations', '--sku', value, '--linux-workers-enabled')
            names = {s.lower().replace(' ', '').replace('-', '') for s in strings(data)}
            supported = [r for r in REGIONS if r in names]
            return f'App Service Linux {value}: ' + (', '.join(supported) or 'İzinli bölgelerde listelenmedi')
        data = az('postgres', 'flexible-server', 'list-skus', '--location', value)
        available = {s.lower() for s in strings(data)}
        found = [sku for sku in ['Standard_B1ms', 'Standard_B2s', 'Standard_B2ms'] if sku.lower() in available]
        return f'PostgreSQL {value}: ' + (', '.join(found) or 'Küçük B SKU bulunamadı')
    except (RuntimeError, subprocess.TimeoutExpired, ValueError) as exc:
        return f'{kind} {value}: KONTROL EDİLEMEDİ: {exc}'


if __name__ == '__main__':
    expected = '9e7b4803-05ee-4755-96fd-4399c200a1ca'
    account = az('account', 'show')
    if account['id'] != expected:
        raise SystemExit('Beklenen öğrenci aboneliği seçili değil.')
    for name in ['Microsoft.Web', 'Microsoft.DBforPostgreSQL']:
        provider = az('provider', 'show', '--namespace', name)
        print(f"{name}: {provider['registrationState']}", flush=True)
    tasks = [('app', sku) for sku in ['F1', 'B1']] + [('pg', r) for r in REGIONS]
    print('PaaS katalogları kontrol ediliyor...', flush=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        for result in pool.map(check, tasks):
            print(result, flush=True)
    print('Bu liste katalog uygunluğudur; abonelik kotasını veya anlık kapasiteyi garanti etmez.')
