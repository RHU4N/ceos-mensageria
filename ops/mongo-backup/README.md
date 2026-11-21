# Backup lógico do MongoDB do CEOS (A02)

Scripts PowerShell (Windows PowerShell 5.1) para backup cifrado, verificação e restauração **isolada** dos bancos `ceos_prod` e `ceos_dev`. Este diretório versiona **somente** scripts, testes com dados fictícios e documentação. Dados, backups, binários e logs ficam fora do Git (ver `.gitignore`).

## Estado (16/11/2026)

| Item | Estado |
|---|---|
| `mongodump` de `ceos_prod` e `ceos_dev` + restauração isolada (73 e 17 documentos, 0 falhas) | Executado manualmente uma vez (evidência no relatório A02, fora deste repositório) |
| Correção dos scripts (exit code, `-Keep`, URI temporária, criptografia, limpeza) | Concluída; `selftest-backup.ps1` 20/20 com dados fictícios |
| Criptografia dos dumps reais existentes | **Não executada** (aguarda definição da guarda da passphrase) |
| Cópia externa | **Não implementada** (aguarda destino aprovado) |
| Agendamento diário | **Preparado, não registrado** |

## Pré-requisitos (fora do Git)

- Git for Windows (fornece `C:\Program Files\Git\usr\bin\gpg.exe`).
- Ferramentas portáteis oficiais em `ops/mongo-backup/tools/` (ignorada pelo Git):
  - MongoDB Database Tools 100.10.0 (`mongodump`, `mongorestore`) → `tools/dbtools/…`
  - MongoDB Community 8.0.4 portátil (`mongod`, só para restauração isolada) → `tools/mongod/…`
  - Downloads: <https://www.mongodb.com/try/download/database-tools> e <https://www.mongodb.com/try/download/community>
- Para o teste automatizado: Node.js e uma pasta `node_modules/mongodb` de qualquer projeto local (ex.: LoginAPICeos após `npm ci`).

## Scripts

| Script | Função |
|---|---|
| `scripts/backup-protect.ps1` | `mongodump` (somente leitura) → AES-256 (GnuPG) → prova de decifragem → SHA-256 → `.meta.json` com contagens → rotação segura (`-Keep` 1–365) |
| `scripts/verify-and-restore-isolated.ps1` | Confere SHA-256 → decifra → sobe `mongod` em **127.0.0.1** numa porta livre e diretório temporário → `mongorestore` **sem `--drop`** → compara contagens por coleção; qualquer falha retorna exit code 1 |
| `scripts/backup-common.ps1` | Funções comuns (pasta temporária com ACL do usuário, limpeza segura, mascaramento de segredos, execução com exit code real) |
| `scripts/selftest-backup.ps1` + `selftest-seed.cjs` | Teste ponta a ponta com dados **fictícios** (20 verificações) |
| `scripts/scheduled-backup.ps1` | Rotina diária proposta (backup dos dois bancos, verificação semanal por restauração, alerta local) |
| `scripts/setup-backup-secrets.ps1` | Grava `MONGO_URI` e passphrase com DPAPI (somente o usuário atual na máquina atual) |
| `scripts/register-backup-task.ps1` | Mostra a tarefa agendada; só registra com `-Register` |

## Regras de segurança

- Segredos só na **sessão** (`MONGO_URI`, `BACKUP_PASSPHRASE` ≥ 16 caracteres) ou em DPAPI; nunca em arquivos versionados, argumentos de linha de comando ou logs.
- A URI vai para um arquivo temporário em pasta com ACL exclusiva do usuário e é sobrescrita e apagada no `finally`, inclusive em erro. Logs mascaram URI e senha.
- A passphrase entra no GnuPG por stdin (`--passphrase-fd 0`).
- Criptografia: GnuPG simétrico **AES256**, S2K SHA-512 com 65.011.712 iterações, verificação de integridade (MDC). O backup só é aceito depois de decifrado de volta com o mesmo SHA-256 do conteúdo.
- Restauração **nunca** usa o Atlas: destino fixo em loopback, porta livre (porta ocupada é recusada), `--nsInclude=<banco>.*`, banco precisa coincidir com o do backup.
- Dumps originais em claro não são apagados pelos scripts. Perder a passphrase = perder os backups: guardar no gerenciador de senhas da equipe.

## Uso

```powershell
# 1) Carregar segredos SOMENTE na sessão (não salvar em arquivo)
$u = Read-Host 'MONGO_URI (usuário somente leitura)' -AsSecureString
$p = Read-Host 'Passphrase (>= 16)' -AsSecureString
$env:MONGO_URI = [Runtime.InteropServices.Marshal]::PtrToStringBSTR([Runtime.InteropServices.Marshal]::SecureStringToBSTR($u))
$env:BACKUP_PASSPHRASE = [Runtime.InteropServices.Marshal]::PtrToStringBSTR([Runtime.InteropServices.Marshal]::SecureStringToBSTR($p))

# 2) Validar sem executar
powershell -File ops\mongo-backup\scripts\backup-protect.ps1 -Database ceos_prod -DryRun

# 3) Backup cifrado (mantém os 7 mais recentes)
powershell -File ops\mongo-backup\scripts\backup-protect.ps1 -Database ceos_prod -Keep 7

# 4) Verificar por restauração isolada
powershell -File ops\mongo-backup\scripts\verify-and-restore-isolated.ps1 -File ops\mongo-backup\protected\ceos-ceos_prod-<data>.archive.gz.gpg -Database ceos_prod

# 5) Limpar a sessão
Remove-Item Env:MONGO_URI, Env:BACKUP_PASSPHRASE
```

## Teste automatizado (dados fictícios)

```powershell
powershell -ExecutionPolicy Bypass -File ops\mongo-backup\scripts\selftest-backup.ps1 -MongoDriverDir <...>\node_modules\mongodb
```

Cobre: `-Keep 0`, nome inválido e passphrase curta rejeitados; DryRun sem efeito; backup cifrado com contagens; SHA-256; arquivo não está em claro; **nenhuma senha em logs, saída ou destino**; pasta temporária removida; rotação mantém o mais novo; restauração isolada com contagens conferidas; porta ocupada recusada; banco diferente recusado; adulteração (SHA e MDC) rejeitada; senha errada rejeitada; **falha real do `mongorestore` → exit 1**.

## Agendamento (preparado, NÃO ativo)

1. Definir onde guardar a passphrase de recuperação e o destino da cópia externa.
2. `setup-backup-secrets.ps1` (interativo, DPAPI).
3. `register-backup-task.ps1` (simulação) e depois `-Register` (tarefa diária 03:00, 2 reinícios, limite de 1 h).
4. Falhas geram `logs/ALERTA-BACKUP.txt`, evento no Log de Aplicativos (fonte `CEOS-Backup`, se existir) e exit code ≠ 0.
5. Remover: `Unregister-ScheduledTask -TaskName 'CEOS-Backup-Diario' -Confirm:$false`.

Política proposta: diário, 7 cópias recentes por banco + semanal (cópia externa), verificação semanal por restauração. **RPO ≤ 24 h e RTO de 4 h são metas**; medido apenas ~27 s de restauração para o volume atual. Limite: o agendamento depende desta máquina ligada.

## Cópia externa (pendente)

Destino recomendado: container privado em uma conta de armazenamento **diferente** de `stceosiotv0kc1f` (chave comprometida), recebendo somente arquivos `.gpg` já cifrados, acesso por Entra ID/RBAC e soft delete. Não enviar dumps em claro.
