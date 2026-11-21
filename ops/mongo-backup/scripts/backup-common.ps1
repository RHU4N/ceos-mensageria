# Funcoes comuns de backup/restauracao CEOS. Compativel com Windows PowerShell 5.1.
# NUNCA imprime URI, senha ou passphrase. Nao contem segredos. Uso: . "$PSScriptRoot\backup-common.ps1"

Set-StrictMode -Version 2

function Assert-SafeName([string]$Value, [string]$What) {
  if ($Value -notmatch '^[A-Za-z0-9_\-]{1,63}$') { throw "$What invalido: use apenas letras, numeros, '_' e '-' (ate 63 caracteres)." }
}

function Get-ToolPath([string]$Root, [string]$Name) {
  # Procura somente dentro de <Root>\tools (ferramentas portateis) ou do Git for Windows; nunca no PATH.
  $found = $null
  if ($Name -in 'mongodump.exe', 'mongorestore.exe') { $base = Join-Path $Root 'tools\dbtools' }
  elseif ($Name -eq 'mongod.exe') { $base = Join-Path $Root 'tools\mongod' }
  else { $base = $null }
  if ($base -and (Test-Path -LiteralPath $base)) {
    $found = Get-ChildItem -LiteralPath $base -Recurse -Filter $Name -File -ErrorAction SilentlyContinue | Select-Object -First 1
  }
  if (-not $found -and $Name -eq 'gpg.exe') {
    $p = 'C:\Program Files\Git\usr\bin\gpg.exe'; if (Test-Path -LiteralPath $p) { $found = Get-Item -LiteralPath $p }
  }
  if (-not $found) { throw "Ferramenta ausente: $Name (esperada em tools\ ou no Git for Windows)." }
  return $found.FullName
}

function New-SecureTempDir([string]$Prefix) {
  $base = Join-Path $env:LOCALAPPDATA 'ceos-backup-tmp'
  New-Item -ItemType Directory -Force -Path $base | Out-Null
  $dir = Join-Path $base ($Prefix + '-' + [guid]::NewGuid().ToString('N'))
  New-Item -ItemType Directory -Path $dir | Out-Null
  # Somente o usuario atual (sem heranca): protege URI e dados em claro temporarios.
  $acl = New-Object System.Security.AccessControl.DirectorySecurity
  $acl.SetAccessRuleProtection($true, $false)
  $me = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
  $rule = New-Object System.Security.AccessControl.FileSystemAccessRule($me, 'FullControl', 'ContainerInherit,ObjectInherit', 'None', 'Allow')
  $acl.AddAccessRule($rule)
  Set-Acl -LiteralPath $dir -AclObject $acl
  return $dir
}

