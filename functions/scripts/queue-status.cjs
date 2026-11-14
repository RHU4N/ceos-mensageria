const { QueueClient } = require('@azure/storage-queue');
const { parseQueueEvent } = require('../src/eventContract');
async function main() {
  if (!process.env.AzureWebJobsStorage) throw new Error('Conexão ausente.');
  for (const name of ['ceos-iot-medicoes', 'ceos-iot-medicoes-poison']) {
    const queue = new QueueClient(process.env.AzureWebJobsStorage, name);
    const exists = await queue.exists();
    if (!exists) { console.log(JSON.stringify({ fila: name, existe: false })); continue; }
    const properties = await queue.getProperties();
    console.log(JSON.stringify({ fila: name, existe: true, quantidadeAproximada: properties.approximateMessagesCount }));
    const result = await queue.peekMessages({ numberOfMessages: 32 });
    for (const message of result.peekedMessageItems) {
      try {
        const event = parseQueueEvent(message.messageText);
        console.log(JSON.stringify({ messageId: message.messageId, eventId: event.eventId, deviceId: event.deviceId,
          valido: true, schemaVersion: event.schemaVersion, medicoes: event.measurements.length }));
      } catch (error) {
        console.log(JSON.stringify({ messageId: message.messageId, valido: false, tipoErro: error.code || 'INVALID_EVENT' }));
      }
    }
  }
}
main().catch(() => { console.error('QUEUE_INSPECTION_FAILED'); process.exitCode = 1; });
