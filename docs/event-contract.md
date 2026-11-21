# Contrato de eventos

## Compatibilidade v1

O Publisher legado aceita o contrato existente, sem exigir novos campos do Wokwi:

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

## Dispositivo autenticado v2

`POST /api/iot/measurements` na Function existente exige Bearer deviceToken.
O cadastro e o pareamento continuam na LoginAPI Azure. Um envio espontâneo contém:

```json
{
  "deviceId": "<ID gerado no cadastro>",
  "eventId": "<UUID preservado nas tentativas>",
  "measurements": [
    {"sensorId":"dht22-temperatura","valor":24.16},
    {"sensorId":"dht22-umidade","valor":60.16},
    {"sensorId":"bmp180-temperatura","valor":25.16},
    {"sensorId":"bmp180-pressao","valor":1013.16}
  ]
}
```

Os números são exemplos de contrato, não amostras coletadas. READ_ONCE acrescenta
requestId e leaseToken da consulta de comandos; todos os sensores cadastrados
devem estar no resultado. Sem relógio de coleta confiável, collectedAt é omitido;
o Backend identifica o horário como receivedAt. O firmware não envia userId.

O Backend acrescenta schemaVersion=2, versão da credencial, tipos/unidades e chaves
canônicas. A fila não transporta deviceToken nem leaseToken. O mesmo eventId e os
mesmos valores são reutilizados após timeout ou reentrega; uma nova coleta não
deve ser disfarçada como repetição da anterior. No v1 um novo POST gera novo UUID;
a garantia de retry HTTP estável do v2 não deve ser atribuída ao legado.

JSON e enums técnicos mantêm a grafia original: valor numérico com ponto, unidade
C e estados como PROCESSING. A interface pt-BR apresenta vírgula decimal, °C,
datas locais e rótulos traduzidos sem modificar o evento persistido.

Detalhes de limites, autenticação, leases, idempotência e revogação continuam no
[contrato da plataforma](us42-platform.md). Não houve alteração de runtime da
Function ou do Backend nesta revisão de firmware/apresentação.