function Remove-SecureTemp([string]$Dir) {
  # Sobrescreve com zeros (melhor esforco; SSD pode manter copias) e remove. Nunca lanca excecao.
  if (-not $Dir -or -not (Test-Path -LiteralPath $Dir)) { return }
  try {
    # Limpeza restrita a uma pasta temporaria criada por este helper; nunca apagar a raiz, um repositorio ou links.
    $authorizedBase = [IO.Path]::GetFullPath((Join-Path $env:LOCALAPPDATA 'ceos-backup-tmp')).TrimEnd('\')
    $resolvedTemp = [IO.Path]::GetFullPath($Dir).TrimEnd('\')
    $authorizedName = (Split-Path -Leaf $resolvedTemp) -match '^[A-Za-z0-9_-]+-[0-9a-f]{32}$'
    if ((Split-Path -Parent $resolvedTemp) -ne $authorizedBase -or -not $authorizedName) {
      [Console]::Error.WriteLine('AVISO: limpeza recusada fora do diretorio temporario autorizado.'); return
    }
    $item = Get-Item -LiteralPath $resolvedTemp -Force
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { return }
    $reparsePoints = @(Get-ChildItem -LiteralPath $resolvedTemp -Recurse -Force | Where-Object { $_.Attributes -band [IO.FileAttributes]::ReparsePoint })
    if ($reparsePoints.Count -ne 0) { return }
    $Dir = $resolvedTemp
    Get-ChildItem -LiteralPath $Dir -Recurse -File -Force -ErrorAction SilentlyContinue | ForEach-Object {
      try {
        $len = $_.Length
        if ($len -gt 0 -and $len -lt 512MB) {
          $fs = [System.IO.File]::Open($_.FullName, 'Open', 'Write'); $buf = New-Object byte[] 65536; $left = $len
          while ($left -gt 0) { $n = [Math]::Min($left, $buf.Length); $fs.Write($buf, 0, $n); $left -= $n }
          $fs.Close()
        }
      } catch { }
    }
    Remove-Item -LiteralPath $Dir -Recurse -Force -ErrorAction SilentlyContinue
  } catch { }
}

function Get-MongoPassword([string]$Uri) {
  if ($Uri -match '^mongodb(\+srv)?://[^:/@]+:([^@]+)@') { return [System.Uri]::UnescapeDataString($Matches[2]) }
  return $null
}

function Protect-Text([string]$Text, [string[]]$Secrets) {
  if ($null -eq $Text) { return '' }
  $t = [regex]::Replace($Text, 'mongodb(\+srv)?://\S+', '<uri-omitida>')
  foreach ($s in $Secrets) { if ($s -and $s.Length -ge 4) { $t = $t.Replace($s, '<omitido>'); $t = $t.Replace([System.Uri]::EscapeDataString($s), '<omitido>') } }
  return $t
}

function Invoke-ToolFile([string]$Exe, [string[]]$Arguments, [string]$OutFile, [string]$ErrFile) {
  # Executa e devolve o ExitCode real (Start-Process -Wait -PassThru). Saida para arquivos em pasta segura.
  $argLine = ($Arguments | ForEach-Object { if ($_ -match '[\s"]') { '"' + ($_ -replace '"', '\"') + '"' } else { $_ } }) -join ' '
  $p = Start-Process -FilePath $Exe -ArgumentList $argLine -NoNewWindow -Wait -PassThru -RedirectStandardOutput $OutFile -RedirectStandardError $ErrFile
  return [int]$p.ExitCode
}

function Invoke-Gpg([string]$Gpg, [string[]]$Arguments, [string]$Passphrase, [string]$HomeDir) {
  # Passphrase entra por stdin (fd 0): nao aparece em argumentos, ambiente do filho nem logs.
  # O gpg do Git for Windows e um binario MSYS: caminhos "C:\x\y" precisam virar "/c/x/y".
  $conv = { param($a) if ($a -match '^([A-Za-z]):\\') { '/' + $Matches[1].ToLower() + '/' + ($a.Substring(3) -replace '\\', '/') } else { $a } }
  $all = @('--batch', '--yes', '--no-tty', '--homedir', $HomeDir, '--pinentry-mode', 'loopback', '--passphrase-fd', '0') + $Arguments
  $all = @($all | ForEach-Object { & $conv $_ })
  $psi = New-Object System.Diagnostics.ProcessStartInfo
  $psi.FileName = $Gpg
  $psi.Arguments = ($all | ForEach-Object { if ($_ -match '[\s"]') { '"' + ($_ -replace '"', '\"') + '"' } else { $_ } }) -join ' '
  $psi.UseShellExecute = $false; $psi.RedirectStandardInput = $true; $psi.RedirectStandardOutput = $true; $psi.RedirectStandardError = $true
  $psi.CreateNoWindow = $true
  $p = [System.Diagnostics.Process]::Start($psi)
  $p.StandardInput.Write($Passphrase); $p.StandardInput.Close()
  $null = $p.StandardOutput.ReadToEnd(); $err = $p.StandardError.ReadToEnd()
  $p.WaitForExit()
  return [pscustomobject]@{ ExitCode = [int]$p.ExitCode; Stderr = $err }
}

function Get-Sha256([string]$Path) { return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToUpper() }

function Test-ArchiveMagic([string]$Path) {
  # mongodump --archive --gzip comeca com 1F 8B; sem --gzip, com 6D E2 99 81.
  $b = New-Object byte[] 4
  $fs = [System.IO.File]::OpenRead($Path)
  try { $n = $fs.Read($b, 0, 4) } finally { $fs.Close() }
  if ($n -lt 4) { return $false }
  return (($b[0] -eq 0x1F -and $b[1] -eq 0x8B) -or ($b[0] -eq 0x6D -and $b[1] -eq 0xE2 -and $b[2] -eq 0x99 -and $b[3] -eq 0x81))
}

function Test-PortFree([int]$Port) {
  $l = $null
  try { $l = New-Object System.Net.Sockets.TcpListener([System.Net.IPAddress]::Parse('127.0.0.1'), $Port); $l.Start(); return $true }
  catch { return $false }
  finally { if ($l) { $l.Stop() } }
}

function Wait-Port([int]$Port, [System.Diagnostics.Process]$Proc, [int]$TimeoutSec) {
  $deadline = (Get-Date).AddSeconds($TimeoutSec)
  while ((Get-Date) -lt $deadline) {
    if ($Proc.HasExited) { return $false }
    $c = New-Object System.Net.Sockets.TcpClient
    try { $c.Connect('127.0.0.1', $Port); if ($c.Connected) { $c.Close(); return $true } } catch { } finally { $c.Close() }
    Start-Sleep -Milliseconds 500
  }
  return $false
}

function Get-DumpCounts([string]$LogText) {
  # Le "done dumping db.col (N documents)" do log do mongodump -> hashtable col -> N
  $h = @{}
  foreach ($m in [regex]::Matches($LogText, 'done dumping ([A-Za-z0-9_\-]+)\.(\S+) \((\d+) documents?\)')) { $h[$m.Groups[1].Value + '.' + $m.Groups[2].Value] = [int]$m.Groups[3].Value }
  return $h
}

function Get-RestoreCounts([string]$LogText) {
  $h = @{}; $failed = 0
  foreach ($m in [regex]::Matches($LogText, 'finished restoring ([A-Za-z0-9_\-]+)\.(\S+) \((\d+) documents?, (\d+) failures?\)')) {
    $h[$m.Groups[1].Value + '.' + $m.Groups[2].Value] = [int]$m.Groups[3].Value; $failed += [int]$m.Groups[4].Value
  }
  return [pscustomobject]@{ Counts = $h; Failures = $failed }
}

function Write-RunLog([string]$LogDir, [string]$Line) {
  # Registro de execucao (CSV simples) sem dados sensiveis.
  New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
  $f = Join-Path $LogDir 'backup-runs.csv'
  if (-not (Test-Path -LiteralPath $f)) { 'timestamp_local,operacao,banco,resultado,detalhe' | Set-Content -LiteralPath $f -Encoding UTF8 }
  Add-Content -LiteralPath $f -Value $Line -Encoding UTF8
}
