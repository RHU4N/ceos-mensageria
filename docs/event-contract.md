# Contrato de eventos

O Publisher aceita o contrato existente, sem exigir novos campos do Wokwi:

```json
{"temperatura_dht22":24.5,"umidade":61.2,"temperatura_bmp180":25.3,"pressao_hpa":1013.8}
```

`deviceId` é opcional na entrada e usa `CEOS_DEVICE_ID` ou
`wokwi-esp32-001`. O Publisher gera um UUID e registra `receivedAt`.
Cada evento contém `schemaVersion=1`, `eventId`, `deviceId`, `receivedAt`
e exatamente quatro medições. A amostra completa é
[functions/test/fixtures/event-v1.json](../functions/test/fixtures/event-v1.json).

| Sensor físico | sensorId da medição | sensorTipo | unidade | campo Wokwi |
| --- | --- | --- | --- | --- |
| DHT22 | dht22-temperatura | temperatura | C | temperatura_dht22 |
| DHT22 | dht22-umidade | umidade | % | umidade |
| BMP180 | bmp180-temperatura | temperatura | C | temperatura_bmp180 |
| BMP180 | bmp180-pressao | pressao | hPa | pressao_hpa |

São dois sensores físicos e quatro medições. A unidade `C` mantém o DTO existente.
Cada medição inclui valor numérico finito, timestamp, physicalSensorId,
timestampOrigin e idempotencyKey. A chave nova é `eventId:sensorId`.

O Wokwi não fornece horário de coleta neste contrato. Por isso `timestamp` é
igual a `receivedAt` e `timestampOrigin=receivedAt`. Não inferir horário de coleta.
Datas UTC ISO-8601 aceitam segundos com zero a três dígitos fracionários, pois o
output binding real pode serializar `.090Z` como `.09Z`. Datas impossíveis são rejeitadas.

O Consumer aceita JSON bruto e Base64 legado. O envelope v1 antigo continha
`timestamp` na raiz, `dht22`/`bmp180` em sensorId e chaves pelo campo Wokwi.
A conversão reconhece somente esse formato comprovado, conserva eventId e a chave
original no transporte, acrescenta receivedAt e identifica as quatro medições.
O Backend usa uma chave canônica no banco e guarda a original em metadata.
Nunca gerar novo eventId durante retry ou replay. Não converter versões desconhecidas
ou dados irrecuperáveis silenciosamente.

O validador é idêntico nos dois repositórios; o teste de contrato compara código e
fixture. Um novo POST Wokwi é um novo evento. A deduplicação cobre a reentrega do
mesmo evento na fila, não inferências a partir de valores ambientais iguais.
