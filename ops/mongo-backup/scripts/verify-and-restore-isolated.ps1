<#
.SYNOPSIS
  Valida SHA-256, decifra e restaura em um mongod LOCAL ISOLADO (127.0.0.1). Nunca toca o Atlas nem producao.
.DESCRIPTION
  Requer BACKUP_PASSPHRASE na sessao. O destino e sempre loopback, em porta livre, com diretorio de dados temporario
  (ACL restrita), apagado ao final mesmo em caso de erro. Nao usa --drop. Nao le MONGO_URI.
  Falha (exit code != 0) se: SHA diverge, decifragem falha (senha errada/arquivo adulterado), mongorestore retorna
  erro, ha documentos com falha, ou as contagens por colecao diferem das registradas no .meta.json do backup.
.EXAMPLE
  powershell -File verify-and-restore-isolated.ps1 -File ..\protected\ceos-ceos_prod-20261116-180000.archive.gz.gpg -Database ceos_prod
#>
[CmdletBinding()]
param(
  [Parameter(Mandatory)][string]$File,
  [Parameter(Mandatory)][string]$Database,
  [ValidateRange(1024, 65535)][int]$Port = 27018,
  [string]$Root,
  [string]$LogDir
)
$ErrorActionPreference = 'Stop'
if (-not $Root) { $Root = Split-Path $PSScriptRoot -Parent }   # nao usar $PSScriptRoot no bloco param (vazio no PS 5.1 com -File)
. (Join-Path $PSScriptRoot 'backup-common.ps1')

