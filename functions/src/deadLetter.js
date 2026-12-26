'use strict';
// Equivalente HTTP da poison queue, para hosts sem fila de mensagens mortas nativa.
const { backendConfiguration } = require('./consumer');
const { UUID } = require('./eventContract');

const SOURCE = 'ceos-iot-medicoes';

// Só retorna quando o backend confirma o registro; qualquer outro resultado lança.
async function sendDeadLetter({ message, error, attempts, fallbackId }, { env = process.env, fetchImpl = globalThis.fetch } = {}) {
  const config = backendConfiguration(env);
  const response = await fetchImpl(new URL('/iot/internal/dead-letters', config.url).href, {
    method: 'POST',
    redirect: 'error',
    signal: AbortSignal.timeout(config.timeoutMs),
    headers: { 'content-type': 'application/json', 'x-ceos-service-key': config.key },
    body: JSON.stringify({
      source: SOURCE,
      eventId: UUID.test(message?.eventId) ? message.eventId : fallbackId.slice(0, 128), // limite da LoginAPI
      errorCode: error?.code || 'PROCESSING_ERROR',
      attempts,
      payload: message,
    }),
  });
  if (!response.ok || (await response.json())?.success !== true) throw new Error('DEAD_LETTER_REJECTED');
}

module.exports = { sendDeadLetter, SOURCE };
