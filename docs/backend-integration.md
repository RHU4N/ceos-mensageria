# Integração com LoginAPICeos

Destino existente: `https://loginapiceos.onrender.com`.
Envio: `POST /iot/internal/measurements`, com `Content-Type: application/json`
e `x-ceos-service-key`. Não usar JWT de usuário no Consumer ou no ESP32.

O Backend reutiliza IoTRoutes, IoTController, IoTUseCases, o model Mongoose
IoTMeasurement e IoTMeasurementRepositoryImpl. O evento completo é validado
antes da primeira gravação. O proprietário é resolvido pelo mapa controlado
`CEOS_DEVICE_OWNERS`, que aceita ObjectId ou e-mail cadastrado e exige usuário ativo.
Um userId vindo do evento é rejeitado.

O Repository exige índice único esparso em idempotencyKey e faz upsert com
`$setOnInsert`, validação Mongoose e write concern majority. Não há transações,
migração de coleção nem exclusão de índices. Duplicata com conteúdo idêntico
é sucesso; conteúdo diferente sob a mesma chave recebe 409. Uma falha na terceira
medição pode deixar duas gravações; o retry confirma as anteriores e completa as
faltantes. A coleção deve ser comum: time series não suporta esta garantia.

O Consumer valida a resposta: success=true, eventId e deviceId corretos,
persisted=4 e quatro recibos únicos com id e chave compatíveis. Um 200 genérico
ou incompleto falha a invocação. Redirecionamentos são recusados para proteger a chave.

`GET /iot/internal/health` exige a chave e verifica conta e índice, sem retornar
identidades. Deve estar pronto antes da ativação do Consumer.
Produção exige HTTPS e configuração explícita do proxy confiável no Express.

As consultas `GET /iot/measurements` e `GET /iot/measurements/:id` continuam
autenticadas pelo JWT e filtram userId. O teste de integração verifica que outro
usuário não consegue recuperar as medições. Consulte também
[documentação do Backend](https://github.com/RHU4N/LoginAPICeos/blob/feat/SCRUM-75-iot-ingestion/docs/IOT-MESSAGING.md).
