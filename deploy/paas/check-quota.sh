#!/usr/bin/env bash
# Salt okunur: katalogdan ayrı gerçek bölgesel App Service kota sorgusu.
set -euo pipefail
SUBSCRIPTION="$(az account show --query id -o tsv)"
[[ "$SUBSCRIPTION" == 9e7b4803-05ee-4755-96fd-4399c200a1ca ]] || exit 1
for region in switzerlandnorth germanywestcentral polandcentral italynorth denmarkeast; do
 echo "$region"
 az rest --method get \
  --url "https://management.azure.com/subscriptions/$SUBSCRIPTION/providers/Microsoft.Web/locations/$region/usages?api-version=2025-05-01" \
  --query 'value[].{tur:name.value,kullanilan:currentValue,kota:limit}' -o table
done
