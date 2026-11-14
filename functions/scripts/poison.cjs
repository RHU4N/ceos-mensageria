const { QueueClient } = require('@azure/storage-queue');
const { parseQueueEvent } = require('../src/eventContract');
const { createHash } = require('node:crypto');

const MAIN_QUEUE = 'ceos-iot-medicoes';
const POISON_QUEUE = MAIN_QUEUE + '-poison';
const fingerprint = (message) => createHash('sha256').update(message).digest('hex');
function inspect(message) {
  try {
    const event = parseQueueEvent(message.messageText);
    return { messageId: message.messageId, eventId: event.eventId, deviceId: event.deviceId,
      valido: true, sha256: fingerprint(message.messageText) };
  } catch (error) {
    return { messageId: message.messageId, valido: false, tipoErro: error.code || 'INVALID_EVENT', sha256: fingerprint(message.messageText) };
  }
}
async function replay({ poison, main, eventId, sha256, review }) {
  if (!review || !/^[0-9a-f]{64}$/i.test(sha256 || '') || !eventId) throw new Error('Revisão, eventId e SHA-256 são obrigatórios.');
  // Somente um lease de cada vez; não drenar a poison queue.
  const { receivedMessageItems } = await poison.receiveMessages({ numberOfMessages: 1, visibilityTimeout: 60 });
  const message = receivedMessageItems[0];
  if (!message) return { resultado: 'vazia' };
  let sent = false;
  try {
    const event = parseQueueEvent(message.messageText);
    if (event.eventId !== eventId || fingerprint(message.messageText) !== sha256) {
      throw new Error('Mensagem recebida difere do evento revisado; inspecione novamente.');
    }
    const result = await main.sendMessage(JSON.stringify(event));
    sent = true;
    // Se a exclusão falhar, o reenvio é idempotente. Nunca excluir antes de publicar.
    await poison.deleteMessage(message.messageId, message.popReceipt);
    return { resultado: 'reenfileirada', eventId, messageId: result.messageId, review };
  } catch (error) {
    if (!sent) await poison.updateMessage(message.messageId, message.popReceipt, message.messageText, 0);
    throw error;
  }
}
async function main() {
  const [command, eventId, sha256, review] = process.argv.slice(2);
  const connection = process.env.AzureWebJobsStorage;
  if (!connection) throw new Error('Defina AzureWebJobsStorage fora do código.');
  const poison = new QueueClient(connection, POISON_QUEUE);
  if (!(await poison.exists())) { console.log(JSON.stringify({ fila: POISON_QUEUE, resultado: 'inexistente' })); return; }
  if (command === 'inspect') {
    const result = await poison.peekMessages({ numberOfMessages: 32 });
    result.peekedMessageItems.forEach((message) => console.log(JSON.stringify(inspect(message))));
  } else if (command === 'replay') {
    console.log(JSON.stringify(await replay({ poison, main: new QueueClient(connection, MAIN_QUEUE), eventId, sha256, review })));
  } else throw new Error('Uso: poison.cjs inspect | replay <eventId> <sha256> <referência-de-revisão>');
}
if (require.main === module) main().catch(() => {
  console.error(JSON.stringify({ resultado: 'falha', tipoErro: 'POISON_OPERATION_FAILED', orientacao: 'Confira configuração, contrato e evento revisado. A mensagem original não é excluída antes do envio.' })); process.exitCode = 1;
});
module.exports = { inspect, replay, fingerprint };
