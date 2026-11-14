const { app, output } = require('@azure/functions');
const { createPublisher } = require('../publisher');

const queueOutput = output.storageQueue({
  queueName: 'ceos-iot-medicoes',
  connection: 'AzureWebJobsStorage',
});

// AuthLevel.Function requires a valid Function key. Do not publish keys in a public Wokwi sketch.
app.http('registrar_leitura_ceos', {
  route: 'registrar-leitura',
  methods: ['POST'],
  authLevel: 'function',
  extraOutputs: [queueOutput],
  // A escrita do binding é concluída pelo host após o handler. Uma falha nesse
  // estágio falha a invocação HTTP; o handler só captura falhas locais de binding.
  handler: createPublisher((event, context) => context.extraOutputs.set(queueOutput, JSON.stringify(event))),
});
