param([Parameter(Mandatory = $true)][string]$PackagePath)
$ErrorActionPreference = 'Stop'
$resourceGroup = 'rg-ceos-iot-v0kc1f'
$functionApp = 'func-ceos-iot-v0kc1f'
$package = (Resolve-Path -LiteralPath $PackagePath).Path
if ([IO.Path]::GetExtension($package) -ne '.zip') { throw 'Informe um pacote ZIP previamente revisado.' }
$resourceJson = & az resource show -g $resourceGroup -n $functionApp --resource-type Microsoft.Web/sites -o json
if ($LASTEXITCODE -ne 0) { throw 'Falha ao validar destino.' }
$resource = $resourceJson | ConvertFrom-Json
if ($resource.name -ne $functionApp -or $resource.properties.defaultHostName -ne "$functionApp.azurewebsites.net") { throw 'Destino divergente.' }
& az functionapp config appsettings set -g $resourceGroup -n $functionApp --settings 'AzureWebJobs.processar_medicao_ceos.Disabled=true' --output none
if ($LASTEXITCODE -ne 0) { throw 'Consumer nao pode ser desabilitado.' }
& az functionapp deployment source config-zip -g $resourceGroup -n $functionApp --src $package --build-remote true --output none
if ($LASTEXITCODE -ne 0) { throw 'Rollback de codigo falhou; nao habilitar Consumer.' }
Write-Output 'Pacote anterior publicado; Consumer permanece desabilitado. Verifique o Publisher. Dados e filas foram preservados.'
