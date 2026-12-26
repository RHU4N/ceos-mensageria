'use strict';
// Único ponto que conhece o SDK. QueueClient publica na fila do próprio deployment: a classe
// Queue (seguir o deployment atual) foi recusada com ForbiddenError neste plano. Mensagens
// pendentes continuam sendo entregues ao deployment que as publicou.
const { QueueClient } = require('@vercel/queue');
const { createHandlers } = require('./handlers');

const queue = new QueueClient();
const handlers = createHandlers({ send: queue.send });

module.exports = {
  measurements: handlers.measurements,
  registrarLeitura: handlers.registrarLeitura,
  consumer: queue.handleCallback(handlers.consume, { visibilityTimeoutSeconds: 30, retry: handlers.retry }),
};
