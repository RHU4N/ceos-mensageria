# US42 / SCRUM-81 — plataforma IoT por conta

Esta entrega implementa a visualização original da US42 e as extensões solicitadas: cadastro, pareamento, credenciais próprias, comandos READ_ONCE, correlação e notificações persistentes. Protocolos implementados: JSON sobre HTTPS para ingresso e consulta HTTP de comandos. MQTT, Web Push e push com aplicativo fechado não estão implementados.

## Arquitetura

```mermaid
sequenceDiagram
  participant U as Web / Mobile autenticado
  participant B as LoginAPICeos
  participant M as MongoDB
  participant T as Azure Timer (15 s)
  participant D as Dispositivo
  participant H as Azure HTTP v2
  participant Q as ceos-iot-medicoes
  participant C as Queue Consumer
  U->>B: POST dispositivo / token de provisionamento
  B->>M: cadastro + hash + prazo de 15 min
  D->>B: pareamento com token de uso único
  B-->>D: credencial exclusiva do dispositivo
  U->>B: POST solicitação + Idempotency-Key
  B->>M: request e comando durável QUEUED
  B-->>U: HTTP 202 + requestId
  Note over U: Pode navegar para outras páginas
  T->>B: POST interno /dispatch
  B->>M: WAITING_FOR_DEVICE (caixa de comandos)
  D->>B: GET commands com credencial própria
  B->>M: claim atômico / lease / MEASURING
  B-->>D: READ_ONCE + requestId + leaseToken
  D->>B: ACK do comando
  D->>H: evento v2 e credencial própria
  H->>B: /internal/prepare
  B->>M: validar vínculo / lease / PROCESSING / recibo canônico
  H->>Q: evento autenticado, sem credenciais
  H-->>D: HTTP 202
  Q->>C: entrega com retry
  C->>B: /internal/measurements + chave interna
  B->>M: upsert de todas as medições
  B->>M: COMPLETED + notificação única
  U->>B: polling global (15 s)
  B-->>U: notificação / link para resultado persistido
```

O comando é o próprio registro `iot-read-requests`: uma caixa durável e outbox na mesma gravação MongoDB. Não existe escrita dupla request/fila que possa perder o comando entre operações. O Timer apenas publica o estado WAITING_FOR_DEVICE; termina sem aguardar hardware. GET commands faz claim atômico. A escolha dispensa a fila `ceos-iot-comandos`, novos recursos ou Terraform apply. A fila existente recebe exclusivamente eventos de medição. O Timer usa a Storage Account existente para seu monitoramento e lease do host.

## Persistência e limites

Coleções adicionais: `iot-devices`, `iot-read-requests`, `iot-ingress`, `user-notifications`, `iot-rate-limits`. Os índices são aditivos; não há `syncIndexes`, remoção de coleção, transferência ou regravação de histórico. A inicialização do Backend verifica/cria os índices de unicidade antes de abrir a porta.

* DeviceId aleatório gerado pelo servidor, proprietário imutável. Desvincular conserva um registro revogado e o histórico.
* Token de pareamento: 256 bits aleatórios, hash SHA-256, uso único, prazo 15 min. A credencial permanente é outro token de 256 bits, entregue ao dispositivo durante o pareamento e armazenada somente como hash no servidor.
* Rotacionar invalida a credencial anterior e exige novo pareamento. Revogar/desvincular invalida credenciais e finaliza pedidos pendentes com falha.
* Até 32 sensores, IDs únicos, tipo extensível e unidade canônica no cadastro. O firmware não pode substituir tipo/unidade/proprietário.
* Até 30 dispositivos ativos por conta; 10 cadastros/min. Até cinco solicitações simultâneas por usuário e uma por dispositivo, garantidas por índices únicos parciais. Dez tentativas de solicitação/min.
* Pareamento: 20 tentativas/min/IP. Credenciais: 120 autenticações/min/deviceId, inclusive erros de token com formato válido. Poll público: 300/min/IP. Os contadores persistem no MongoDB e têm TTL.
* Lease: 30 s, até cinco claims; polling recomendado a cada 10 s. Prazo total padrão 180 s, configurável entre 30 e 600 s. Comando não entregue/sem resultado expira; o Timer cria diagnóstico e notificação.
* Payload v2: até 32 KiB no HTTP Azure; 1–32 leituras finitas. Coleta opcional entre 24 h atrás e 2 min à frente; ausência significa recebimento, explicitamente indicado na interface.
* Recibos de ingresso: sete dias por TTL; medições mantêm TTL existente de 90 dias. Pedidos e notificações permanecem persistidos para consulta e auditoria; uma política de retenção dessas coleções deve ser definida conforme o uso.

