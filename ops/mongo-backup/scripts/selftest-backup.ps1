<#
  Teste isolado dos scripts de backup com dados FICTICIOS em mongod local (portas livres, usuario/senha aleatorios).
  Nao usa Atlas, nao le segredos reais, nao toca dumps reais.
  Uso: powershell -File selftest-backup.ps1 [-MongoDriverDir <pasta node_modules\mongodb>]
  O driver Node "mongodb" so e usado para semear os dados ficticios (qualquer projeto local com npm ci serve).
#>
param([string]$MongoDriverDir)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'backup-common.ps1')
$Root = Split-Path $PSScriptRoot -Parent
$ps = (Get-Command powershell.exe).Source
$results = New-Object System.Collections.ArrayList
function T([string]$name, [bool]$ok, [string]$info = '') { [void]$results.Add([pscustomobject]@{ teste = $name; ok = $ok; info = $info }); "{0}  {1} {2}" -f $(if ($ok) { 'PASS' } else { 'FAIL' }), $name, $info }
function Run([string]$script, [string[]]$a) {
  $ErrorActionPreference = 'Continue'   # stderr nativo nao deve virar excecao (PS 5.1)
  $o = & $ps -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot $script) @a 2>&1
  return [pscustomobject]@{ Code = $LASTEXITCODE; Out = ($o | ForEach-Object { "$_" } | Out-String) }
}

$work = New-SecureTempDir 'selftest'; $procs = @()
$pass = -join ((48..57) + (65..90) + (97..122) | Get-Random -Count 24 | ForEach-Object { [char]$_ })
$phrase = -join ((48..57) + (65..90) + (97..122) | Get-Random -Count 32 | ForEach-Object { [char]$_ })
$mongod = Get-ToolPath $Root 'mongod.exe'; $dump = Get-ToolPath $Root 'mongodump.exe'; $gpg = Get-ToolPath $Root 'gpg.exe'
# Driver Node "mongodb" (somente para semear dados ficticios). Candidatos, em ordem: parametro, variavel de ambiente,
# repositorio LoginAPICeos irmao deste repositorio e layout antigo da pasta a02 (sem caminhos literais nao ASCII).
$repoRoot = Split-Path (Split-Path $Root -Parent) -Parent
$candidatos = @($MongoDriverDir, $env:MONGO_DRIVER_DIR,
  (Join-Path (Split-Path $repoRoot -Parent) 'LoginAPICeos\node_modules\mongodb'),
  (Join-Path $repoRoot 'LoginAPICeos\node_modules\mongodb')) | Where-Object { $_ }
