<#
.SYNOPSIS
  Rotina de backup diario CEOS (PREPARADA, nao agendada). Executa backup cifrado de cada banco, verifica a ultima copia
  por restauracao isolada (semanal ou -ForceVerify), confere a "frescura" e registra alerta local em caso de falha.
.DESCRIPTION
  Segredos NAO ficam em argumentos nem em texto claro: vem de arquivos DPAPI (Export-Clixml/SecureString) do usuario atual,
  criados por setup-backup-secrets.ps1:  %LOCALAPPDATA%\ceos-backup\secrets\mongo-uri.xml e backup-passphrase.xml
  Frequencia sugerida: diaria (03:00). Retencao: -KeepDaily 7 (mais recentes) por banco; copia semanal e externa = ver 02-BACKUP.md.
  Alerta: arquivo logs\ALERTA-BACKUP.txt + evento no Log de Aplicativos do Windows (fonte CEOS-Backup, se existir) + exit code != 0.
#>
[CmdletBinding()]
param(
  [string[]]$Databases = @('ceos_prod', 'ceos_dev'),
  [ValidateRange(1, 365)][int]$KeepDaily = 7,
  [string]$Root,
  [int]$MaxAgeHours = 30,
  [switch]$ForceVerify,
  [switch]$DryRun
)
$ErrorActionPreference = 'Stop'
if (-not $Root) { $Root = Split-Path $PSScriptRoot -Parent }   # nao usar $PSScriptRoot no bloco param (vazio no PS 5.1 com -File)
. (Join-Path $PSScriptRoot 'backup-common.ps1')
$ps = (Get-Command powershell.exe).Source
$logDir = Join-Path $Root 'logs'; $alert = Join-Path $logDir 'ALERTA-BACKUP.txt'
$secDir = Join-Path $env:LOCALAPPDATA 'ceos-backup\secrets'
$failures = @()

function Get-PlainFromDpapi([string]$Path) {
  if (-not (Test-Path -LiteralPath $Path)) { throw "Segredo DPAPI ausente: $(Split-Path $Path -Leaf). Rode setup-backup-secrets.ps1." }
  $ss = Import-Clixml -LiteralPath $Path
  $b = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($ss)
  try { return [System.Runtime.InteropServices.Marshal]::PtrToStringBSTR($b) } finally { [System.Runtime.InteropServices.Marshal]::ZeroFreeBSTR($b) }
}

try {
  $uri = Get-PlainFromDpapi (Join-Path $secDir 'mongo-uri.xml')
  $pass = Get-PlainFromDpapi (Join-Path $secDir 'backup-passphrase.xml')
  if ($DryRun) { 'DRYRUN OK: segredos DPAPI legiveis e ferramentas presentes.'; $null = Get-ToolPath $Root 'mongodump.exe'; $null = Get-ToolPath $Root 'gpg.exe'; return }
  $env:MONGO_URI = $uri; $env:BACKUP_PASSPHRASE = $pass
  $out = Join-Path $Root 'protected'
  foreach ($db in $Databases) {
    Assert-SafeName $db 'Database'
    $o = & $ps -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'backup-protect.ps1') -Database $db -Keep $KeepDaily -Root $Root -OutputDir $out 2>&1 | Out-String
    if ($LASTEXITCODE -ne 0) { $failures += "backup $db falhou"; continue }
    # verificacao por restauracao isolada: segunda-feira ou -ForceVerify
    if ($ForceVerify -or (Get-Date).DayOfWeek -eq 'Monday') {
      $latest = Get-ChildItem $out -File | Where-Object { $_.Name -match ('^ceos-' + [regex]::Escape($db) + '-\d{8}-\d{6}\.archive\.gz\.gpg$') } | Sort-Object Name -Descending | Select-Object -First 1
      $port = 0; foreach ($p in 27300..27340) { if (Test-PortFree $p) { $port = $p; break } }
      $o = & $ps -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'verify-and-restore-isolated.ps1') -File $latest.FullName -Database $db -Port $port -Root $Root 2>&1 | Out-String
      if ($LASTEXITCODE -ne 0) { $failures += "verificacao de restauracao $db falhou" }
    }
    # frescura: ultimo .gpg com no maximo $MaxAgeHours horas
    $new = Get-ChildItem $out -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -match ('^ceos-' + [regex]::Escape($db) + '-\d{8}-\d{6}\.archive\.gz\.gpg$') } | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if (-not $new -or $new.LastWriteTime -lt (Get-Date).AddHours(-$MaxAgeHours)) { $failures += "backup de $db desatualizado (> $MaxAgeHours h)" }
  }
}
catch { $failures += ($_.Exception.Message -replace 'mongodb(\+srv)?://\S+', '<uri-omitida>') }
finally { Remove-Item Env:MONGO_URI, Env:BACKUP_PASSPHRASE -ErrorAction SilentlyContinue }

if ($failures.Count -gt 0) {
  $msg = "{0} FALHAS no backup CEOS: {1}" -f (Get-Date).ToString('s'), ($failures -join '; ')
  New-Item -ItemType Directory -Force -Path $logDir | Out-Null
  Add-Content -LiteralPath $alert -Value $msg -Encoding UTF8
  try { if ([System.Diagnostics.EventLog]::SourceExists('CEOS-Backup')) { Write-EventLog -LogName Application -Source 'CEOS-Backup' -EntryType Error -EventId 4001 -Message $msg } } catch { }
  [Console]::Error.WriteLine($msg); exit 1
}
'Backup diario CEOS concluido sem falhas.'; exit 0