## Estados e falhas

Fluxo normal: `QUEUED → WAITING_FOR_DEVICE → MEASURING → PROCESSING → COMPLETED`.
Lease vencido em MEASURING permite novo claim do mesmo requestId. O firmware deve guardar os valores e reutilizá-los na reentrega. PROCESSING sem recibo após expirar o lease retorna a WAITING_FOR_DEVICE: recupera a interrupção entre transição e criação do recibo. Com recibo existente, o dispositivo reenvia o mesmo evento se não recebeu HTTP 202.

Qualquer estado pendente pode chegar a CANCELLED (usuário), FAILED (erro explícito/revogação) ou EXPIRED (prazo). Estados terminais não retornam a pendentes: nova tentativa cria outra solicitação. Cancelamento/revogação concorrente ao Consumer pode deixar gravações parciais ou um resultado já recebido, mas não confirma sucesso de um pedido cancelado. COMPLETED exige todos os upserts; uma falha parcial causa retry, nunca recibo de sucesso antecipado.

Unicidade por evento/sensor impede duplicação de medições. Unicidade por relatedRequestId impede notificações repetidas. A escrita da notificação pode ser recuperada pelo retry ou Timer após uma interrupção entre estado terminal e notificação. Prazo e vínculo são verificados novamente pelo Consumer; ack/claim do comando não representa conclusão.

O ingresso armazena o evento canônico autenticado. O Consumer só aceita o mesmo conteúdo desse recibo e a mesma versão de credencial ativa. A comparação normaliza a representação das datas, pois o binding Azure pode reduzir frações ISO. EventId reutilizado com outro conteúdo é conflito. Recibo expirado de evento já persistido não cria outra leitura. Nunca há userId vindo do cliente na decisão de ownership.

## Contrato HTTP

Respostas seguem `{success:true,data:...}`. Listas de pedidos/notificações têm `data.items` e `data.pagination`. Medições preservam a API existente: `data` é array e `pagination` fica na raiz. Erros usam `success:false,error` e status HTTP. Endpoints de usuário usam a sessão Web HttpOnly existente ou Bearer JWT Mobile; CSRF permanece ativo para cookies.

| Método / caminho | Entrada / saída principal |
|---|---|
| GET /iot/devices | Dispositivos próprios, mais inventário legado somente leitura obtido do histórico próprio |
| POST /iot/devices | nome, descricao, tipoDispositivo, fabricante, modelo, sensores, capacidades → 201 `{device,provisioningToken}` |
| GET /iot/devices/:deviceId | Detalhe próprio, sem hashes ou segredos |
| PATCH /iot/devices/:deviceId | nome e descricao; ownership, sensores e unidades não são alteráveis por esta rota |
| POST /iot/devices/:deviceId/rotate | Invalida credencial; retorna novo token de pareamento, uma vez |
| POST /iot/devices/:deviceId/revoke ou /unlink | Revoga acesso; preserva histórico |
| POST /iot/device/pair | deviceId e provisioningToken → deviceToken, sensores e capacidades; sem JWT de usuário |
| GET /iot/device/commands | Bearer deviceToken + x-ceos-device-id → zero ou um READ_ONCE com leaseToken |
| POST /iot/device/commands/:requestId/ack | leaseToken, opcional errorCode; exige credencial própria |
| POST /iot/devices/:deviceId/requests | UUID no header Idempotency-Key → 202, request persistido |
| GET /iot/requests | page, limit, deviceId opcional; isolado pelo JWT |
| GET /iot/devices/:deviceId/requests | Lista paginada por dispositivo próprio |
| GET /iot/requests/:requestId | Estado durável e resultEventId quando concluído |
| POST /iot/requests/:requestId/cancel | Cancela pedido próprio pendente |
| GET /iot/devices/:deviceId/dashboard | Última medição real por sensor; não depende da frequência relativa dos sensores |
| GET /iot/measurements | deviceId, sensorId, sensorTipo, startDate, endDate, order=asc/desc, eventId, page, limit (até 1000; interfaces usam 25/100) |
| GET /iot/events/:eventId | Até 32 medições relacionadas, filtradas pelo proprietário |
| GET /notifications | page, limit (até 100) |
| GET /notifications/unread-count | Contagem própria no servidor |
| PATCH /notifications/:notificationId/read | Marca própria como lida |
| POST /iot/legacy/:deviceId/migrate | Migração explícita com flag e proprietário do mapeamento servidor |
| POST /iot/internal/prepare | Somente Azure com x-ceos-service-key; valida credencial e cria recibo canônico |
| POST /iot/internal/dispatch | Somente Timer com chave interna; despacho, expiração e reparação |
| POST /iot/internal/measurements | Consumer autenticado; contratos v1/v2 |