$env:MONGO_DRIVER_DIR = $candidatos | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $env:MONGO_DRIVER_DIR) { throw 'Driver mongodb nao encontrado: informe -MongoDriverDir (pasta node_modules\mongodb de um projeto com npm ci).' }
$srcPort = 0; foreach ($p in 28101..28140) { if (Test-PortFree $p) { $srcPort = $p; break } }
$rstPort = 0; foreach ($p in 28141..28180) { if (Test-PortFree $p) { $rstPort = $p; break } }
$outDir = Join-Path $work 'protected'; New-Item -ItemType Directory -Path $outDir | Out-Null
$tlog = Join-Path $work 'logs'; New-Item -ItemType Directory -Path $tlog | Out-Null   # logs do teste isolados do logs\ real
try {
  # A limpeza deve preservar um alvo fora do escopo, mesmo dentro da pasta de trabalho do proprio teste.
  $guardDir = Join-Path $work 'guard-keep'; [void][IO.Directory]::CreateDirectory($guardDir)
  $guardFile = Join-Path $guardDir 'sentinel.txt'; [IO.File]::WriteAllText($guardFile, 'fictional cleanup guard')
  Remove-SecureTemp $guardDir
  T 'limpeza recusa pasta fora do escopo autorizado' (Test-Path -LiteralPath $guardFile)
  Remove-SecureTemp (Split-Path -Parent $work)
  T 'limpeza recusa apagar a raiz temporaria' (Test-Path -LiteralPath $work)

  # --- origem ficticia: sobe sem auth, semeia, reinicia com auth
  $data = Join-Path $work 'src'; New-Item -ItemType Directory -Path $data | Out-Null
  $pr = Start-Process $mongod "--dbpath `"$data`" --port $srcPort --bind_ip 127.0.0.1 --logpath `"$work\src1.log`"" -PassThru -WindowStyle Hidden
  if (-not (Wait-Port $srcPort $pr 90)) { throw 'mongod de teste nao subiu' }
  $env:SELFTEST_PORT = $srcPort; $env:SELFTEST_DBPASS = $pass
  $ErrorActionPreference = 'Continue'; $seed = node (Join-Path $PSScriptRoot 'selftest-seed.cjs') 2>&1; $seedCode = $LASTEXITCODE; $ErrorActionPreference = 'Stop'
  T 'semente ficticia criada' ($seedCode -eq 0) ($seed | Out-String).Trim()
  Stop-Process -Id $pr.Id -Force; $null = $pr.WaitForExit(15000); Start-Sleep 1
  $pr = Start-Process $mongod "--dbpath `"$data`" --port $srcPort --bind_ip 127.0.0.1 --auth --logpath `"$work\src2.log`"" -PassThru -WindowStyle Hidden; $procs += $pr
  if (-not (Wait-Port $srcPort $pr 90)) { throw 'mongod de teste (auth) nao subiu' }
  # URI do mongod FICTICIO local, montada em tempo de execucao (senha aleatoria descartavel; nenhum segredo no codigo)
  $ub = New-Object System.UriBuilder('mongodb', '127.0.0.1', $srcPort); $ub.UserName = 'bkpuser'; $ub.Password = $pass; $ub.Query = 'authSource=admin'
  $env:MONGO_URI = $ub.Uri.AbsoluteUri
  $env:BACKUP_PASSPHRASE = $phrase

  # --- validacoes de parametros
  $r = Run 'backup-protect.ps1' @('-Database', 'ceos_selftest', '-Keep', '0', '-Root', $Root, '-LogDir', $tlog, '-OutputDir', $outDir); T 'Keep=0 e rejeitado' ($r.Code -ne 0 -and @(Get-ChildItem $outDir).Count -eq 0)
  $r = Run 'backup-protect.ps1' @('-Database', '..\x', '-Root', $Root, '-LogDir', $tlog, '-OutputDir', $outDir); T 'nome de banco invalido e rejeitado' ($r.Code -ne 0)
  $keep = $env:BACKUP_PASSPHRASE; $env:BACKUP_PASSPHRASE = 'curta'
  $r = Run 'backup-protect.ps1' @('-Database', 'ceos_selftest', '-Root', $Root, '-LogDir', $tlog, '-OutputDir', $outDir); T 'passphrase curta e rejeitada' ($r.Code -ne 0); $env:BACKUP_PASSPHRASE = $keep
  $r = Run 'backup-protect.ps1' @('-Database', 'ceos_selftest', '-Root', $Root, '-LogDir', $tlog, '-OutputDir', $outDir, '-DryRun'); T 'DryRun valida sem executar' ($r.Code -eq 0 -and @(Get-ChildItem $outDir).Count -eq 0)

  # --- backup real (ficticio)
  $r = Run 'backup-protect.ps1' @('-Database', 'ceos_selftest', '-Keep', '2', '-Root', $Root, '-LogDir', $tlog, '-OutputDir', $outDir)
  $encs = @(Get-ChildItem $outDir -Filter '*.gpg'); T 'backup cifrado gerado (exit 0)' ($r.Code -eq 0 -and $encs.Count -eq 1) $r.Out.Trim().Split("`n")[-1]
  if ($r.Code -ne 0 -or $encs.Count -ne 1) {
    $diagnostic = Get-ChildItem -LiteralPath $tlog -Filter 'protect-dump-*.log' -File | Sort-Object LastWriteTime -Descending | Select-Object -First 1 | Get-Content -Raw
    throw ('Backup ficticio nao gerado: ' + (Protect-Text $diagnostic @($pass, $phrase)))
  }
  $f1 = $encs[0].FullName
  $meta = Get-Content "$f1.meta.json" -Raw | ConvertFrom-Json
  T 'meta registra 12 documentos (3+5+4)' ($meta.totalDocuments -eq 12)
  T 'sha256 sidecar confere' ((Get-Sha256 $f1) -eq ((Get-Content "$f1.sha256" -TotalCount 1) -split '\s+')[0])
  $head = [System.IO.File]::ReadAllBytes($f1)[0..1]; T 'arquivo nao e gzip/texto em claro (cifrado)' (-not ($head[0] -eq 0x1F -and $head[1] -eq 0x8B))
  # senha/URI nao vazam em logs, saida nem no destino
  $leak = 0
  foreach ($s in $pass, $phrase) { foreach ($d in $tlog, $outDir) { Get-ChildItem $d -Recurse -File -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt (Get-Date).AddMinutes(-30) } | ForEach-Object { if ((Get-Content -LiteralPath $_.FullName -Raw -ErrorAction SilentlyContinue) -like "*$s*") { $leak++ } } } }
  if ($r.Out -like "*$pass*" -or $r.Out -like "*$phrase*") { $leak++ }
  T 'nenhuma senha/passphrase em logs, saida ou destino' ($leak -eq 0)
  $left = @(Get-ChildItem (Join-Path $env:LOCALAPPDATA 'ceos-backup-tmp') -Directory -Filter 'bkp-*' -ErrorAction SilentlyContinue).Count
  T 'pasta temporaria com URI foi removida' ($left -eq 0)

  # --- rotacao com Keep=2: 3 execucoes, restam 2 e o mais novo sobrevive
  Start-Sleep 1; $r = Run 'backup-protect.ps1' @('-Database', 'ceos_selftest', '-Keep', '2', '-Root', $Root, '-LogDir', $tlog, '-OutputDir', $outDir)
  Start-Sleep 1; $r = Run 'backup-protect.ps1' @('-Database', 'ceos_selftest', '-Keep', '2', '-Root', $Root, '-LogDir', $tlog, '-OutputDir', $outDir)
  $encs = @(Get-ChildItem $outDir -Filter '*.gpg' | Sort-Object Name); $newest = $encs[-1].FullName
  T 'rotacao Keep=2 mantem 2 (o mais novo incluso)' ($encs.Count -eq 2 -and $r.Out -match 'OK ' -and (Test-Path "$newest.sha256") -and -not (Test-Path "$f1"))
  $f = $newest

  # --- restauracao isolada valida
  $r = Run 'verify-and-restore-isolated.ps1' @('-File', $f, '-Database', 'ceos_selftest', '-Port', $rstPort, '-Root', $Root, '-LogDir', $tlog); T 'restauracao isolada OK com contagens conferidas' ($r.Code -eq 0 -and $r.Out -match 'Contagens conferem') ($r.Out.Trim().Split("`n")[-1])
  T 'mongod de restauracao encerrado e temp removido' ((Test-PortFree $rstPort) -and @(Get-ChildItem (Join-Path $env:LOCALAPPDATA 'ceos-backup-tmp') -Directory -Filter 'rst-*' -ErrorAction SilentlyContinue).Count -eq 0)
  # --- porta ocupada (a origem esta na srcPort)
  $r = Run 'verify-and-restore-isolated.ps1' @('-File', $f, '-Database', 'ceos_selftest', '-Port', $srcPort, '-Root', $Root, '-LogDir', $tlog); T 'porta em uso e recusada (nao restaura em servidor existente)' ($r.Code -ne 0 -and $r.Out -match 'em uso')
  # --- banco errado
  $r = Run 'verify-and-restore-isolated.ps1' @('-File', $f, '-Database', 'ceos_prod', '-Port', $rstPort, '-Root', $Root, '-LogDir', $tlog); T 'banco diferente do backup e recusado' ($r.Code -ne 0)

  # --- adulteracao: byte alterado => SHA diverge
  $bad = Join-Path $work 'adulterado.archive.gz.gpg'; Copy-Item $f $bad; Copy-Item "$f.sha256" "$bad.sha256"; Copy-Item "$f.meta.json" "$bad.meta.json"
  $bytes = [System.IO.File]::ReadAllBytes($bad); $bytes[$bytes.Length - 5] = $bytes[$bytes.Length - 5] -bxor 0xFF; [System.IO.File]::WriteAllBytes($bad, $bytes)
  $r = Run 'verify-and-restore-isolated.ps1' @('-File', $bad, '-Database', 'ceos_selftest', '-Port', $rstPort, '-Root', $Root, '-LogDir', $tlog); T 'arquivo adulterado: SHA diverge' ($r.Code -ne 0 -and $r.Out -match 'SHA-256 diverge')
  # adulteracao com SHA "corrigido" => MDC do GnuPG deve falhar
  "$(Get-Sha256 $bad)  $(Split-Path $bad -Leaf)" | Set-Content "$bad.sha256" -Encoding ASCII
  $r = Run 'verify-and-restore-isolated.ps1' @('-File', $bad, '-Database', 'ceos_selftest', '-Port', $rstPort, '-Root', $Root, '-LogDir', $tlog); T 'adulteracao com SHA refeito: decifragem rejeita' ($r.Code -ne 0 -and $r.Out -match 'decifrar')
  # --- senha errada
  $keep = $env:BACKUP_PASSPHRASE; $env:BACKUP_PASSPHRASE = 'senha-totalmente-errada-123'
  $r = Run 'verify-and-restore-isolated.ps1' @('-File', $f, '-Database', 'ceos_selftest', '-Port', $rstPort, '-Root', $Root, '-LogDir', $tlog); T 'senha errada falha' ($r.Code -ne 0 -and $r.Out -match 'decifrar'); $env:BACKUP_PASSPHRASE = $keep

  # --- falha real do mongorestore (arquivo truncado, magic valido, SHA e GPG validos) deve propagar exit != 0
  $env:BACKUP_PASSPHRASE = $phrase
  $cfg = Join-Path $work 'd.yaml'; [System.IO.File]::WriteAllText($cfg, ('uri: "' + $env:MONGO_URI.Replace('\', '\\') + '"' + "`n"), (New-Object System.Text.UTF8Encoding($false)))
  $full = Join-Path $work 'full.archive.gz'; $null = Invoke-ToolFile $dump @("--config=$cfg", '--db=ceos_selftest', '--gzip', "--archive=$full") "$work\o1" "$work\e1"; Remove-Item $cfg -Force
  $b = [System.IO.File]::ReadAllBytes($full); $trunc = Join-Path $work 'trunc.archive.gz'; [System.IO.File]::WriteAllBytes($trunc, $b[0..([int]($b.Length / 2))])
  $gh = Join-Path $work 'gh'; New-Item -ItemType Directory -Path $gh | Out-Null
  $tenc = Join-Path $work 'ceos-ceos_selftest-20200101-000000.archive.gz.gpg'
  $null = Invoke-Gpg $gpg @('--symmetric', '--cipher-algo', 'AES256', '--compress-algo', 'none', '--output', $tenc, $trunc) $phrase $gh
  "$(Get-Sha256 $tenc)  $(Split-Path $tenc -Leaf)" | Set-Content "$tenc.sha256" -Encoding ASCII
  $r = Run 'verify-and-restore-isolated.ps1' @('-File', $tenc, '-Database', 'ceos_selftest', '-Port', $rstPort, '-Root', $Root, '-LogDir', $tlog); T 'mongorestore com erro => script falha (exit code propagado)' ($r.Code -ne 0 -and $r.Out -match 'mongorestore') ($r.Out.Trim().Split("`n")[-1])
  # --- original antigo: comprova a falha que existia (documentacao)
}
catch { T 'execucao do harness' $false $_.Exception.Message }
finally {
  foreach ($p in $procs) { try { if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force } } catch { } }
  Start-Sleep 1; Remove-SecureTemp $work
  Remove-Item Env:MONGO_URI, Env:BACKUP_PASSPHRASE, Env:SELFTEST_DBPASS, Env:SELFTEST_PORT, Env:MONGO_DRIVER_DIR -ErrorAction SilentlyContinue
}
$fail = @($results | Where-Object { -not $_.ok }).Count
"`nRESUMO: $($results.Count - $fail) PASS / $fail FAIL"
exit $(if ($fail -eq 0) { 0 } else { 1 })
