#!/usr/bin/env bash
# Cloud Shell: kayıt + ayrı PaaS kaynak grubu + F1 Linux planı.
set -euo pipefail
EXPECTED=9e7b4803-05ee-4755-96fd-4399c200a1ca
[[ "$(az account show --query id -o tsv)" == "$EXPECTED" ]] || exit 1
for provider in Microsoft.Web Microsoft.DBforPostgreSQL; do
 az provider register --namespace "$provider" --wait --only-show-errors
 az provider show --namespace "$provider" --query '{provider:namespace,status:registrationState}' -o json
done
az group create --name rg-bulut-market-paas --location switzerlandnorth --tags project=bulut-market stage=paas --only-show-errors -o none
if ! az appservice plan show -g rg-bulut-market-paas -n plan-bulut-market --only-show-errors >/dev/null 2>&1; then
 az appservice plan create -g rg-bulut-market-paas -n plan-bulut-market \
  --location switzerlandnorth --is-linux --sku F1 --only-show-errors -o none
fi
az appservice plan show -g rg-bulut-market-paas -n plan-bulut-market \
 --query '{name:name,location:location,sku:sku.name,status:status}' -o json
