<#
.SYNOPSIS
  Backup logico MongoDB (somente leitura) + criptografia AES-256 (GnuPG) + SHA-256 + rotacao segura.
.DESCRIPTION
  Requer na SESSAO (nunca em arquivo/argumento): MONGO_URI e BACKUP_PASSPHRASE (>= 16 caracteres).
  Saida: <OutputDir>\ceos-<db>-<yyyyMMdd-HHmmss>.archive.gz.gpg + .sha256 + .meta.json
  - mongodump apenas le o banco de origem; nada e escrito nem apagado nele.
  - A URI vai para um arquivo temporario com ACL restrita ao usuario, sobrescrito e removido SEMPRE (finally).
  - O backup so e considerado valido apos decifrar de volta e comparar o SHA-256 do conteudo.
  - Rotacao: mantem os -Keep mais recentes (minimo 1) e NUNCA remove o arquivo recem-criado.
  - Dumps originais em claro (pasta dumps\) nao sao tocados.
.EXAMPLE
  $env:MONGO_URI = Read-Host; $env:BACKUP_PASSPHRASE = Read-Host   # use leitura segura; nao grave em arquivo
  powershell -File backup-protect.ps1 -Database ceos_prod -Keep 7
#>
[CmdletBinding()]
param(
  [Parameter(Mandatory)][string]$Database,
  [ValidateRange(1, 365)][int]$Keep = 7,
  [string]$Root,
  [string]$LogDir,
  [string]$OutputDir,
  [switch]$DryRun
)
$ErrorActionPreference = 'Stop'
if (-not $Root) { $Root = Split-Path $PSScriptRoot -Parent }   # nao usar $PSScriptRoot no bloco param (vazio no PS 5.1 com -File)
. (Join-Path $PSScriptRoot 'backup-common.ps1')

