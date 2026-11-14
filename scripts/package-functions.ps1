$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression
$repositoryRoot = Split-Path -Parent $PSScriptRoot
$functionRoot = Join-Path $repositoryRoot 'functions'
$packageDirectory = Join-Path $repositoryRoot '.secrets'
[IO.Directory]::CreateDirectory($packageDirectory) | Out-Null
$packagePath = Join-Path $packageDirectory 'ceos-functions-code.zip'
$stream = [IO.File]::Open($packagePath, [IO.FileMode]::Create)
$archive = [IO.Compression.ZipArchive]::new($stream, [IO.Compression.ZipArchiveMode]::Create)
try {
    $files = @('host.json', 'package.json', 'package-lock.json') | ForEach-Object { Get-Item -LiteralPath (Join-Path $functionRoot $_) }
    $files += Get-ChildItem -LiteralPath (Join-Path $functionRoot 'src') -Recurse -File
    foreach ($file in $files) {
        $entryName = $file.FullName.Substring($functionRoot.Length + 1).Replace('\', '/')
        $entry = $archive.CreateEntry($entryName, [IO.Compression.CompressionLevel]::Optimal)
        $inputStream = [IO.File]::OpenRead($file.FullName)
        $outputStream = $entry.Open()
        try { $inputStream.CopyTo($outputStream) }
        finally { $outputStream.Dispose(); $inputStream.Dispose() }
    }
} finally { $archive.Dispose(); $stream.Dispose() }
Write-Output $packagePath
