param([string]$PackagePath, [switch]$EnableConsumer)
$ErrorActionPreference = 'Stop'
$resourceGroup = 'rg-ceos-iot-v0kc1f'
$functionApp = 'func-ceos-iot-v0kc1f'
$resourceJson = & az resource show -g $resourceGroup -n $functionApp --resource-type Microsoft.Web/sites -o json
if ($LASTEXITCODE -ne 0) { throw 'Falha ao validar o destino Azure.' }
$resource = $resourceJson | ConvertFrom-Json
if ($resource.name -ne $functionApp -or $resource.properties.defaultHostName -ne "$functionApp.azurewebsites.net" -or
    $resource.properties.functionAppConfig.runtime.name -ne 'node' -or $resource.properties.functionAppConfig.runtime.version -ne '22' -or
    -not $resource.properties.httpsOnly) { throw 'Destino, runtime ou HTTPS divergente. Deploy cancelado.' }
$settingsJson = & az functionapp config appsettings list -g $resourceGroup -n $functionApp -o json
if ($LASTEXITCODE -ne 0) { throw 'Falha ao consultar configuracao.' }
$settings = @{}
foreach ($setting in ($settingsJson | ConvertFrom-Json)) { $settings[$setting.name] = $setting.value }
if (-not $settings['CEOS_SERVICE_KEY'] -or -not $settings['CEOS_BACKEND_URL']) { throw 'Configure os segredos antes de publicar.' }
$backendUrl = [Uri]$settings['CEOS_BACKEND_URL']
if ($backendUrl.Scheme -ne 'https') { throw 'Backend deve usar HTTPS.' }
$health = Invoke-RestMethod -Uri ([Uri]::new($backendUrl, '/iot/internal/health')) -Headers @{ 'x-ceos-service-key' = $settings['CEOS_SERVICE_KEY'] }
if (-not $health.success -or -not $health.data.ready -or -not $health.data.idempotencyIndex) { throw 'Backend ainda nao esta pronto.' }
$storageOriginal = $env:AZURE_STORAGE_CONNECTION_STRING
try {
    $env:AZURE_STORAGE_CONNECTION_STRING = $settings['AzureWebJobsStorage']
    & az storage message peek --queue-name ceos-iot-medicoes --num-messages 32 --query '[].{id:id,dequeueCount:dequeueCount,insertionTime:insertionTime}' -o json
    if ($LASTEXITCODE -ne 0) { throw 'Fila nao pode ser inspecionada.' }
} finally { $env:AZURE_STORAGE_CONNECTION_STRING = $storageOriginal }
& az functionapp config appsettings set -g $resourceGroup -n $functionApp --settings 'AzureWebJobs.processar_medicao_ceos.Disabled=true' --output none
if ($LASTEXITCODE -ne 0) { throw 'Nao foi possivel desabilitar o Consumer.' }
if ($PackagePath) {
    $package = (Resolve-Path -LiteralPath $PackagePath).Path
    & az functionapp deployment source config-zip -g $resourceGroup -n $functionApp --src $package --build-remote true --output none
} else {
    $functionRoot = Join-Path (Split-Path -Parent $PSScriptRoot) 'functions'
    Push-Location -LiteralPath $functionRoot
    try { & .\node_modules\.bin\func.cmd azure functionapp publish $functionApp --javascript }
    finally { Pop-Location }
}
if ($LASTEXITCODE -ne 0) { throw 'Publicacao falhou; Consumer permanece desabilitado.' }
if ($EnableConsumer) {
    $health = Invoke-RestMethod -Uri ([Uri]::new($backendUrl, '/iot/internal/health')) -Headers @{ 'x-ceos-service-key' = $settings['CEOS_SERVICE_KEY'] }
    if (-not $health.data.ready) { throw 'Backend deixou de estar pronto.' }
    & az functionapp config appsettings set -g $resourceGroup -n $functionApp --settings 'AzureWebJobs.processar_medicao_ceos.Disabled=false' --output none
    if ($LASTEXITCODE -ne 0) { throw 'Nao foi possivel habilitar o Consumer.' }
}
Write-Output 'Codigo publicado. Confirme as funcoes e execute o teste controlado; nenhuma alteracao Terraform foi feita.'