$tmp = $null; $secrets = @(); $finalEnc = $null; $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$logDir = if ($LogDir) { $LogDir } else { Join-Path $Root 'logs' }
try {
  Assert-SafeName $Database 'Database'
  if (-not (Test-Path -LiteralPath $Root -PathType Container)) { throw 'Root inexistente.' }
  if (-not $OutputDir) { $OutputDir = Join-Path $Root 'protected' }
  if (-not $env:MONGO_URI) { throw 'Defina MONGO_URI na sessao (nao grave em arquivo).' }
  if (-not $env:BACKUP_PASSPHRASE -or $env:BACKUP_PASSPHRASE.Length -lt 16) { throw 'Defina BACKUP_PASSPHRASE (>= 16 caracteres) na sessao.' }
  if ($env:MONGO_URI -notmatch '^mongodb(\+srv)?://') { throw 'MONGO_URI com formato invalido.' }
  $pw = Get-MongoPassword $env:MONGO_URI
  $secrets = @($pw, $env:BACKUP_PASSPHRASE)

  $dump = Get-ToolPath $Root 'mongodump.exe'
  $gpg = Get-ToolPath $Root 'gpg.exe'
  New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null
  $outFull = (Resolve-Path -LiteralPath $OutputDir).Path
  $free = (Get-PSDrive -Name ([System.IO.Path]::GetPathRoot($outFull).Substring(0, 1))).Free
  if ($free -lt 200MB) { throw 'Espaco livre insuficiente (< 200 MB) no destino.' }
  if ($DryRun) { 'DRYRUN OK: parametros, ferramentas, variaveis e espaco validados. Nada foi executado.'; return }

  $tmp = New-SecureTempDir 'bkp'
  $gpgHome = Join-Path $tmp 'gnupg'; New-Item -ItemType Directory -Path $gpgHome | Out-Null
  $plain = Join-Path $tmp 'dump.archive.gz'
  $cfg = Join-Path $tmp 'dump.yaml'

  # Arquivo de configuracao do mongodump com a URI (YAML entre aspas); fica so na pasta segura temporaria.
  $uriEsc = $env:MONGO_URI.Replace('\', '\\').Replace('"', '\"')
  [System.IO.File]::WriteAllText($cfg, ('uri: "' + $uriEsc + '"' + "`n"), (New-Object System.Text.UTF8Encoding($false)))

  $rc = Invoke-ToolFile $dump @("--config=$cfg", "--db=$Database", '--gzip', "--archive=$plain") (Join-Path $tmp 'dump.out') (Join-Path $tmp 'dump.err')
  $dumpLog = ''
  foreach ($f in 'dump.out', 'dump.err') { $p = Join-Path $tmp $f; if (Test-Path -LiteralPath $p) { $dumpLog += (Get-Content -LiteralPath $p -Raw -ErrorAction SilentlyContinue) } }
  $dumpLogSafe = Protect-Text $dumpLog $secrets
  New-Item -ItemType Directory -Force -Path $logDir | Out-Null
  Set-Content -LiteralPath (Join-Path $logDir "protect-dump-$Database-$stamp.log") -Value $dumpLogSafe -Encoding UTF8
  if ($rc -ne 0) { throw "mongodump falhou (codigo $rc). Veja logs\protect-dump-$Database-$stamp.log (URI/senha mascaradas)." }
  Remove-Item -LiteralPath $cfg -Force   # URI some da pasta assim que o dump termina
  if (-not (Test-Path -LiteralPath $plain) -or (Get-Item -LiteralPath $plain).Length -lt 32) { throw 'Dump ausente ou pequeno demais.' }
  if (-not (Test-ArchiveMagic $plain)) { throw 'Dump com assinatura de arquivo invalida.' }
  $counts = Get-DumpCounts $dumpLog
  if ($counts.Count -eq 0) { throw 'Nenhuma colecao reportada pelo mongodump; backup rejeitado (banco vazio ou inexistente).' }
  $plainHash = Get-Sha256 $plain; $plainBytes = (Get-Item -LiteralPath $plain).Length

  # Criptografia: AES-256, S2K iterado SHA-512, integridade (MDC) do GnuPG; sem compressao (ja comprimido).
  $partial = Join-Path $outFull "ceos-$Database-$stamp.archive.gz.gpg.partial"
  $final = Join-Path $outFull "ceos-$Database-$stamp.archive.gz.gpg"
  if (Test-Path -LiteralPath $final) { throw 'Arquivo de destino ja existe; nada sobrescrito.' }
  $r = Invoke-Gpg $gpg @('--symmetric', '--cipher-algo', 'AES256', '--s2k-mode', '3', '--s2k-digest-algo', 'SHA512', '--s2k-count', '65011712', '--compress-algo', 'none', '--output', $partial, $plain) $env:BACKUP_PASSPHRASE $gpgHome
  if ($r.ExitCode -ne 0 -or -not (Test-Path -LiteralPath $partial)) { throw "Criptografia falhou (gpg $($r.ExitCode))." }

  # Prova de recuperacao: decifra para a pasta segura e compara o SHA-256 do conteudo.
  $check = Join-Path $tmp 'check.archive.gz'
  $r = Invoke-Gpg $gpg @('--decrypt', '--output', $check, $partial) $env:BACKUP_PASSPHRASE $gpgHome
  if ($r.ExitCode -ne 0 -or -not (Test-Path -LiteralPath $check) -or (Get-Sha256 $check) -ne $plainHash) {
    Remove-Item -LiteralPath $partial -Force -ErrorAction SilentlyContinue
    throw 'Verificacao de decifragem falhou; backup descartado.'
  }
  Move-Item -LiteralPath $partial -Destination $final
  $finalEnc = $final
  $encHash = Get-Sha256 $final; $encBytes = (Get-Item -LiteralPath $final).Length
  "$encHash  $(Split-Path $final -Leaf)" | Set-Content -LiteralPath "$final.sha256" -Encoding ASCII
  $meta = [ordered]@{
    schema = 1; database = $Database; createdLocal = (Get-Date).ToString('s'); plainBytes = $plainBytes; plainSha256 = $plainHash
    encryptedBytes = $encBytes; encryptedSha256 = $encHash; cipher = 'AES256 (GnuPG simetrico, S2K SHA512 x 65011712, MDC)'
    collections = $counts; totalDocuments = ($counts.Values | Measure-Object -Sum).Sum
  }
  ($meta | ConvertTo-Json -Depth 4) | Set-Content -LiteralPath "$final.meta.json" -Encoding UTF8

  # Rotacao segura: so arquivos com nome estritamente igual ao padrao deste banco; o recem-criado nunca entra.
  $rx = '^ceos-' + [regex]::Escape($Database) + '-\d{8}-\d{6}\.archive\.gz\.gpg$'
  $all = @(Get-ChildItem -LiteralPath $outFull -File | Where-Object { $_.Name -match $rx } | Sort-Object Name -Descending)
  $victims = @($all | Where-Object { $_.FullName -ne $final } | Select-Object -Skip ($Keep - 1))
  foreach ($v in $victims) {
    Remove-Item -LiteralPath $v.FullName, "$($v.FullName).sha256", "$($v.FullName).meta.json" -Force -ErrorAction SilentlyContinue
    "rotacionado $($v.Name)"
  }
  Write-RunLog $logDir ("{0},backup,{1},OK,{2} (docs={3};bytes={4};mantidos<={5})" -f (Get-Date).ToString('s'), $Database, (Split-Path $final -Leaf), $meta.totalDocuments, $encBytes, $Keep)
  "OK $(Split-Path $final -Leaf) bytes=$encBytes sha256=$encHash docs=$($meta.totalDocuments)"
  exit 0
}
catch {
  $msg = Protect-Text $_.Exception.Message $secrets
  try { Write-RunLog $logDir ("{0},backup,{1},FALHA,{2}" -f (Get-Date).ToString('s'), $Database, ($msg -replace '[,\r\n]', ' ')) } catch { }
  [Console]::Error.WriteLine("FALHA: $msg")
  exit 1
}
finally {
  Remove-SecureTemp $tmp
}
