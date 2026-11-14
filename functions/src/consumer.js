'use strict';
const { parseQueueEvent } = require('./eventContract');

class ProcessingError extends Error {
  constructor(code, transient = false, status) {
    super(code); this.name = 'ProcessingError'; this.code = code;
    this.transient = transient; this.status = status;
  }
}
function backendConfiguration(env) {
  let url;
  try { url = new URL(env.CEOS_BACKEND_URL); } catch { throw new ProcessingError('BACKEND_CONFIGURATION'); }
  const local = ['localhost', '127.0.0.1', '[::1]'].includes(url.hostname);
  if ((url.protocol !== 'https:' && !(env.CEOS_ALLOW_LOCAL_HTTP === 'true' && local && url.protocol === 'http:')) ||
      url.username || url.password || url.search || url.hash ||
      !env.CEOS_SERVICE_KEY || env.CEOS_SERVICE_KEY.length < 32) throw new ProcessingError('BACKEND_CONFIGURATION');
  const timeoutMs = Number(env.CEOS_BACKEND_TIMEOUT_MS || 10000);
  if (!Number.isInteger(timeoutMs) || timeoutMs < 10 || timeoutMs > 60000) throw new ProcessingError('BACKEND_CONFIGURATION');
  return { url: new URL('/iot/internal/measurements', url).href, key: env.CEOS_SERVICE_KEY, timeoutMs };
}
function structuredLog(context, entry) { context.log(JSON.stringify(entry)); }
function createConsumer({ fetchImpl = globalThis.fetch, env = process.env } = {}) {
  return async (message, context) => {
    let event;
    try {
      event = parseQueueEvent(message);
      const config = backendConfiguration(env);
      structuredLog(context, { eventId: event.eventId, deviceId: event.deviceId, etapa: 'consumo', resultado: 'iniciado',
        tentativa: context.triggerMetadata?.dequeueCount });
      const abort = new AbortController();
      const timer = setTimeout(() => abort.abort(), config.timeoutMs);
      try {
        const response = await fetchImpl(config.url, {
          method: 'POST', redirect: 'error', signal: abort.signal,
          headers: { 'content-type': 'application/json', 'x-ceos-service-key': config.key },
          body: JSON.stringify(event),
        });
        if (!response.ok) throw new ProcessingError('BACKEND_HTTP_ERROR', response.status === 429 || response.status >= 500, response.status);
        let body;
        try { body = await response.json(); } catch { throw new ProcessingError('INVALID_PERSISTENCE_ACK', true); }
        const receipts = body?.data?.measurements;
        const expected = event.measurements.length;
        if (body?.success !== true || body.data?.eventId !== event.eventId || body.data?.deviceId !== event.deviceId ||
            body.data.persisted !== expected || !Array.isArray(receipts) || receipts.length !== expected ||
            new Set(receipts.map((r) => r.idempotencyKey)).size !== expected ||
            !event.measurements.every((m) => receipts.some((r) => r.idempotencyKey === m.idempotencyKey && typeof r.id === 'string' && r.id.length > 0))) {
          throw new ProcessingError('INVALID_PERSISTENCE_ACK', true);
        }
      } catch (error) {
        if (error instanceof ProcessingError) throw error;
        throw new ProcessingError(abort.signal.aborted ? 'BACKEND_TIMEOUT' : 'BACKEND_NETWORK_ERROR', true);
      } finally { clearTimeout(timer); }
      structuredLog(context, { eventId: event.eventId, deviceId: event.deviceId, etapa: 'persistencia', resultado: 'confirmado', quantidade: event.measurements.length });
    } catch (error) {
      structuredLog(context, { eventId: event?.eventId, deviceId: event?.deviceId, etapa: 'consumo', resultado: 'falha',
        tipoErro: error.code || 'PROCESSING_ERROR', transitorio: error.transient === true, status: error.status });
      // O host retém e reentrega; falhas permanentes também esgotam o limite e vão para poison.
      throw error;
    }
  };
}
module.exports = { createConsumer, backendConfiguration, ProcessingError };
