'use strict';
// Adaptador Vercel sobre o mesmo núcleo usado pelo Azure. A fila é injetada (queue.js).
const { createConsumer } = require('../consumer');
const { sendDeadLetter } = require('../deadLetter');
const { hasFunctionKey } = require('../functionKey');
const { createDevicePublisher } = require('../platformClient');
const { createPublisher } = require('../publisher');

const TOPIC = 'ceos-iot-medicoes';
const RETENTION_SECONDS = 7 * 24 * 60 * 60; // máximo do Vercel Queues
const MAX_ATTEMPTS = 5; // mesmo maxDequeueCount do host.json

const context = (attempts) => ({ log: (line) => console.log(line), triggerMetadata: { dequeueCount: attempts } });
const toResponse = ({ status, jsonBody }) =>
  jsonBody ? Response.json(jsonBody, { status }) : new Response(null, { status });

function createHandlers({ send, env = process.env, fetchImpl = globalThis.fetch }) {
  // Só resolve depois que a fila aceitou a mensagem. O erro do SDK é substituído
  // para que um status dele (ex.: 429) nunca seja confundido com o do backend.
  const publish = async (event) => {
    try {
      // Sem idempotencyKey na publicação: o reenvio do dispositivo entra na fila, como no Azure;
      // a duplicata é absorvida pela persistência idempotente no backend.
      await send(TOPIC, event, { retentionSeconds: RETENTION_SECONDS });
    } catch (error) {
      console.log(JSON.stringify({ eventId: event.eventId, etapa: 'publicacao', resultado: 'falha', tipoErro: error?.name || 'QUEUE_PUBLICATION' }));
      throw new Error('QUEUE_PUBLICATION');
    }
  };
  const devicePublisher = createDevicePublisher(publish, { env, fetchImpl });
  const legacyPublisher = createPublisher(publish);
  const consumer = createConsumer({ env, fetchImpl });

  return {
    measurements: async (request) => toResponse(await devicePublisher(request, context())),
    registrarLeitura: async (request) => hasFunctionKey(request, env)
      ? toResponse(await legacyPublisher(request, context()))
      : new Response(null, { status: 401 }),
    // Retornar confirma a mensagem; lançar faz a fila reentregar. Nunca descartar.
    consume: async (message, metadata) => {
      const attempts = metadata.deliveryCount;
      try {
        await consumer(message, context(attempts));
      } catch (error) {
        if (attempts < MAX_ATTEMPTS) throw error;
        const log = { eventId: message?.eventId, messageId: metadata.messageId, etapa: 'dead-letter', tentativa: attempts };
        try {
          await sendDeadLetter({ message, error, attempts, fallbackId: metadata.messageId }, { env, fetchImpl });
        } catch (failure) {
          console.log(JSON.stringify({ ...log, resultado: 'falha' }));
          throw failure;
        }
        console.log(JSON.stringify({ ...log, resultado: 'registrado' }));
      }
    },
    // 30 s como no Azure; depois de muitas falhas espaça para não gastar a cota.
    retry: (_error, metadata) => ({ afterSeconds: metadata.deliveryCount <= MAX_ATTEMPTS ? 30 : 300 }),
  };
}

module.exports = { createHandlers, TOPIC, RETENTION_SECONDS, MAX_ATTEMPTS };
