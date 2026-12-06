"""Cloud Shell: aynı bloblarla yeni, tutarlı OCI manifesti yayınlar."""
import copy
import hashlib
import json
import subprocess
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

REGISTRY = 'cabd5d3f62f0acr'
HOST = REGISTRY + '.azurecr.io'
REPOSITORY = 'bulut-market'
SOURCE = 'http-v3'
TARGET = 'http-v4-oci'
OCI_MANIFEST = 'application/vnd.oci.image.manifest.v1+json'
OCI_CONFIG = 'application/vnd.oci.image.config.v1+json'
OCI_LAYER = 'application/vnd.oci.image.layer.v1.tar+gzip'
DOCKER_LAYER = 'application/vnd.docker.image.rootfs.diff.tar.gzip'


def normalize(manifest):
    fixed = copy.deepcopy(manifest)
    if fixed.get('schemaVersion') != 2 or not fixed.get('layers'):
        raise ValueError('Beklenen tek mimarili image manifesti değil.')
    if fixed.get('mediaType') not in (OCI_MANIFEST, 'application/vnd.docker.distribution.manifest.v2+json'):
        raise ValueError('Desteklenmeyen manifest biçimi.')
    config = fixed.get('config', {})
    if config.get('mediaType') not in (OCI_CONFIG, 'application/vnd.docker.container.image.v1+json'):
        raise ValueError('Desteklenmeyen config biçimi.')
    fixed['mediaType'] = OCI_MANIFEST
    config['mediaType'] = OCI_CONFIG
    for layer in fixed['layers']:
        if layer.get('mediaType') not in (OCI_LAYER, DOCKER_LAYER):
            raise ValueError('Beklenmeyen katman biçimi; işlem durduruldu.')
        layer['mediaType'] = OCI_LAYER
    return fixed


def main():
    subscription = subprocess.check_output(['az', 'account', 'show', '--query', 'id', '-o', 'tsv'], text=True).strip()
    if subscription != '9e7b4803-05ee-4755-96fd-4399c200a1ca':
        raise SystemExit('Beklenen abonelik seçili değil.')
    # Token yalnızca bellekte tutulur, ekrana/dosyaya yazılmaz.
    refresh = subprocess.check_output(['az', 'acr', 'login', '-n', REGISTRY, '--expose-token',
                                      '--query', 'accessToken', '-o', 'tsv', '--only-show-errors'], text=True).strip()
    form = urlencode({'grant_type': 'refresh_token', 'service': HOST,
                      'scope': 'repository:' + REPOSITORY + ':pull,push', 'refresh_token': refresh}).encode()
    req = Request('https://' + HOST + '/oauth2/token', data=form,
                  headers={'Content-Type': 'application/x-www-form-urlencoded'})
    with urlopen(req, timeout=60) as response:
        token = json.load(response)['access_token']
    headers = {'Authorization': 'Bearer ' + token, 'Accept': OCI_MANIFEST + ', application/vnd.docker.distribution.manifest.v2+json'}
    base = 'https://' + HOST + '/v2/' + REPOSITORY + '/manifests/'
    with urlopen(Request(base + SOURCE, headers=headers), timeout=60) as response:
        original = json.load(response)
    fixed = normalize(original)
    data = json.dumps(fixed, separators=(',', ':'), ensure_ascii=False).encode()
    put_headers = dict(headers, **{'Content-Type': OCI_MANIFEST})
    with urlopen(Request(base + TARGET, data=data, headers=put_headers, method='PUT'), timeout=60) as response:
        if response.status != 201:
            raise RuntimeError('Manifest yüklemesi doğrulanmadı.')
    with urlopen(Request(base + TARGET, headers=headers), timeout=60) as response:
        stored_bytes = response.read()
        stored = json.loads(stored_bytes)
    if stored != fixed:
        raise RuntimeError('Registry doğrulaması başarısız.')
    print('OCI manifest doğrulandı. Katman sayısı:', len(fixed['layers']))
    print('Katman dosyaları ve digest değerleri korundu.')
    print('Yeni imaj: ' + HOST + '/' + REPOSITORY + ':' + TARGET)
    print('Manifest digest: sha256:' + hashlib.sha256(stored_bytes).hexdigest())


if __name__ == '__main__':
    try:
        main()
    except HTTPError as exc:
        raise SystemExit(f'Registry HTTP {exc.code}: {exc.reason}') from None
