const { app } = require('@azure/functions');
const { createConsumer } = require('../consumer');

app.storageQueue('processar_medicao_ceos', {
  queueName: 'ceos-iot-medicoes',
  connection: 'AzureWebJobsStorage',
  handler: createConsumer(),
});