IDOR retorna recurso inexistente ou operação indisponível; não revela proprietário. IDs e filtros inválidos são rejeitados. Só URLs fixas configuradas pelo operador são usadas para HTTP; o usuário não configura destinos de rede.

### Cadastro de exemplo (dados de configuração, sem medição fictícia)

```json
{
  "nome": "Sensor da sala",
  "sensores": [{"sensorId":"sala-temperatura","nome":"Temperatura","tipo":"temperatura","unidade":"C"}],
  "capacidades": {"supportsPush":true,"supportsOnDemand":true,"supportsCommandPolling":true,"supportsMultipleSensors":false}
}
```

Para um emissor periódico sem comandos, supportsOnDemand e supportsCommandPolling devem ser false. As interfaces desabilitam a solicitação e explicam o motivo. supportsPush é obrigatório para este adaptador HTTP.

### Envio do dispositivo para Azure (v2)

POST `https://func-ceos-iot-v0kc1f.azurewebsites.net/api/iot/measurements`, Bearer deviceToken:

```json
{
  "eventId": "<UUID estável para todos os retries deste evento>",
  "deviceId": "<ID gerado no cadastro>",
  "requestId": "<somente para READ_ONCE>",
  "leaseToken": "<somente para READ_ONCE>",
  "measurements": [{"sensorId":"sala-temperatura","valor":23.7,"collectedAt":"2026-11-14T10:00:00.000Z"}]
}
```

Valores acima são exemplos de contrato. collectedAt, requestId e leaseToken são omitidos no envio espontâneo sem relógio confiável. Um resultado de READ_ONCE inclui todos os sensores cadastrados. O servidor acrescenta schemaVersion=2, receivedAt, credentialVersion, tipos/unidades e chaves; não publica o deviceToken nem leaseToken na fila. HTTP 202 confirma ingresso na fila, não persistência final. Reenvie o mesmo corpo/eventId após timeout/503/429, com backoff; não refaça a coleta por entrega duplicada de comando.

v1 mantém quatro medições DHT22/BMP180 e a Function Key existente em `/api/registrar-leitura`. Eventos antigos JSON/Base64 continuam aceitos. Chaves internas e administrativas jamais são usadas por Web/Mobile ou firmware v2.

## Firmware e provisionamento

Exemplo em [firmware/esp32-ceos](../firmware/esp32-ceos). Copie config.h.example para config.h local ignorado. Preencha URLs e trust anchors PEM válidos dos dois hosts; HTTPS não usa setInsecure. Instale ArduinoJson 7, DHT sensor library e Adafruit BMP085 library no ambiente Arduino ESP32. O sketch mantém DHT22 GPIO15, BMP180 I2C21/22, botão5, Wokwi-GUEST e envio legado opcional. Inclui reconexão, timeouts, polling e buffer persistente NVS para retries e cache da última solicitação.

Cadastre os quatro sensores com os IDs do modelo meteorológico da interface. Copie o token exibido uma vez e execute o pareamento no dispositivo. Remova o token de provisionamento do código depois de consumido; a credencial retornada fica em NVS. Para rotação, gere outro token e apague apenas a credencial CEOS antiga do NVS antes de parear novamente. Projetos Wokwi públicos não devem conter nenhuma credencial ativa; provisionamento em ambiente privado é obrigatório.

