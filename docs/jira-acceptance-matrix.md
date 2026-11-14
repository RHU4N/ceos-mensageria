# Matriz de rastreabilidade Jira

Fonte: leitura direta do Jira em 14/11/2026: 3 histórias e 36 subtarefas.
O snapshot original, anterior às atualizações, está em jira-scope.json. As subtarefas
não têm descrição adicional; os critérios derivam dos títulos e das histórias.
Não foram alteradas US22, US23, US42 ou tarefas fora deste escopo.

O fluxo publicado foi validado no Azure, MongoDB Atlas e REST. A conta técnica foi
criada por autorização explícita do usuário; o Consumer está habilitado. As filas
principal e poison terminaram vazias. Falhas temporárias e parciais foram injetadas
somente em serviços isolados. O teste Wokwi físico anterior foi relatado pelo usuário.

## As 36 subtarefas

| Issue | Critério de aceite / entrega | Implementação e arquivos | Testes | Evidência | Status real |
| --- | --- | --- | --- | --- | --- |
| [SCRUM-233](https://ceoscalculadora.atlassian.net/browse/SCRUM-233) — ST24.01 — Definir ambiente da mensageria | Ambiente existente documentado | docs/architecture.md | inspeção ARM | Azure Node 22/FC1 confirmado | Concluído — código e evidências verificadas |
| [SCRUM-234](https://ceoscalculadora.atlassian.net/browse/SCRUM-234) — ST24.02 — Configurar serviço de mensageria | Configuração da fila e host | functions/host.json | azure-runtime.cjs | fila real existente; emulador completo | Concluído — código e evidências verificadas |
| [SCRUM-235](https://ceoscalculadora.atlassian.net/browse/SCRUM-235) — ST24.03 — Configurar credenciais e permissões | Chave de função e serviço; segredos fora do Git | ServiceAuthMiddleware.js; .gitignore | IoTIngestion.test.js | serviço publicado autentica; auditoria atual limpa | Concluído — segredos atuais protegidos; rotação histórica recomendada |
| [SCRUM-236](https://ceoscalculadora.atlassian.net/browse/SCRUM-236) — ST24.04 — Criar filas necessárias | Reutilizar fila principal; poison criada pelo host | host.json; poison.cjs | azure-runtime.cjs | poison criada automaticamente no Azure; filas principal/poison vazias | Concluído — validado no Azure |
| [SCRUM-237](https://ceoscalculadora.atlassian.net/browse/SCRUM-237) — ST24.05 — Configurar roteamento quando aplicável | Bindings apontam à fila escolhida | registrarLeitura.js; processarMedicao.js | azure-runtime.cjs | entrega por runtime real local | Concluído — código e evidências verificadas |
| [SCRUM-238](https://ceoscalculadora.atlassian.net/browse/SCRUM-238) — ST24.06 — Configurar conexão com o Backend | HTTPS e autenticação com Backend | consumer.js; IoTRoutes.js | messaging.test.js; iot.integration.cjs | readiness 200; chave e HTTPS; evento persistido no Atlas | Concluído — código e evidências verificadas |
| [SCRUM-239](https://ceoscalculadora.atlassian.net/browse/SCRUM-239) — ST24.07 — Validar infraestrutura e conexões da mensageria | Conexões existentes e teste integrado | queue-status.cjs; deployment.md | azure-runtime.cjs | ARM, Queue Trigger, Atlas e REST publicados verificados | Concluído — código e evidências verificadas |
| [SCRUM-275](https://ceoscalculadora.atlassian.net/browse/SCRUM-275) — ST29.01 — Identificar possíveis falhas no fluxo de mensagens | Mapear falhas permanentes e transitórias | docs/reliability.md | messaging.test.js | 400/401/403/409/422/429/500/503/rede/timeout | Concluído — código e evidências verificadas |
| [SCRUM-276](https://ceoscalculadora.atlassian.net/browse/SCRUM-276) — ST29.02 — Implementar validação de mensagens recebidas | Validação completa de mensagens | eventContract.js; IoTEventValidator.js | messaging.test.js; IoTIngestion.test.js | JSON, versão, chaves, valores e datas | Concluído — código e evidências verificadas |
| [SCRUM-277](https://ceoscalculadora.atlassian.net/browse/SCRUM-277) — ST29.03 — Implementar tratamento de mensagens inválidas | Falhar sem encerrar permanentemente o host | consumer.js | azure-runtime.cjs | mensagem inválida vai a poison; válidas seguem | Concluído — código e evidências verificadas |
| [SCRUM-278](https://ceoscalculadora.atlassian.net/browse/SCRUM-278) — ST29.04 — Configurar comportamento para falhas de processamento | Retry limitado e invisibilidade | host.json | azure-runtime.cjs | cinco tentativas e classificação de erros | Concluído — código e evidências verificadas |
| [SCRUM-279](https://ceoscalculadora.atlassian.net/browse/SCRUM-279) — ST29.05 — Definir estratégia de reprocessamento | Replay selecionado e revisado | docs/reliability.md; poison.cjs | poison.test.js | exige evento, hash e revisão | Concluído — código e evidências verificadas |
| [SCRUM-280](https://ceoscalculadora.atlassian.net/browse/SCRUM-280) — ST29.06 — Implementar reprocessamento de mensagens | Inspeção e replay seguros | scripts/poison.cjs | poison.test.js; azure-runtime.cjs | replay revisado em Azurite e Azure; ID preservado | Concluído — código e evidências verificadas |
| [SCRUM-281](https://ceoscalculadora.atlassian.net/browse/SCRUM-281) — ST29.07 — Validar comportamento do Consumer após falhas | Consumer recupera após falha | consumer.js | azure-runtime.cjs | recuperação após 503 isolado; Consumer segue após poison no Azure | Concluído — código e evidências verificadas |
| [SCRUM-282](https://ceoscalculadora.atlassian.net/browse/SCRUM-282) — ST29.08 — Testar mensagens inválidas | Mensagens inválidas e versão desconhecida | eventContract.js | messaging.test.js; azure-runtime.cjs | JSON inválido esgota tentativas | Concluído — código e evidências verificadas |
| [SCRUM-283](https://ceoscalculadora.atlassian.net/browse/SCRUM-283) — ST29.09 — Documentar tratamento de falhas e reprocessamento | Documentar falhas e recuperação | docs/reliability.md; docs/troubleshooting.md | revisão técnica | operação por evento, sem replay automático | Concluído — código e evidências verificadas |
| [SCRUM-334](https://ceoscalculadora.atlassian.net/browse/SCRUM-334) — ST36.01 — Definir fluxo ponta a ponta da integração | Fluxo ponta a ponta documentado | docs/architecture.md | azure-runtime.cjs | diagrama e componentes existentes | Concluído — código e evidências verificadas |
| [SCRUM-335](https://ceoscalculadora.atlassian.net/browse/SCRUM-335) — ST36.02 — Conectar fonte IoT ao fluxo de transmissão | Manter fonte Wokwi e contrato | normalizeWeatherReading.js; event-contract.md | normalizeWeatherReading.test.js | Wokwi validado anteriormente pelo usuário; não repetido | Concluído — teste anterior do usuário e novo teste HTTP publicado |
| [SCRUM-336](https://ceoscalculadora.atlassian.net/browse/SCRUM-336) — ST36.03 — Integrar Publisher e Consumer ao fluxo IoT | Incorporar Publisher e Consumer | src/functions/*.js | azure-runtime.cjs | pipeline local real | Concluído — código e evidências verificadas |
| [SCRUM-337](https://ceoscalculadora.atlassian.net/browse/SCRUM-337) — ST36.04 — Validar publicação, consumo e entrega das medições | Validar entrega assíncrona | azure-runtime.cjs | npm run test:integration | fila real esvaziada; quatro registros por evento no Atlas | Concluído — código e evidências verificadas |
| [SCRUM-338](https://ceoscalculadora.atlassian.net/browse/SCRUM-338) — ST36.05 — Integrar medições ao Backend | Reutilizar camadas IoT existentes | IoTRoutes.js; IoTController.js; IoTUseCases.js | iot.integration.cjs | Backend PR #9 integrado e publicado; conta técnica autorizada ativa | Concluído — código e evidências verificadas |
| [SCRUM-339](https://ceoscalculadora.atlassian.net/browse/SCRUM-339) — ST36.06 — Validar contrato das medições | Contrato EP02 com fonte/tipo/valor/unidade/tempo | eventContract.js; fixture event-v1.json | contract.test.js; messaging.test.js | duas fontes físicas e quatro medições | Concluído — código e evidências verificadas |
| [SCRUM-340](https://ceoscalculadora.atlassian.net/browse/SCRUM-340) — ST36.07 — Testar persistência dos dados | Persistência real e idempotente | IoTMeasurementRepositoryImpl.js | iot.integration.cjs | Atlas ceos_prod: quatro documentos/evento, índice único confirmado | Concluído — código e evidências verificadas |
| [SCRUM-341](https://ceoscalculadora.atlassian.net/browse/SCRUM-341) — ST36.08 — Validar consulta das medições | Consulta REST e isolamento | IoTUseCases.js; IoTController.js | iot.integration.cjs; azure-runtime.cjs | REST publicado HTTP 200; 16 medições da conta técnica | Concluído — código e evidências verificadas |
| [SCRUM-342](https://ceoscalculadora.atlassian.net/browse/SCRUM-342) — ST36.09 — Testar fluxo IoT–mensageria–Backend e preservar APIs REST | IoT -> mensageria -> Backend e regressões REST | azure-runtime.cjs; CI Backend | Jest; Newman; integração | pipeline Azure/Atlas/REST + CI e Newman aprovados | Concluído — código e evidências verificadas |
| [SCRUM-343](https://ceoscalculadora.atlassian.net/browse/SCRUM-343) — ST36.10 — Documentar integração e evidências do fluxo | Documentar evidências e limites | docs/delivery-report.md; local-e2e-evidence.json | revisão técnica | relatório final, quatro artefatos publicados e matriz completa | Concluído — código e evidências verificadas |
| [SCRUM-673](https://ceoscalculadora.atlassian.net/browse/SCRUM-673) — ST24.08 — Documentar configuração, Publisher e Consumer | Documentação de Publisher e Consumer | README.md; docs/* | revisão técnica | documentação em português | Concluído — código e evidências verificadas |
| [SCRUM-674](https://ceoscalculadora.atlassian.net/browse/SCRUM-674) — ST29.10 — Validar comportamento com mensagens duplicadas | Índice único e upsert idempotente | IoTMeasurementRepositoryImpl.js | iot.integration.cjs | cinco requisições concorrentes mantêm quatro registros | Concluído — código e evidências verificadas |
| [SCRUM-675](https://ceoscalculadora.atlassian.net/browse/SCRUM-675) — ST29.11 — Testar falhas temporárias e recuperação | Falha parcial e recuperação | IoTUseCases.js; consumer.js | iot.integration.cjs; azure-runtime.cjs | duas gravações -> 503 -> quatro sem duplicatas | Concluído — código e evidências verificadas |
| [SCRUM-721](https://ceoscalculadora.atlassian.net/browse/SCRUM-721) — ST24.09 — Implementar Publisher e conexão com a fila | Publisher preservado com binding | publisher.js; registrarLeitura.js | messaging.test.js | 401 sem chave; 400 inválido; 202 válido; evento inspecionado na fila | Concluído — código e evidências verificadas |
| [SCRUM-722](https://ceoscalculadora.atlassian.net/browse/SCRUM-722) — ST24.10 — Publicar payload conforme contrato do CEOS | Envelope v1 com quatro medições | eventContract.js; normalizeWeatherReading.js | contract.test.js; messaging.test.js | contratos iguais entre repositórios | Concluído — código e evidências verificadas |
| [SCRUM-723](https://ceoscalculadora.atlassian.net/browse/SCRUM-723) — ST24.11 — Testar publicação e tratar falhas de envio | 400/202 e falha local de binding | publisher.js | messaging.test.js | output binding real validado; falha remota é do host | Concluído — código e evidências verificadas |
| [SCRUM-724](https://ceoscalculadora.atlassian.net/browse/SCRUM-724) — ST24.12 — Implementar Consumer e recebimento de mensagens | Queue Trigger real | processarMedicao.js | azure-runtime.cjs | gatilho registrado e consumindo na Function App existente | Concluído — código e evidências verificadas |
| [SCRUM-725](https://ceoscalculadora.atlassian.net/browse/SCRUM-725) — ST24.13 — Validar payload e processar mensagens recebidas | Validar evento e confirmar persistência | consumer.js; IoTUseCases.js | messaging.test.js; iot.integration.cjs | MongoDB isolado com quatro registros | Concluído — código e evidências verificadas |
| [SCRUM-726](https://ceoscalculadora.atlassian.net/browse/SCRUM-726) — ST24.14 — Confirmar processamento e tratar erros básicos do Consumer | Relançar falhas; excluir somente após sucesso | consumer.js; host.json | azure-runtime.cjs | retry/poison pelo host real local | Concluído — código e evidências verificadas |
| [SCRUM-727](https://ceoscalculadora.atlassian.net/browse/SCRUM-727) — ST24.15 — Testar fluxo Publisher → mensageria → Consumer | Publisher -> Queue -> Consumer | azure-runtime.cjs | npm run test:integration | live-e2e-evidence.json e atlas-evidence.json | Concluído — código e evidências verificadas |

## Todos os critérios das histórias

### SCRUM-63 — US24 — Configurar e implementar mensageria do CEOS

| Critério literal do Jira | Implementação / arquivos | Testes e evidência | Status |
| --- | --- | --- | --- |
| Tecnologia de mensageria escolhida e justificada na US23 (RabbitMQ ou alternativa selecionada, como Azure Queue Storage); | Decisão Azure Queue Storage reutilizada e justificada pela infraestrutura existente | docs/architecture.md; sem estudo ou alteração da US23 | Concluído no escopo verificado |
| Ambiente de mensageria configurado com filas, destinos, permissões e roteamento conforme a tecnologia escolhida; | Fila, bindings, connection e host configurados | functions/host.json; processarMedicao.js; inspeção ARM/Azure | Concluído no escopo verificado |
| Credenciais, configurações de conexão e segredos protegidos fora do código-fonte; | Segredos somente em configurações protegidas | .gitignore; .env.example; secret-scan.cjs; auditoria atual sem achados | Concluído no escopo verificado |
| Conexão entre a mensageria e os componentes do Backend validada; | Consumer autenticado no Backend e Atlas | consumer.js; live-e2e-evidence.json; atlas-evidence.json | Concluído no escopo verificado |
| Publisher implementado e conectado ao destino correto; | Publisher conectado à fila correta | registrarLeitura.js; HTTP 202 e peek do evento controlado | Concluído no escopo verificado |
| Payload publicado conforme o contrato de dados do CEOS/EP02, com todos os campos necessários; | Quatro medições com origem, tipo, valor, unidade e timestamp | eventContract.js; normalizeWeatherReading.js; fixture v1 | Concluído no escopo verificado |
| Publicação testada com mensagens válidas e falhas de envio identificadas e tratadas; | Publicação válida, JSON inválido e falha de binding | messaging.test.js; HTTP publicado 400/202; erro remoto pertence ao host | Concluído no escopo verificado |
| Consumer implementado, conectado ao destino correto e capaz de receber mensagens; | Queue Trigger real registrado e consumindo | processarMedicao.js; Azure function list; live-e2e-evidence.json | Concluído no escopo verificado |
| Payload recebido interpretado, validado e disponibilizado para processamento; | Validação integral antes da persistência | eventContract.js; IoTEventValidator.js; 40 testes de mensageria | Concluído no escopo verificado |
| Confirmação/remoção da mensagem realizada após processamento bem-sucedido, de acordo com o mecanismo da tecnologia escolhida, evitando exclusão prematura; | Confirmação somente após quatro recibos e gravações | consumer.js; quatro IDs estáveis; fila real vazia | Concluído no escopo verificado |
| Mensagens inválidas e erros básicos de consumo tratados sem interromper permanentemente o Consumer; | Mensagens inválidas não interrompem definitivamente o Consumer | poison automática Azure seguida de replay bem-sucedido | Concluído no escopo verificado |
| Publicação, recepção e processamento demonstrados em teste ponta a ponta Publisher → mensageria → Consumer, com evidências; | Publisher → Queue → Consumer demonstrado | local-e2e-evidence.json e live-e2e-evidence.json | Concluído no escopo verificado |
| Configuração, contratos e operação dos componentes documentados. | Configuração, contratos e operação documentados | README.md; docs/architecture.md; event-contract.md; deployment.md | Concluído no escopo verificado |

### SCRUM-68 — US29 — Tratar falhas e reprocessamento de mensagens

| Critério literal do Jira | Implementação / arquivos | Testes e evidência | Status |
| --- | --- | --- | --- |
| Mensagens inválidas identificadas e tratadas; | JSON/versão/campos/valores inválidos detectados | eventContract.js; messaging.test.js; poison real schemaVersion=999 | Concluído no escopo verificado |
| Falhas temporárias de processamento detectadas; | Rede, timeout, HTTP 429/5xx e banco temporário | consumer.js; testes isolados de falha e persistência parcial | Concluído no escopo verificado |
| Estratégia de novas tentativas definida; | Retry aplicado pelo host, sem loop HTTP adicional | host.json; docs/reliability.md; Functions host local real | Concluído no escopo verificado |
| Limite de tentativas ou mecanismo equivalente implementado quando aplicável; | maxDequeueCount=5 e visibilityTimeout=30s | host.json; falha inválida encaminhada pelo host Azure | Concluído no escopo verificado |
| Mensagens que esgotarem as tentativas encaminhadas para tratamento apropriado; | Poison queue automática verificada no Azure | live-e2e-evidence.json; recuperação revisada; fila final vazia | Concluído no escopo verificado |
| Processamento duplicado tratado quando necessário; | Duplicatas concorrentes e reentregas seguras | Repository; índice único Atlas; reenvio mantém quatro IDs | Concluído no escopo verificado |
| Falhas registradas para diagnóstico; | Logs estruturados e sem segredos | consumer.js; IoTController.js; ErrorHandler.js; testes de logs | Concluído no escopo verificado |
| Consumidor continua funcional após mensagens inválidas; | Consumer continua após mensagem inválida | Azure: mensagem inválida → poison → evento válido persistido | Concluído no escopo verificado |
| Cenários de falha e recuperação testados; | Falha, recuperação e replay testados | integração isolada: 503/parcial/rede; Azure: poison e replay controlados | Concluído no escopo verificado |
| Estratégia documentada conforme a tecnologia selecionada. | Política, classificação e recuperação documentadas | docs/reliability.md; docs/troubleshooting.md | Concluído no escopo verificado |

### SCRUM-75 — US36 — Integrar IoT à mensageria e ao Backend

| Critério literal do Jira | Implementação / arquivos | Testes e evidência | Status |
| --- | --- | --- | --- |
| Fluxo ponta a ponta da coleta até o Backend definido e documentado; | Diagrama e responsabilidades definidos | docs/architecture.md; pipeline implementado | Concluído no escopo verificado |
| Fonte IoT física ou simulada conectada ao mecanismo de transmissão selecionado; | Contrato Wokwi preservado e conectado | teste Wokwi anterior relatado pelo usuário; novo POST HTTP com o mesmo payload | Concluído no escopo verificado |
| Publisher e Consumer implementados na US24 incorporados ao fluxo de medições, quando a arquitetura adotar mensageria; | Publisher e Consumer da US24 incorporados | src/functions/registrarLeitura.js e processarMedicao.js | Concluído no escopo verificado |
| Dados publicados, entregues e consumidos corretamente no fluxo assíncrono selecionado; | Eventos entregues/consumidos no ambiente publicado | live-e2e-evidence.json; fila principal final vazia | Concluído no escopo verificado |
| Mensagens compatíveis com o contrato definido no EP02 (identificação da fonte, tipo, valor, unidade e timestamp); | Contrato EP02 com quatro medições de dois sensores físicos | eventContract.js; fixture v1; contrato idêntico entre os repositórios | Concluído no escopo verificado |
| Dados recebidos pelo Backend interpretados, validados e disponibilizados para processamento; | Backend interpreta, autoriza e valida | IoTRoutes/Controller/UseCases; ServiceAuthMiddleware; testes Backend | Concluído no escopo verificado |
| Temperatura e umidade persistidas e recuperáveis quando a arquitetura exigir armazenamento; | Temperatura/umidade/pressão persistidas no Atlas | atlas-evidence.json: quatro registros por evento em ceos_prod | Concluído no escopo verificado |
| Integração com medições reais ou simuladas testada, incluindo identificação de erros; | Entrada simulada e identificação de erros testadas | payload Wokwi por HTTP real; inválidos, rede/503/parcial nos testes isolados | Concluído no escopo verificado |
| Comunicação REST existente preservada e funcionamento conjunto com o fluxo assíncrono validado; | REST existente preservado | 61 Jest + Newman/CI; consulta JWT publicada HTTP 200 | Concluído no escopo verificado |
| Teste ponta a ponta IoT → mensageria → Backend executado, incluindo consulta dos dados; | Fluxo Azure → Backend → Atlas → REST executado | live-e2e-evidence.json; atlas-evidence.json; rest-evidence.json | Concluído no escopo verificado |
| Resultados, limitações e evidências técnicas documentados. | Resultados, limitações e evidências documentados | docs/delivery-report.md; matriz e artefatos JSON | Concluído no escopo verificado |

## Limites da evidência

A recuperação publicada usa um evento válido semeado de forma controlada na poison
queue; não representa uma falha de Backend induzida em produção. O encaminhamento
automático para poison foi comprovado separadamente com uma mensagem sintética de
versão inválida, removida depois por ID/hash exatos. Falhas 503, rede, timeout e
gravação parcial foram exercitadas no ambiente isolado com runtime e banco reais.
O reenvio na fila Azure manteve os mesmos quatro IDs no Atlas. A idempotência segue
a retenção TTL existente de 90 dias. Credenciais MongoDB antigas no histórico Git
devem ser rotacionadas; nenhum segredo novo foi versionado.
