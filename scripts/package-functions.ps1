$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression
$repositoryRoot = Split-Path -Parent $PSScriptRoot
$functionRoot = Join-Path $repositoryRoot 'functions'
$packageDirectory = Join-Path $repositoryRoot '.secrets'
[IO.Directory]::CreateDirectory($packageDirectory) | Out-Null
$stagingRoot = Join-Path $packageDirectory ('package-' + [Guid]::NewGuid().ToString('N'))
[IO.Directory]::CreateDirectory($stagingRoot) | Out-Null
foreach ($name in @('host.json', 'package.json', 'package-lock.json')) { Copy-Item -LiteralPath (Join-Path $functionRoot $name) -Destination $stagingRoot }
Copy-Item -LiteralPath (Join-Path $functionRoot 'src') -Destination $stagingRoot -Recurse
# As dependencias de producao deste projeto sao JavaScript puro. Nao incluir
# Azurite/Core Tools: o build remoto instalava as dependencias de desenvolvimento.
Push-Location -LiteralPath $stagingRoot
try {
    $npmCommand = if ([IO.Path]::DirectorySeparatorChar -eq '\') { 'npm.cmd' } else { 'npm' }
    & $npmCommand ci --omit=dev --ignore-scripts --no-audit --no-fund --cache (Join-Path $functionRoot '.npm')
    if ($LASTEXITCODE -ne 0) { throw 'Instalacao das dependencias de producao falhou.' }
} finally { Pop-Location }
$packagePath = Join-Path $packageDirectory 'ceos-functions-code.zip'
$stream = [IO.File]::Open($packagePath, [IO.FileMode]::Create)
$archive = [IO.Compression.ZipArchive]::new($stream, [IO.Compression.ZipArchiveMode]::Create)
try {
    $files = Get-ChildItem -LiteralPath $stagingRoot -Recurse -File
    foreach ($file in $files) {
        $entryName = $file.FullName.Substring($stagingRoot.Length + 1).Replace('\', '/')
        $entry = $archive.CreateEntry($entryName, [IO.Compression.CompressionLevel]::Optimal)
        $inputStream = [IO.File]::OpenRead($file.FullName)
        $outputStream = $entry.Open()
        try { $inputStream.CopyTo($outputStream) }
        finally { $outputStream.Dispose(); $inputStream.Dispose() }
    }
} finally { $archive.Dispose(); $stream.Dispose() }
$checkStream = [IO.File]::OpenRead($packagePath)
$checkArchive = [IO.Compression.ZipArchive]::new($checkStream, [IO.Compression.ZipArchiveMode]::Read)
try {
    $names = @($checkArchive.Entries | ForEach-Object { $_.FullName })
    foreach ($required in @('host.json', 'package.json', 'node_modules/@azure/functions/package.json', 'src/functions/registrarLeitura.js', 'src/functions/processarMedicao.js')) {
        if ($names -notcontains $required) { throw "Arquivo obrigatorio ausente: $required" }
    }
    if ($names | Where-Object { $_.Contains('\') -or $_ -match '^node_modules/(azure-functions-core-tools|azurite)/|^\.env|^local\.settings|\.tfstate' }) {
        throw 'Pacote contem caminhos, dependencias de teste ou arquivos sensiveis indevidos.'
    }
    if ((Get-Item -LiteralPath $packagePath).Length -gt 50MB) { throw 'Pacote excede o limite conservador de 50 MB; revisar dependencias.' }
} finally { $checkArchive.Dispose(); $checkStream.Dispose() }
Write-Output $packagePath