O exemplo foi compilado para esp32:esp32:esp32 com Arduino CLI1.6.0, core ESP32 3.3.12 e ArduinoJson7.4.3. [Evidência de compilação](us42-firmware-compile.json). Usou apenas placeholders do config.h.example, 1.069.600 bytes de programa e 50.464 bytes de RAM. O exemplo demonstra o adaptador ESP32; compilação não comprova execução física, certificados configurados ou compatibilidade de todo hardware.

## Web e Mobile

Web: rota `/iot`, acessível na navegação autenticada pelo sino Meu IoT. Componentes separados de cadastro, gráficos, histórico e notificações. Gráficos por sensor/unidade com eixos, datas e tooltips acessíveis; até 100 amostras recentes do filtro, sem interpolar ausentes. Histórico paginado (25), filtros e leitura completa. Uma notificação abre o request persistido e seu evento.

Mobile: aba IoT do Expo Router, protegida pelo gate existente. Cards nativos, indicadores temporais com valores/datas sempre legíveis, histórico/filtros/paginação, gestão, pedido assíncrono, notificações e pull to refresh. Mesma autenticação pelo apiClient/Secure Store existente. Nenhuma credencial de infraestrutura em EXPO_PUBLIC. Documentação consultada: [SDK57](https://docs.expo.dev/versions/v57.0.0/), [Expo Router](https://docs.expo.dev/router/introduction.md).

Provider global por sessão consulta notificações a cada 15 s, suspende em segundo plano/aba oculta e atualiza ao retornar. Há um único monitor por sessão, independente da página IoT. Notificações persistem após reload/login; toast cobre novas chegadas durante uso. O sino e a lista cobrem notificações anteriores. Não há solicitação de permissão do navegador nem dependência da Notifications API. Nada promete avisos com navegador/aplicativo fechado.

## Migração legada

1. Manter CEOS_DEVICE_OWNERS e o fluxo v1 durante a implantação. Nenhum cadastro ocorre automaticamente e histórico nunca troca de usuário.
2. Identificar o dono correto do dispositivo no mapeamento operado no servidor. A conta técnica atual continua dona de suas medições: não transferir esses dados para outra conta.
3. Habilitar CEOS_IOT_LEGACY_MIGRATION_ENABLED somente durante a migração autorizada.
4. O próprio dono configurado chama POST /iot/legacy/:deviceId/migrate. Outro usuário recebe 404. O ID permanece igual e é reservado permanentemente ao vínculo original.
5. Parear firmware v2 com a credencial gerada. A partir da migração, v1 para aquele ID retorna DEVICE_MIGRATED; isso impede que a chave global contorne revogação. Drenar/revisar eventos antigos desse ID antes da migração.
6. Desabilitar a flag. Outros IDs do mapa continuam no fluxo v1. Para trocar de proprietário, revogar o vínculo antigo e criar outro deviceId; qualquer migração de dados exige procedimento separado e autorização explícita.

## Implantação e rollback

**Contexto histórico:** os passos de habilitação inicial a seguir são da entrega
original. O Backend foi migrado posteriormente para
`https://loginapi-ceos.azurewebsites.net`, App Service Node 24, branch master.
O destino Render não deve ser restaurado. A revisão Wokwi/pt-BR reutiliza o
runtime existente e não executa esses passos, não muda flags e não publica a
Function. O procedimento atual e os limites estão em [deployment.md](deployment.md)
e no [guia Wokwi](wokwi-477515597045938177.md).

Não executar Terraform apply/destroy. Recursos existentes: `func-ceos-iot-v0kc1f`, `stceosiotv0kc1f`, RG `rg-ceos-iot-v0kc1f`, fila `ceos-iot-medicoes`, Render LoginAPICeos e projeto Web Vercel. Não criar filas, contas ou serviços duplicados.

1. Executar testes Backend (unidade e Mongo isolado), mensageria (unidade e runtime real isolado), Web (testes/build CI), Mobile (lint, verificação JS/TS, testes/export e QA nativo disponível). Revisar scanner de segredos.
2. Guardar os SHAs/deploy IDs atuais e o pacote Azure anterior. Compatibilidade é aditiva; nenhuma migração destrutiva.
3. Publicar Backend com CEOS_IOT_COMMANDS_ENABLED=false, CEOS_IOT_LEGACY_MIGRATION_ENABLED=false e TRUST_PROXY_HOPS=1 no Render. Preservar todas as variáveis/segredos existentes. Confirmar inicialização dos índices e endpoints autenticados.
4. Publicar Azure usando `scripts/package-functions.ps1` e `scripts/deploy-code.ps1 -EnableConsumer`. Pacote Linux com dependências somente de produção; `--build-remote false`. Não usar ZIP com separadores Windows nem instalar dev tooling no runtime de 512 MB.
5. Manter Timer com CEOS_IOT_COMMANDS_ENABLED=false inicialmente. Publicar Web com a base API existente; exportar/buildar Mobile pelo fluxo Expo existente, sem gerar android/ios manualmente.
6. Validar em dispositivo de teste cadastrado/pareado e contrato v2. Ativar a flag em Backend e Azure somente após os três caminhos (comando, HTTP e Consumer) estarem prontos. Depois testar ponta a ponta e offline com a conta autorizada. Medições de dispositivo simulado devem ser identificadas como teste; nunca são prova de hardware real.
7. Observar pedidos pendentes, erros do Timer, fila/poison e notificações. Status de deploy aceito não significa aplicação saudável: aguardar estado live e verificar comportamento.

Rollback: primeiro desabilitar novos comandos e Timer nos dois ambientes. Preservar documentos e filas; pedidos pendentes devem ser expirados/cancelados por procedimento controlado. Se houver eventos v2 na fila, manter um Consumer compatível até drenar; o Consumer v1 anterior não entende v2. Depois reverter Web e Backend para versões compatíveis ou manter Backend v2 com comandos desabilitados. Reverter pacote Azure pelo script existente apenas após revisar o conteúdo da fila. Rollback de código não desfaz medições, cadastros, notificações ou índices. Não apagar coleções/filas nem redefinir proprietário.

## Verificação e critérios do Jira

Evidência do runtime: [us42-runtime-evidence.json](../functions/test/integration/us42-runtime-evidence.json). Dez cenários locais com Functions Host, Azurite, Express e MongoDB: sete regressões v1 e três cenários v2/isolamento/offline. Não é evidência de produção. Backend testa também falha parcial, leases, expiração de pareamento, revogação, cinco slots simultâneos, migração e notificação idempotente. Web testa navegação para calculadora durante polling e abertura do resultado. Mobile testa renderização nativa de cards/indicadores e contrato HTTP com sessão/paginação.

| Subtarefa | Entrega / verificação |
|---|---|
| SCRUM-394 ST42.01 dados/indicadores | Sensores cadastrados, unidades C→°C, timestamps de coleta/recebimento, último contato sem inferir online |
| SCRUM-395 ST42.02 Dashboard Web | Rota integrada /iot, gestão de dispositivos e cards responsivos; build CI |
| SCRUM-396 ST42.03 integração Backend | apiClient existente; JWT/ownership server-side; Mongo e runtime isolados |
| SCRUM-397 ST42.04 temperatura/umidade | Modelo meteorológico inclui DHT22 e BMP180; renderização dinâmica sem fabricar ausentes |
| SCRUM-398 ST42.05 histórico | Filtros, paginação, ordenação, origem, requestId e evento completo por conta |
| SCRUM-399 ST42.06 gráficos/indicadores Web | SVG por sensor/unidade, eixo/tooltip/datas/estado vazio; teste de isolamento de unidade |
| SCRUM-400 ST42.07 Mobile | Expo Router, cards/indicadores, histórico, gestão, pedidos e notificações; testes/export |
| SCRUM-401 ST42.08 ausência/erros | Estados vazios, erros de consulta, falta de capacidade, cancelamento/expiração/revogação |
| SCRUM-402 ST42.09 validar duas plataformas | Testes automatizados e builds; revisão visual Web/nativa e hardware devem ser registrados separadamente quando executados |
| SCRUM-403 ST42.10 documentação | Este guia, contratos no código, firmware parametrizado e evidências locais |

Extensões além da US42 original: IoTDevice, provisionamento/rotação, v2 variável, outbox/claims, IoTReadRequest, correlação, limites/rate limiting, notificações persistentes globais e migração explícita. Dispositivos desvinculados com medições próprias aparecem como ARCHIVED/historyOnly: o histórico continua acessível e não reativa a credencial nem comandos. Não fechar outras histórias. A ausência de uma validação visual/hardware/produção não deve ser convertida em conclusão integral do Jira. [Relatório da entrega e pendências](us42-delivery-report.md).
