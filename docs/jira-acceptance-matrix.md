# Matriz de rastreabilidade Jira

Fonte: leitura direta do Jira em 14/11/2026. Escopo: 3 histórias e 36 subtarefas.
As subtarefas não têm descrição adicional no Jira; o critério abaixo deriva de seu
título e dos critérios da história. O texto integral lido está em jira-scope.json.
Não foram modificadas US22, US23, US42 ou tarefas fora deste escopo.

Status de código/teste local não significa conclusão da issue. O fluxo publicado
aguarda conta proprietária ativa; o Consumer Azure permanece desabilitado.

## As 36 subtarefas

| Issue | Critério de aceite / entrega | Implementação e arquivos | Testes | Evidência | Status real |
| --- | --- | --- | --- | --- | --- |
| [SCRUM-233](https://ceoscalculadora.atlassian.net/browse/SCRUM-233) — ST24.01 — Definir ambiente da mensageria | Ambiente existente documentado | docs/architecture.md | inspeção ARM | Azure Node 22/FC1 confirmado | Validado no Azure |
| [SCRUM-234](https://ceoscalculadora.atlassian.net/browse/SCRUM-234) — ST24.02 — Configurar serviço de mensageria | Configuração da fila e host | functions/host.json | azure-runtime.cjs | fila real existente; emulador completo | Validado local/Azure (configuração) |
| [SCRUM-235](https://ceoscalculadora.atlassian.net/browse/SCRUM-235) — ST24.03 — Configurar credenciais e permissões | Chave de função e serviço; segredos fora do Git | ServiceAuthMiddleware.js; .gitignore | IoTIngestion.test.js | serviço publicado autentica; auditoria atual limpa | Implementado; rotação histórica pendente |
| [SCRUM-236](https://ceoscalculadora.atlassian.net/browse/SCRUM-236) — ST24.04 — Criar filas necessárias | Reutilizar fila principal; poison criada pelo host | host.json; poison.cjs | azure-runtime.cjs | principal Azure existente; poison criada em Azurite | Poison Azure ainda não observada |
| [SCRUM-237](https://ceoscalculadora.atlassian.net/browse/SCRUM-237) — ST24.05 — Configurar roteamento quando aplicável | Bindings apontam à fila escolhida | registrarLeitura.js; processarMedicao.js | azure-runtime.cjs | entrega por runtime real local | Validado local |
| [SCRUM-238](https://ceoscalculadora.atlassian.net/browse/SCRUM-238) — ST24.06 — Configurar conexão com o Backend | HTTPS e autenticação com Backend | consumer.js; IoTRoutes.js | messaging.test.js; iot.integration.cjs | endpoint Render publicado; proprietário indisponível | Bloqueado para fluxo publicado |
| [SCRUM-239](https://ceoscalculadora.atlassian.net/browse/SCRUM-239) — ST24.07 — Validar infraestrutura e conexões da mensageria | Conexões existentes e teste integrado | queue-status.cjs; deployment.md | azure-runtime.cjs | ARM e peek Azure; fluxo local aprovado | Parcial; persistência Azure pendente |
| [SCRUM-275](https://ceoscalculadora.atlassian.net/browse/SCRUM-275) — ST29.01 — Identificar possíveis falhas no fluxo de mensagens | Mapear falhas permanentes e transitórias | docs/reliability.md | messaging.test.js | 400/401/403/409/422/429/500/503/rede/timeout | Validado local |
| [SCRUM-276](https://ceoscalculadora.atlassian.net/browse/SCRUM-276) — ST29.02 — Implementar validação de mensagens recebidas | Validação completa de mensagens | eventContract.js; IoTEventValidator.js | messaging.test.js; IoTIngestion.test.js | JSON, versão, chaves, valores e datas | Validado local |
| [SCRUM-277](https://ceoscalculadora.atlassian.net/browse/SCRUM-277) — ST29.03 — Implementar tratamento de mensagens inválidas | Falhar sem encerrar permanentemente o host | consumer.js | azure-runtime.cjs | mensagem inválida vai a poison; válidas seguem | Validado local |
| [SCRUM-278](https://ceoscalculadora.atlassian.net/browse/SCRUM-278) — ST29.04 — Configurar comportamento para falhas de processamento | Retry limitado e invisibilidade | host.json | azure-runtime.cjs | cinco tentativas e classificação de erros | Validado local |
| [SCRUM-279](https://ceoscalculadora.atlassian.net/browse/SCRUM-279) — ST29.05 — Definir estratégia de reprocessamento | Replay selecionado e revisado | docs/reliability.md; poison.cjs | poison.test.js | exige evento, hash e revisão | Validado local |
| [SCRUM-280](https://ceoscalculadora.atlassian.net/browse/SCRUM-280) — ST29.06 — Implementar reprocessamento de mensagens | Inspeção e replay seguros | scripts/poison.cjs | poison.test.js; azure-runtime.cjs | envio antes da exclusão e eventId preservado | Validado local |
| [SCRUM-281](https://ceoscalculadora.atlassian.net/browse/SCRUM-281) — ST29.07 — Validar comportamento do Consumer após falhas | Consumer recupera após falha | consumer.js | azure-runtime.cjs | 503 seguido de persistência confirmada | Validado local |
| [SCRUM-282](https://ceoscalculadora.atlassian.net/browse/SCRUM-282) — ST29.08 — Testar mensagens inválidas | Mensagens inválidas e versão desconhecida | eventContract.js | messaging.test.js; azure-runtime.cjs | JSON inválido esgota tentativas | Validado local |
| [SCRUM-283](https://ceoscalculadora.atlassian.net/browse/SCRUM-283) — ST29.09 — Documentar tratamento de falhas e reprocessamento | Documentar falhas e recuperação | docs/reliability.md; docs/troubleshooting.md | revisão técnica | operação por evento, sem replay automático | Implementado |
| [SCRUM-334](https://ceoscalculadora.atlassian.net/browse/SCRUM-334) — ST36.01 — Definir fluxo ponta a ponta da integração | Fluxo ponta a ponta documentado | docs/architecture.md | azure-runtime.cjs | diagrama e componentes existentes | Implementado/validado local |
| [SCRUM-335](https://ceoscalculadora.atlassian.net/browse/SCRUM-335) — ST36.02 — Conectar fonte IoT ao fluxo de transmissão | Manter fonte Wokwi e contrato | normalizeWeatherReading.js; event-contract.md | normalizeWeatherReading.test.js | Wokwi validado anteriormente pelo usuário; não repetido | Evidência do usuário + teste HTTP local |
| [SCRUM-336](https://ceoscalculadora.atlassian.net/browse/SCRUM-336) — ST36.03 — Integrar Publisher e Consumer ao fluxo IoT | Incorporar Publisher e Consumer | src/functions/*.js | azure-runtime.cjs | pipeline local real | Validado local |
| [SCRUM-337](https://ceoscalculadora.atlassian.net/browse/SCRUM-337) — ST36.04 — Validar publicação, consumo e entrega das medições | Validar entrega assíncrona | azure-runtime.cjs | npm run test:integration | quatro registros e fila esvaziada no emulador | Validado local; Azure pendente |
| [SCRUM-338](https://ceoscalculadora.atlassian.net/browse/SCRUM-338) — ST36.05 — Integrar medições ao Backend | Reutilizar camadas IoT existentes | IoTRoutes.js; IoTController.js; IoTUseCases.js | iot.integration.cjs | Backend publicado pela PR #9 | Código publicado; proprietário pendente |
| [SCRUM-339](https://ceoscalculadora.atlassian.net/browse/SCRUM-339) — ST36.06 — Validar contrato das medições | Contrato EP02 com fonte/tipo/valor/unidade/tempo | eventContract.js; fixture event-v1.json | contract.test.js; messaging.test.js | duas fontes físicas e quatro medições | Validado local |
| [SCRUM-340](https://ceoscalculadora.atlassian.net/browse/SCRUM-340) — ST36.07 — Testar persistência dos dados | Persistência real e idempotente | IoTMeasurementRepositoryImpl.js | iot.integration.cjs | MongoDB real isolado; Atlas ainda sem novo evento | Validado isolado; Atlas pendente |
| [SCRUM-341](https://ceoscalculadora.atlassian.net/browse/SCRUM-341) — ST36.08 — Validar consulta das medições | Consulta REST e isolamento | IoTUseCases.js; IoTController.js | iot.integration.cjs; azure-runtime.cjs | JWT do dono consulta; outro usuário não acessa | Validado isolado; consulta publicada pendente |
| [SCRUM-342](https://ceoscalculadora.atlassian.net/browse/SCRUM-342) — ST36.09 — Testar fluxo IoT–mensageria–Backend e preservar APIs REST | IoT -> mensageria -> Backend e regressões REST | azure-runtime.cjs; CI Backend | Jest; Newman; integração | checks Backend aprovados; fluxo local completo | Validado local/CI; Azure pendente |
| [SCRUM-343](https://ceoscalculadora.atlassian.net/browse/SCRUM-343) — ST36.10 — Documentar integração e evidências do fluxo | Documentar evidências e limites | docs/delivery-report.md; local-e2e-evidence.json | revisão técnica | separação local/CI/publicado e bloqueios | Implementado |
| [SCRUM-673](https://ceoscalculadora.atlassian.net/browse/SCRUM-673) — ST24.08 — Documentar configuração, Publisher e Consumer | Documentação de Publisher e Consumer | README.md; docs/* | revisão técnica | documentação em português | Implementado |
| [SCRUM-674](https://ceoscalculadora.atlassian.net/browse/SCRUM-674) — ST29.10 — Validar comportamento com mensagens duplicadas | Índice único e upsert idempotente | IoTMeasurementRepositoryImpl.js | iot.integration.cjs | cinco requisições concorrentes mantêm quatro registros | Validado em MongoDB isolado |
| [SCRUM-675](https://ceoscalculadora.atlassian.net/browse/SCRUM-675) — ST29.11 — Testar falhas temporárias e recuperação | Falha parcial e recuperação | IoTUseCases.js; consumer.js | iot.integration.cjs; azure-runtime.cjs | duas gravações -> 503 -> quatro sem duplicatas | Validado local |
| [SCRUM-721](https://ceoscalculadora.atlassian.net/browse/SCRUM-721) — ST24.09 — Implementar Publisher e conexão com a fila | Publisher preservado com binding | publisher.js; registrarLeitura.js | messaging.test.js | HTTP -> binding -> fila local | Validado local; Wokwi relatado pelo usuário |
| [SCRUM-722](https://ceoscalculadora.atlassian.net/browse/SCRUM-722) — ST24.10 — Publicar payload conforme contrato do CEOS | Envelope v1 com quatro medições | eventContract.js; normalizeWeatherReading.js | contract.test.js; messaging.test.js | contratos iguais entre repositórios | Validado local |
| [SCRUM-723](https://ceoscalculadora.atlassian.net/browse/SCRUM-723) — ST24.11 — Testar publicação e tratar falhas de envio | 400/202 e falha local de binding | publisher.js | messaging.test.js | output binding real validado; falha remota é do host | Validado local |
| [SCRUM-724](https://ceoscalculadora.atlassian.net/browse/SCRUM-724) — ST24.12 — Implementar Consumer e recebimento de mensagens | Queue Trigger real | processarMedicao.js | azure-runtime.cjs | consumo real pelo Functions host local | Validado local; Azure desabilitado |
| [SCRUM-725](https://ceoscalculadora.atlassian.net/browse/SCRUM-725) — ST24.13 — Validar payload e processar mensagens recebidas | Validar evento e confirmar persistência | consumer.js; IoTUseCases.js | messaging.test.js; iot.integration.cjs | MongoDB isolado com quatro registros | Validado local |
| [SCRUM-726](https://ceoscalculadora.atlassian.net/browse/SCRUM-726) — ST24.14 — Confirmar processamento e tratar erros básicos do Consumer | Relançar falhas; excluir somente após sucesso | consumer.js; host.json | azure-runtime.cjs | retry/poison pelo host real local | Validado local |
| [SCRUM-727](https://ceoscalculadora.atlassian.net/browse/SCRUM-727) — ST24.15 — Testar fluxo Publisher → mensageria → Consumer | Publisher -> Queue -> Consumer | azure-runtime.cjs | npm run test:integration | local-e2e-evidence.json | Validado local; Azure pendente |

## Todos os critérios das histórias

### SCRUM-63 — US24 — Configurar e implementar mensageria do CEOS

| Critério literal do Jira | Implementação / evidência | Status |
| --- | --- | --- |
| 1. Tecnologia de mensageria escolhida e justificada na US23 (RabbitMQ ou alternativa selecionada, como Azure Queue Storage); | arquitetura, bindings, contrato e testes em messaging.test.js/azure-runtime.cjs | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |
| 2. Ambiente de mensageria configurado com filas, destinos, permissões e roteamento conforme a tecnologia escolhida; | arquitetura, bindings, contrato e testes em messaging.test.js/azure-runtime.cjs | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |
| 3. Credenciais, configurações de conexão e segredos protegidos fora do código-fonte; | arquitetura, bindings, contrato e testes em messaging.test.js/azure-runtime.cjs | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |
| 4. Conexão entre a mensageria e os componentes do Backend validada; | arquitetura, bindings, contrato e testes em messaging.test.js/azure-runtime.cjs | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |
| 5. Publisher implementado e conectado ao destino correto; | arquitetura, bindings, contrato e testes em messaging.test.js/azure-runtime.cjs | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |
| 6. Payload publicado conforme o contrato de dados do CEOS/EP02, com todos os campos necessários; | arquitetura, bindings, contrato e testes em messaging.test.js/azure-runtime.cjs | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |
| 7. Publicação testada com mensagens válidas e falhas de envio identificadas e tratadas; | arquitetura, bindings, contrato e testes em messaging.test.js/azure-runtime.cjs | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |
| 8. Consumer implementado, conectado ao destino correto e capaz de receber mensagens; | arquitetura, bindings, contrato e testes em messaging.test.js/azure-runtime.cjs | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |
| 9. Payload recebido interpretado, validado e disponibilizado para processamento; | arquitetura, bindings, contrato e testes em messaging.test.js/azure-runtime.cjs | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |
| 10. Confirmação/remoção da mensagem realizada após processamento bem-sucedido, de acordo com o mecanismo da tecnologia escolhida, evitando exclusão prematura; | arquitetura, bindings, contrato e testes em messaging.test.js/azure-runtime.cjs | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |
| 11. Mensagens inválidas e erros básicos de consumo tratados sem interromper permanentemente o Consumer; | arquitetura, bindings, contrato e testes em messaging.test.js/azure-runtime.cjs | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |
| 12. Publicação, recepção e processamento demonstrados em teste ponta a ponta Publisher → mensageria → Consumer, com evidências; | arquitetura, bindings, contrato e testes em messaging.test.js/azure-runtime.cjs | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |
| 13. Configuração, contratos e operação dos componentes documentados. | arquitetura, bindings, contrato e testes em messaging.test.js/azure-runtime.cjs | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |

### SCRUM-68 — US29 — Tratar falhas e reprocessamento de mensagens

| Critério literal do Jira | Implementação / evidência | Status |
| --- | --- | --- |
| 1. Mensagens inválidas identificadas e tratadas; | reliability.md, poison.test.js, messaging.test.js e integração MongoDB/host | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |
| 2. Falhas temporárias de processamento detectadas; | reliability.md, poison.test.js, messaging.test.js e integração MongoDB/host | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |
| 3. Estratégia de novas tentativas definida; | reliability.md, poison.test.js, messaging.test.js e integração MongoDB/host | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |
| 4. Limite de tentativas ou mecanismo equivalente implementado quando aplicável; | reliability.md, poison.test.js, messaging.test.js e integração MongoDB/host | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |
| 5. Mensagens que esgotarem as tentativas encaminhadas para tratamento apropriado; | reliability.md, poison.test.js, messaging.test.js e integração MongoDB/host | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |
| 6. Processamento duplicado tratado quando necessário; | reliability.md, poison.test.js, messaging.test.js e integração MongoDB/host | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |
| 7. Falhas registradas para diagnóstico; | reliability.md, poison.test.js, messaging.test.js e integração MongoDB/host | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |
| 8. Consumidor continua funcional após mensagens inválidas; | reliability.md, poison.test.js, messaging.test.js e integração MongoDB/host | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |
| 9. Cenários de falha e recuperação testados; | reliability.md, poison.test.js, messaging.test.js e integração MongoDB/host | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |
| 10. Estratégia documentada conforme a tecnologia selecionada. | reliability.md, poison.test.js, messaging.test.js e integração MongoDB/host | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |

### SCRUM-75 — US36 — Integrar IoT à mensageria e ao Backend

| Critério literal do Jira | Implementação / evidência | Status |
| --- | --- | --- |
| 1. Fluxo ponta a ponta da coleta até o Backend definido e documentado; | arquitetura, contrato, iot.integration.cjs, Newman e local-e2e-evidence.json | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |
| 2. Fonte IoT física ou simulada conectada ao mecanismo de transmissão selecionado; | arquitetura, contrato, iot.integration.cjs, Newman e local-e2e-evidence.json | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |
| 3. Publisher e Consumer implementados na US24 incorporados ao fluxo de medições, quando a arquitetura adotar mensageria; | arquitetura, contrato, iot.integration.cjs, Newman e local-e2e-evidence.json | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |
| 4. Dados publicados, entregues e consumidos corretamente no fluxo assíncrono selecionado; | arquitetura, contrato, iot.integration.cjs, Newman e local-e2e-evidence.json | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |
| 5. Mensagens compatíveis com o contrato definido no EP02 (identificação da fonte, tipo, valor, unidade e timestamp); | arquitetura, contrato, iot.integration.cjs, Newman e local-e2e-evidence.json | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |
| 6. Dados recebidos pelo Backend interpretados, validados e disponibilizados para processamento; | arquitetura, contrato, iot.integration.cjs, Newman e local-e2e-evidence.json | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |
| 7. Temperatura e umidade persistidas e recuperáveis quando a arquitetura exigir armazenamento; | arquitetura, contrato, iot.integration.cjs, Newman e local-e2e-evidence.json | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |
| 8. Integração com medições reais ou simuladas testada, incluindo identificação de erros; | arquitetura, contrato, iot.integration.cjs, Newman e local-e2e-evidence.json | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |
| 9. Comunicação REST existente preservada e funcionamento conjunto com o fluxo assíncrono validado; | arquitetura, contrato, iot.integration.cjs, Newman e local-e2e-evidence.json | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |
| 10. Teste ponta a ponta IoT → mensageria → Backend executado, incluindo consulta dos dados; | arquitetura, contrato, iot.integration.cjs, Newman e local-e2e-evidence.json | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |
| 11. Resultados, limitações e evidências técnicas documentados. | arquitetura, contrato, iot.integration.cjs, Newman e local-e2e-evidence.json | Implementado e demonstrado localmente; conclusão em ambiente publicado pendente |

## Bloqueios e conclusão

Backend PR #9 integrado, deploy Render live no commit c4642fa. Chave de serviço e
HTTPS validados. Health interno retorna 503 IOT_OWNER_UNAVAILABLE para a conta
informada, sem expor identidades. Até resolver isso e validar um evento Azure → Atlas
→ consulta JWT, nenhuma das três histórias deve ser marcada concluída. A poison
queue Azure não existia na inspeção; sua criação foi comprovada apenas no emulador
com o host real. Rotacionar credenciais MongoDB expostas no histórico antigo.
