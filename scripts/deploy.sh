#!/usr/bin/env bash
set -euo pipefail
command -v az >/dev/null || { echo 'Azure CLI não encontrado'; exit 1; }
command -v terraform >/dev/null || { echo 'Terraform não encontrado'; exit 1; }
command -v zip >/dev/null || { echo 'zip não encontrado'; exit 1; }

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# Use a pasta original no Cloud Shell, com o estado existente.
TF_DIR="${CEOS_TERRAFORM_DIR:?Defina CEOS_TERRAFORM_DIR para a pasta com o estado Terraform existente}"
RG="$(cd "$TF_DIR" && terraform output -raw resource_group_name)"
APP="$(cd "$TF_DIR" && terraform output -raw function_app_name)"
ZIP="$ROOT/ceos-iot-node-deployment.zip"
(cd "$ROOT/functions" && zip -q -r "$ZIP" host.json package.json src)

echo "Publicando funções Node.js em $APP / $RG"
az functionapp deployment source config-zip \
  --resource-group "$RG" \
  --name "$APP" \
  --src "$ZIP" \
  --build-remote true

echo "Deploy solicitado. Verifique Function App > Functions > registrar_leitura_ceos."
echo "Endpoint: /api/registrar-leitura (requer Function key)."
