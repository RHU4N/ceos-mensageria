resource "random_string" "suffix" {
  length  = 6
  upper   = false
  special = false
}

locals {
  suffix = random_string.suffix.result
  tags = {
    projeto    = "CEOS"
    ambiente   = "poc"
    gerenciado = "terraform"
    componente = "iot"
  }
}

resource "azurerm_resource_group" "ceos" {
  name     = "rg-ceos-iot-${local.suffix}"
  location = var.location
  tags     = local.tags
}

resource "azurerm_storage_account" "ceos" {
  name                            = "stceosiot${local.suffix}"
  resource_group_name             = azurerm_resource_group.ceos.name
  location                        = azurerm_resource_group.ceos.location
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  account_kind                    = "StorageV2"
  min_tls_version                 = "TLS1_2"
  allow_nested_items_to_be_public = false
  tags                            = local.tags
}

# Fila para as leituras (o consumidor MongoDB sera integrado depois).
resource "azurerm_storage_queue" "iot" {
  name               = "ceos-iot-medicoes"
  storage_account_id = azurerm_storage_account.ceos.id
}

# Flex Consumption requer um container privado para os pacotes de deploy.
resource "azurerm_storage_container" "deployment" {
  name                  = "functions-deployment"
  storage_account_id    = azurerm_storage_account.ceos.id
  container_access_type = "private"
}

resource "azurerm_service_plan" "flex" {
  name                = "asp-ceos-iot-${local.suffix}"
  resource_group_name = azurerm_resource_group.ceos.name
  location            = azurerm_resource_group.ceos.location
  os_type             = "Linux"
  sku_name            = "FC1" # Flex Consumption, nao Premium/Dedicated
  tags                = local.tags
}

# Opcional: habilitar quando precisar de logs detalhados e dashboards A02.
resource "azurerm_log_analytics_workspace" "ceos" {
  count               = var.enable_monitoring ? 1 : 0
  name                = "law-ceos-iot-${local.suffix}"
  location            = azurerm_resource_group.ceos.location
  resource_group_name = azurerm_resource_group.ceos.name
  sku                 = "PerGB2018"
  retention_in_days   = 30
  tags                = local.tags
}

resource "azurerm_application_insights" "ceos" {
  count               = var.enable_monitoring ? 1 : 0
  name                = "appi-ceos-iot-${local.suffix}"
  location            = azurerm_resource_group.ceos.location
  resource_group_name = azurerm_resource_group.ceos.name
  application_type    = "web"
  workspace_id        = azurerm_log_analytics_workspace.ceos[0].id
  tags                = local.tags
}

resource "azurerm_function_app_flex_consumption" "iot" {
  name                = "func-ceos-iot-${local.suffix}"
  location            = azurerm_resource_group.ceos.location
  resource_group_name = azurerm_resource_group.ceos.name
  service_plan_id     = azurerm_service_plan.flex.id

  storage_container_type      = "blobContainer"
  storage_container_endpoint  = "${azurerm_storage_account.ceos.primary_blob_endpoint}${azurerm_storage_container.deployment.name}"
  storage_authentication_type = "StorageAccountConnectionString"
  storage_access_key          = azurerm_storage_account.ceos.primary_access_key

  runtime_name           = "node"
  runtime_version        = "22"
  instance_memory_in_mb  = 512
  maximum_instance_count = 5
  https_only             = true

  # Sem always_ready: o Flex escala a zero sem instancia dedicada.
  site_config {
    application_insights_connection_string = var.enable_monitoring ? azurerm_application_insights.ceos[0].connection_string : null
  }

  app_settings = {
    CEOS_QUEUE_NAME = azurerm_storage_queue.iot.name
  }
  tags = local.tags

  depends_on = [azurerm_storage_container.deployment, azurerm_storage_queue.iot]
}
