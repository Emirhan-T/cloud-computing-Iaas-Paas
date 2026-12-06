#!/usr/bin/env bash
# Azure CLI kurulu ve kullanıcı oturumu açık ortamda, onaydan sonra çalıştırılır.
# Örnek: bash deploy/iaas/create-vm.sh ~/bulut-market.pub 203.0.113.10/32
set -euo pipefail

PUBLIC_KEY_FILE="${1:?SSH ortak anahtar dosyasının yolunu verin.}"
SSH_CIDR="${2:?SSH erişimi için kendi IPv4 adresinizi /32 ile verin.}"
[[ -f "$PUBLIC_KEY_FILE" ]] || { echo 'Ortak anahtar dosyası bulunamadı.' >&2; exit 1; }
python3 -c 'import ipaddress,sys; n=ipaddress.ip_network(sys.argv[1], strict=True); assert n.version == 4 and n.prefixlen == 32, "Tek bir IPv4 adresi /32 olarak gerekli"' "$SSH_CIDR"
ssh-keygen -l -f "$PUBLIC_KEY_FILE" >/dev/null

GROUP=rg-bulut-market-iaas
VM_NAME=vm-bulut-market
LOCATION="${AZURE_LOCATION:-denmarkeast}"
VM_SIZE="${AZURE_VM_SIZE:-Standard_B1ms}"
VM_ZONE="${AZURE_VM_ZONE:-1}"
NSG=nsg-bulut-market
EXPECTED_SUBSCRIPTION=9e7b4803-05ee-4755-96fd-4399c200a1ca

if [[ "$(az account show --query id -o tsv)" != "$EXPECTED_SUBSCRIPTION" ]]; then
  echo 'Beklenen Azure for Students aboneliği seçili değil. İşlem durduruldu.' >&2
  exit 1
fi

echo "Oluşturulacak: $LOCATION, Ubuntu 24.04, $VM_SIZE, Standard SSD 30 GiB."
for provider in Microsoft.Compute Microsoft.Network Microsoft.Storage Microsoft.DevTestLab; do
  if [[ "$(az provider show --namespace "$provider" --query registrationState -o tsv)" != Registered ]]; then
    az provider register --namespace "$provider" --wait --only-show-errors
  fi
done

if ! az group show --name "$GROUP" --only-show-errors >/dev/null 2>&1; then
  az group create --name "$GROUP" --location "$LOCATION" --tags project=bulut-market stage=iaas --only-show-errors -o none
fi
zone_args=()
if [[ -n "$VM_ZONE" ]]; then
  zone_args=(--zone "$VM_ZONE")
fi
if ! az vm show --resource-group "$GROUP" --name "$VM_NAME" --only-show-errors >/dev/null 2>&1; then
  # İlk oluşturmada hiçbir genel gelen bağlantı noktası açılmaz.
  az vm create \
    --resource-group "$GROUP" --name "$VM_NAME" --location "$LOCATION" \
    "${zone_args[@]}" \
    --image Canonical:ubuntu-24_04-lts:server:latest \
    --size "$VM_SIZE" --security-type TrustedLaunch \
    --admin-username azureuser --authentication-type ssh --ssh-key-values "$PUBLIC_KEY_FILE" \
    --os-disk-size-gb 30 --storage-sku StandardSSD_LRS \
    --vnet-name vnet-bulut-market --subnet default \
    --nsg "$NSG" --nsg-rule NONE \
    --public-ip-address pip-bulut-market --public-ip-sku Standard \
    --accelerated-networking false --tags project=bulut-market stage=iaas \
    --only-show-errors -o none
fi

az network nsg rule create --resource-group "$GROUP" --nsg-name "$NSG" \
  --name allow-ssh-owner --priority 1000 --direction Inbound --access Allow --protocol Tcp \
  --source-address-prefixes "$SSH_CIDR" --source-port-ranges '*' \
  --destination-address-prefixes '*' --destination-port-ranges 22 --only-show-errors -o none
az network nsg rule create --resource-group "$GROUP" --nsg-name "$NSG" \
  --name allow-http --priority 1010 --direction Inbound --access Allow --protocol Tcp \
  --source-address-prefixes '*' --source-port-ranges '*' \
  --destination-address-prefixes '*' --destination-port-ranges 80 --only-show-errors -o none

# Denmark East schedules hizmetini desteklemiyor; demo sonunda deallocate gerekir.
echo 'Otomatik kapanma ayarlanmadı. Test sonunda az vm deallocate çalıştırın.'
echo 'VM oluşturuldu. Uygulama henüz kurulmadı; install.sh adımını tamamlayın.'
az vm show --resource-group "$GROUP" --name "$VM_NAME" --show-details \
  --query '{name:name,location:location,size:hardwareProfile.vmSize,publicIp:publicIps,powerState:powerState}' -o json