$tmp = $null; $mongodProc = $null; $logDir = if ($LogDir) { $LogDir } else { Join-Path $Root 'logs' }; $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$secrets = @($env:BACKUP_PASSPHRASE)
try {
  Assert-SafeName $Database 'Database'
  if (-not $env:BACKUP_PASSPHRASE) { throw 'Defina BACKUP_PASSPHRASE na sessao.' }
  if (-not (Test-Path -LiteralPath $File -PathType Leaf)) { throw 'Arquivo de backup inexistente.' }
  $enc = (Resolve-Path -LiteralPath $File).Path
  if ((Get-Item -LiteralPath $enc).Length -lt 64) { throw 'Arquivo de backup pequeno demais (corrompido?).' }

  # 1) SHA-256 antes de qualquer decifragem
  $shaFile = "$enc.sha256"
  if (-not (Test-Path -LiteralPath $shaFile)) { throw 'Arquivo .sha256 ausente; recuse restaurar sem verificar.' }
  $expected = ((Get-Content -LiteralPath $shaFile -TotalCount 1) -split '\s+')[0].ToUpper()
  if ($expected -notmatch '^[0-9A-F]{64}$') { throw '.sha256 com formato invalido.' }
  if ((Get-Sha256 $enc) -ne $expected) { throw 'SHA-256 diverge: arquivo corrompido ou alterado. Nada foi restaurado.' }
  'SHA-256 confere'

  $metaPath = "$enc.meta.json"; $meta = $null
  if (Test-Path -LiteralPath $metaPath) { $meta = Get-Content -LiteralPath $metaPath -Raw | ConvertFrom-Json }
  if ($meta -and $meta.database -ne $Database) { throw "O backup e do banco '$($meta.database)', nao '$Database'." }

  $gpg = Get-ToolPath $Root 'gpg.exe'
  $mongorestore = Get-ToolPath $Root 'mongorestore.exe'
  $mongod = Get-ToolPath $Root 'mongod.exe'
  if (-not (Test-PortFree $Port)) { throw "Porta $Port em uso: recusando restaurar em servidor desconhecido. Escolha outra porta com -Port." }
  $free = (Get-PSDrive -Name ($env:LOCALAPPDATA.Substring(0, 1))).Free
  if ($free -lt 500MB) { throw 'Espaco livre insuficiente (< 500 MB) para restauracao temporaria.' }

  $tmp = New-SecureTempDir 'rst'
  $gpgHome = Join-Path $tmp 'gnupg'; New-Item -ItemType Directory -Path $gpgHome | Out-Null
  $dataDir = Join-Path $tmp 'data'; New-Item -ItemType Directory -Path $dataDir | Out-Null
  $plain = Join-Path $tmp 'dump.archive.gz'

  # 2) Decifrar (senha errada ou adulteracao => erro)
  $r = Invoke-Gpg $gpg @('--decrypt', '--output', $plain, $enc) $env:BACKUP_PASSPHRASE $gpgHome
  if ($r.ExitCode -ne 0 -or -not (Test-Path -LiteralPath $plain)) { throw "Falha ao decifrar (senha incorreta ou arquivo adulterado; gpg $($r.ExitCode))." }
  if ($meta -and (Get-Sha256 $plain) -ne $meta.plainSha256.ToUpper()) { throw 'Conteudo decifrado nao confere com o SHA-256 registrado no backup.' }
  if (-not (Test-ArchiveMagic $plain)) { throw 'Conteudo decifrado nao parece um arquivo mongodump.' }

  # 3) mongod isolado, somente loopback
  $mArgs = "--dbpath `"$dataDir`" --port $Port --bind_ip 127.0.0.1 --logpath `"$(Join-Path $tmp 'mongod.log')`""
  $mongodProc = Start-Process -FilePath $mongod -ArgumentList $mArgs -PassThru -WindowStyle Hidden
  if (-not (Wait-Port $Port $mongodProc 90)) { throw 'mongod isolado nao ficou pronto (veja o espaco em disco e a porta).' }

  # 4) Restaurar: URI fixa em loopback; sem --drop; so o banco pedido
  $target = "mongodb://127.0.0.1:$Port"
  if ($target -notmatch '^mongodb://127\.0\.0\.1:\d+$') { throw 'Destino nao e loopback.' }
  $rc = Invoke-ToolFile $mongorestore @("--uri=$target", '--gzip', "--archive=$plain", "--nsInclude=$Database.*") (Join-Path $tmp 'rst.out') (Join-Path $tmp 'rst.err')
  $log = ''
  foreach ($f in 'rst.out', 'rst.err') { $p = Join-Path $tmp $f; if (Test-Path -LiteralPath $p) { $log += (Get-Content -LiteralPath $p -Raw -ErrorAction SilentlyContinue) } }
  New-Item -ItemType Directory -Force -Path $logDir | Out-Null
  Set-Content -LiteralPath (Join-Path $logDir "verify-restore-$Database-$stamp.log") -Value (Protect-Text $log $secrets) -Encoding UTF8
  if ($rc -ne 0) { throw "mongorestore falhou (codigo $rc); restauracao NAO validada." }

  # 5) Validacao de contagens
  $res = Get-RestoreCounts $log
  if ($res.Counts.Count -eq 0) { throw 'mongorestore nao reportou nenhuma colecao restaurada.' }
  if ($res.Failures -gt 0) { throw "$($res.Failures) documento(s) com falha na restauracao." }
  if ($meta) {
    foreach ($k in $meta.collections.PSObject.Properties.Name) {
      $exp = [int]$meta.collections.$k
      if (-not $res.Counts.ContainsKey($k)) { throw "Colecao $k ausente na restauracao." }
      if ($res.Counts[$k] -ne $exp) { throw "Contagem diverge em ${k}: esperado $exp, restaurado $($res.Counts[$k])." }
    }
    "Contagens conferem com o backup ($($res.Counts.Count) colecoes)."
  } else { 'AVISO: sem .meta.json; contagens nao puderam ser comparadas com o original.' }
  $total = ($res.Counts.Values | Measure-Object -Sum).Sum
  Write-RunLog $logDir ("{0},restore-isolado,{1},OK,{2} (docs={3};porta={4})" -f (Get-Date).ToString('s'), $Database, (Split-Path $enc -Leaf), $total, $Port)
  "OK restauracao isolada validada: $total documentos em $($res.Counts.Count) colecoes."
  exit 0
}
catch {
  $msg = Protect-Text $_.Exception.Message $secrets
  try { Write-RunLog $logDir ("{0},restore-isolado,{1},FALHA,{2}" -f (Get-Date).ToString('s'), $Database, ($msg -replace '[,\r\n]', ' ')) } catch { }
  [Console]::Error.WriteLine("FALHA: $msg")
  exit 1
}
finally {
  if ($mongodProc -and -not $mongodProc.HasExited) { try { Stop-Process -Id $mongodProc.Id -Force; $null = $mongodProc.WaitForExit(15000) } catch { } }
  Start-Sleep -Milliseconds 500
  Remove-SecureTemp $tmp
}
