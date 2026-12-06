#!/usr/bin/env bash
set -euo pipefail
[[ "$(az account show --query id -o tsv)" == 9e7b4803-05ee-4755-96fd-4399c200a1ca ]] || exit 1
az provider register --namespace Microsoft.ManagedIdentity --wait
IDENTITY_ID="$(az identity create -g rg-bulut-market-paas -n id-bulut-market --location switzerlandnorth --query id -o tsv)"
PRINCIPAL_ID="$(az identity show -g rg-bulut-market-paas -n id-bulut-market --query principalId -o tsv)"
ACR_ID="$(az acr show -g rg-bulut-market-paas -n cabd5d3f62f0acr --query id -o tsv)"
az role assignment create --assignee-object-id "$PRINCIPAL_ID" --assignee-principal-type ServicePrincipal \
 --role AcrPull --scope "$ACR_ID" --only-show-errors -o none
az containerapp create -n bulut-market-paas -g rg-bulut-market-paas \
 --environment env-bulut-market --workload-profile-name Consumption \
 --image cabd5d3f62f0acr.azurecr.io/bulut-market:http-v3 \
 --user-assigned "$IDENTITY_ID" --registry-identity "$IDENTITY_ID" \
 --registry-server cabd5d3f62f0acr.azurecr.io \
 --ingress external --target-port 8000 --cpu 0.25 --memory 0.5Gi \
 --min-replicas 0 --max-replicas 1 --revisions-mode single \
 --query '{durum:properties.provisioningState,adres:properties.configuration.ingress.fqdn}' -o json
