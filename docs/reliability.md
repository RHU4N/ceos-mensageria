# Retry, poison e idempotência

Configuração conservadora em functions/host.json: extension bundle
`[4.0.0, 5.0.0)`, maxDequeueCount=5, visibilityTimeout=30 segundos, batchSize=1,
newBatchThreshold=0, maxPollingInterval=5 segundos, messageEncoding=none e
concorrência dinâmica desabilitada. A concorrência pode crescer com múltiplas
instâncias no Azure; batchSize não impõe serialização global.

O host obtém a mensagem e a exclui somente depois da invocação bem-sucedida.
Exceções de contrato, rede, timeout, HTTP, configuração ou persistência são
relançadas. Falhas transitórias incluem 429, 5xx, rede e timeout; erros permanentes
incluem contrato, versão, autenticação e conflito. Ambos são retidos para diagnóstico
e esgotam o limite do host; não retornamos sucesso para descartar falhas permanentes.
Não há loop adicional de retry HTTP dentro de cada invocação.

Após falha, o host aplica visibilityTimeout. Após cinco tentativas de processamento,
incluindo a primeira, encaminha a mensagem para `ceos-iot-medicoes-poison`.
O host cria essa fila quando necessário. Encerramento abrupto pode aplicar o
timeout de invisibilidade do serviço, diferente do valor de retry configurado.
Os tempos de polling e a escala impedem prometer uma latência exata.

Não há Consumer automático para poison, pois isso removeria evidências ou
criaria um ciclo de reprocessamento. O operador identifica a causa, corrige o
destino e revisa um evento por vez:

```powershell
cd functions
node scripts/poison.cjs inspect
node scripts/poison.cjs replay <eventId> <sha256-retornado> SCRUM-280
```

A conexão vem de AzureWebJobsStorage, fora do Git. A inspeção usa peek: não adquire
lease nem altera mensagens. Retorna IDs, validade e hash; nunca imprime o payload.
Se a fila não existir, informa o fato e não a cria. Replay exige evento, hash e
referência de revisão, recebe uma única mensagem com lease, valida o contrato,
publica preservando eventId e só depois exclui a original. Se o envio falhar,
libera a mensagem. Se a exclusão falhar após o envio, uma eventual reentrega é
idempotente. Se a cabeça da fila não corresponder à revisão, cancela e libera;
o script não procura drenando mensagens nem reprocessa um lote automaticamente.

Mensagens inválidas exigem correção consciente do produtor/contrato e preservação
do original para diagnóstico. O script recusa reconstruir IDs ou inventar dados.
O limite da Queue Storage é 64 KiB; os quatro valores desse contrato ficam bem abaixo.

O índice único no MongoDB protege contra concorrência. A chave lógica no banco é
eventId:sensorId, inclusive para eventos legados. O TTL já existente retém medições
por 90 dias, portanto não prometer deduplicação eterna após remoção por retenção.

Logs estruturados usam eventId, deviceId, etapa, resultado e tipoErro. Não registrar
chaves, URLs com credenciais, JWTs ou erros brutos de rede/driver.

Referências oficiais:
[Queue Trigger](https://learn.microsoft.com/azure/azure-functions/functions-bindings-storage-queue-trigger),
[configuração do binding](https://learn.microsoft.com/azure/azure-functions/functions-bindings-storage-queue).
