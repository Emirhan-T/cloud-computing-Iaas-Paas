#!/usr/bin/env bash
set -euo pipefail
[[ "$(az account show --query id -o tsv)" == 9e7b4803-05ee-4755-96fd-4399c200a1ca ]] || exit 1
az containerapp env create \
 --name env-bulut-market --resource-group rg-bulut-market-paas \
 --location switzerlandnorth --logs-destination none \
 --query '{name:name,location:location,status:properties.provisioningState,profiles:properties.workloadProfiles}' -o json
az containerapp env list-usages --resource-group rg-bulut-market-paas --name env-bulut-market \
 --query 'value[].{type:name.value,used:currentValue,limit:limit}' -o table
