# Entrega das US24, US29 e US36 — 14/11/2026

O fluxo publicado foi validado: HTTP Azure → Queue Storage → Queue Trigger →
LoginAPICeos → MongoDB Atlas → consulta REST autenticada. As filas principal e
poison terminaram vazias e o Consumer está habilitado.

## Código e publicação

| Repositório | Branch da entrega | PR |
| --- | --- | --- |
| ceos-mensageria | feat/SCRUM-63-68-75-mensageria → main | [#1](https://github.com/RHU4N/ceos-mensageria/pull/1) |
| LoginAPICeos | feat/SCRUM-75-iot-ingestion → master | [#9](https://github.com/RHU4N/LoginAPICeos/pull/9), merge c4642fa |
| MathAPI, Ceos, CeosApp | Auditoria; aplicações preservadas | Sem alteração de código |

Commits Backend: 9dcfc79 (ingestão segura), 61dda4d (testes/CI), 6e32ee6
(documentação). Mensageria: a2da353 (Queue Trigger), c611cec (recuperação),
6ce34d0 (testes), afaeb4c/cfd4282 (documentação/evidências), 00726d0/a374d92
(empacotamento de produção). Os commits finais constam da PR.

A auditoria contém branches, commits exclusivos e diferenças em repository-audit.txt,
com PRs em github-pr-audit.json. As cinco principais estavam sincronizadas após fetch.
A branch us20-funcoes-personalizadas possui três commits exclusivos por histórico,
mas seu conteúdo útil já consta da principal. Nenhuma branch foi excluída e não
houve force push.

Azure: func-ceos-iot-v0kc1f, Node 22, FC1/512 MB, East US 2, HTTPS obrigatório.
Storage stceosiotv0kc1f. Deploy final d96ee401-d654-4c40-972b-ade44cad2ade.
O Consumer foi habilitado após confirmar conta técnica, health e índice únicos.
Render: srv-d12shlruibrs73fiv2jg, commit c4642fa, deploy final de configuração
dep-dbs4186k1f9s73877ong, live.

Não houve Terraform apply/destroy/import, reconstrução de state ou duplicação de
Resource Group, Storage ou Function App. A poison queue foi criada pelo host.

## Implementação

Publisher preservado: Function Key, JSON, quatro campos numéricos finitos, HTTP
400/202 e tratamento das falhas de binding. A escrita remota do output binding é
concluída pelo host; uma falha nesse estágio falha a invocação.

Contrato v1: UUID, deviceId, receivedAt e quatro medições de DHT22/BMP180, com
tipo, valor, unidade, sensorId, physicalSensorId, timestampOrigin e chave estável.
O horário é de recebimento, pois o Wokwi não informa coleta. Envelope antigo e
Base64 são aceitos, sem inventar IDs ou horários.

Consumer: Queue Trigger real, validação completa, HTTPS/chave interna, timeout,
recusa de redirecionamento e exigência de quatro recibos. Falhas são relançadas.
O host exclui a mensagem somente após sucesso da invocação.

Backend: endpoint interno autenticado, proprietário resolvido por configuração,
camadas IoT reutilizadas, índice único e upsert atômico com write concern majority.
Uma falha parcial é completada pelo retry sem transações MongoDB. Conteúdo
divergente sob a mesma chave recebe 409. Consultas JWT conservam o isolamento.

Retry: cinco tentativas totais, visibilityTimeout=30 segundos, batchSize=1,
newBatchThreshold=0 e messageEncoding=none. Poison não é consumida automaticamente.
Replay exige evento, hash e revisão e publica antes de excluir a original.

## Evidências e resultados

| Verificação | Resultado | Artefato |
| --- | --- | --- |
| Mensageria unitária e contrato | 40 testes aprovados | functions/test; CI Node 22 |
| Backend Jest | 61 testes / 17 suítes aprovados | PR #9 / CI |
| MongoDB real isolado | 7 cenários aprovados | Backend tests/integration |
| Pipeline local real | 7 cenários aprovados | local-e2e-evidence.json |
| REST legado | Build, duas suítes Newman e segurança aprovados | CI Backend |
| Pipeline publicado | HTTP 202, fila, consumo e REST 200 | live-e2e-evidence.json |
| Atlas | 4 eventos × 4 medições, índice único confirmado | atlas-evidence.json |
| Consulta publicada | 16 medições da conta técnica | rest-evidence.json |
| Reenvio real | Quatro IDs preservados; nenhuma duplicata | live-e2e-evidence.json |
| Poison Azure | Versão inválida encaminhada pelo host | live-e2e-evidence.json |
| Replay Azure | Evento revisado persistiu quatro medições | Atlas + evidência publicada |
| Sintaxe e segredos atuais | Aprovados; nenhum achado novo | lint e secret-scan.cjs |

Evento controlado: 8233ba6a-eaab-497f-b0e7-db001ed2d10d.
Evento recuperado: 7640b273-2510-4c96-8fd9-bca7191b007f.
As mensagens legadas b85396f6-75d3-477b-82da-4975f2d95041 e
e1324f06-89fa-4f33-ba10-48266e12d7fd também persistiram quatro medições cada.

Os mesmos quatro IDs permaneceram após reenvio do evento pela fila e nova chamada
idempotente ao endpoint interno. A verificação Atlas foi somente leitura. Não
houve limpeza destrutiva no MongoDB de produção.

A CI Node 22 repetiu o pipeline completo com Functions host, Azurite, Express e
MongoDB reais isolados: [execução aprovada](https://github.com/RHU4N/ceos-mensageria/actions/runs/43587306642).
Falhas 503, rede, timeout e persistência parcial foram injetadas apenas no ambiente
isolado. No Azure, uma mensagem sintética inválida comprovou a poison automática.
Somente essa mensagem, identificada por ID/hash, foi removida após o teste.

O replay publicado foi demonstrado com um evento válido semeado explicitamente na
poison; não se afirma que ele sofreu uma falha de Backend induzida em produção.
A persistência desse evento foi confirmada no Atlas e por REST após o replay.

## Segurança e limites

A conta técnica CEOS IoT foi criada após autorização explícita do usuário.
Senha e chave interna ficam em configurações protegidas e arquivos locais
ignorados sob .secrets, sem valores no Git, nos logs ou neste relatório.
O bloqueio inicial de proprietário foi resolvido; o health final retorna 200.
Credenciais locais da conta: .secrets/technical-owner.json.

O teste Wokwi físico/simulado anterior foi relatado pelo usuário. Esta execução
repetiu o mesmo payload por HTTP, sem alegar nova execução física do ESP32.

O output binding real pode reduzir zeros finais da fração ISO; o contrato aceita
essas representações equivalentes. O pacote final usa caminhos POSIX e somente
dependências de produção (5.685.020 bytes). Builds remotos de 649 MB foram
substituídos; endpoint e triggers foram verificados após a correção.
O pacote remoto anterior foi preservado para rollback, que não foi executado.

A idempotência segue o TTL existente de 90 dias. A retenção não foi alterada.
Credenciais MongoDB expostas em commits antigos precisam ser rotacionadas:
esta exposição é anterior à entrega e os valores não são reproduzidos. Nenhum
segredo novo foi versionado. O histórico compartilhado não foi reescrito.

A matriz contém cada uma das 36 subtarefas e todos os critérios das três histórias.
O Jira recebe PRs, commits e evidências efetivamente executadas. Nenhuma issue fora
do escopo foi alterada.
