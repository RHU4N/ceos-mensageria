const { app, output } = require('@azure/functions');
const { normalizeWeatherReading } = require('../normalizeWeatherReading');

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
  handler: async (request, context) => {
    let reading;
    try {
      reading = await request.json();
    } catch {
      return { status: 400, jsonBody: { success: false, error: 'JSON inválido.' } };
    }

    let event;
    try {
      event = normalizeWeatherReading(reading);
    } catch (error) {
      return { status: 400, jsonBody: { success: false, error: error.message } };
    }

    // The queue message is not an indicator that MongoDB has already persisted the reading.
    context.extraOutputs.set(queueOutput, JSON.stringify(event));
    context.log('Medição enfileirada:', event.eventId);
    return {
      status: 202,
      jsonBody: {
        success: true,
        status: 'queued',
        eventId: event.eventId,
        quantity: event.measurements.length,
      },
    };
  },
});
