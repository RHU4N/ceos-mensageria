<#
  Guarda MONGO_URI e a passphrase em arquivos DPAPI (so o usuario atual, nesta maquina, consegue ler).
  Interativo: usa Read-Host -AsSecureString (nada vai para argumentos, historico ou logs). NAO executar sem decidir onde
  guardar a passphrase de recuperacao (gerenciador de senhas da equipe): perder a passphrase = perder os backups.
#>
$ErrorActionPreference = 'Stop'
$dir = Join-Path $env:LOCALAPPDATA 'ceos-backup\secrets'
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$acl = New-Object System.Security.AccessControl.DirectorySecurity; $acl.SetAccessRuleProtection($true, $false)
$me = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$acl.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule($me, 'FullControl', 'ContainerInherit,ObjectInherit', 'None', 'Allow')))
Set-Acl -LiteralPath $dir -AclObject $acl
$uri = Read-Host 'MONGO_URI (somente leitura recomendada)' -AsSecureString
$p1 = Read-Host 'Passphrase de criptografia (>= 16 caracteres)' -AsSecureString
$p2 = Read-Host 'Repita a passphrase' -AsSecureString
function Plain($s) { $b = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($s); try { [Runtime.InteropServices.Marshal]::PtrToStringBSTR($b) } finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($b) } }
if ((Plain $p1) -ne (Plain $p2) -or (Plain $p1).Length -lt 16) { throw 'Passphrases diferentes ou curtas demais.' }
$uri | Export-Clixml -LiteralPath (Join-Path $dir 'mongo-uri.xml')
$p1 | Export-Clixml -LiteralPath (Join-Path $dir 'backup-passphrase.xml')
'Segredos gravados com DPAPI em ' + $dir
