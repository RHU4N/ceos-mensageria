output "resource_group_name" { value = azurerm_resource_group.ceos.name }
output "storage_account_name" { value = azurerm_storage_account.ceos.name }
output "queue_name" { value = azurerm_storage_queue.iot.name }
output "function_app_name" { value = azurerm_function_app_flex_consumption.iot.name }
output "function_base_url" { value = "https://${azurerm_function_app_flex_consumption.iot.name}.azurewebsites.net" }
output "http_function_path" { value = "/api/registrar-leitura" }
output "monitoring_enabled" { value = var.enable_monitoring }
