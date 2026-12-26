const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { createHandlers, TOPIC, RETENTION_SECONDS } = require('../src/vercel/handlers');
const { sendDeadLetter } = require('../src/deadLetter');
const { hasFunctionKey } = require('../src/functionKey');
const config = require('../vercel.json');
const host = require('../host.json');
const event = require('./fixtures/event-v1.json');

const KEY = 'test-only-function-key-of-at-least-32-characters';
const env = { CEOS_BACKEND_URL: 'https://backend.example', CEOS_SERVICE_KEY: 'test-only-service-key-of-at-least-32-characters', CEOS_FUNCTION_KEY: KEY };
const reading = { temperatura_dht22: 24.5, umidade: 61.2, temperatura_bmp180: 25.3, pressao_hpa: 1013.8 };
const json = (body, status = 200) => new Response(JSON.stringify(body), { status });
const ack = (value) => json({ success: true, data: { eventId: value.eventId, deviceId: value.deviceId, persisted: 4,
  measurements: value.measurements.map((m, i) => ({ id: String(i), idempotencyKey: m.idempotencyKey })) } });
const post = (url, body, headers = {}) => new Request(url, { method: 'POST', headers, body: JSON.stringify(body) });
const device = () => post('https://x.example/api/iot/measurements', { any: 1 }, { authorization: 'Bearer ' + 'a'.repeat(43) });
const legacy = (headers = { 'x-functions-key': KEY }, query = '', body = reading) =>
  post('https://x.example/api/registrar-leitura' + query, body, headers);
const metadata = (deliveryCount) => ({ deliveryCount, messageId: 'msg-1' });
const down = async () => json({}, 503);

test.beforeEach((t) => { t.mock.method(console, 'log', () => {}); });

test('Vercel publica evento canônico com idempotência e retenção máxima antes do 202', async () => {
  const sent = [];
  let release;
  const handlers = createHandlers({ env, fetchImpl: async () => json({ success: true, data: event }),
    send: (...args) => { sent.push(args); return new Promise((resolve) => { release = resolve; }); } });
  let response;
  const pending = handlers.measurements(device()).then((value) => { response = value; });
  while (!release) await new Promise((resolve) => setImmediate(resolve));
  assert.equal(response, undefined, 'não responder antes da fila aceitar');
  release({ messageId: 'msg-1' });
  await pending;
  assert.equal(response.status, 202);
  assert.deepEqual(await response.json(), { eventId: event.eventId, status: 'QUEUED' });
  assert.deepEqual(sent, [[TOPIC, event, { retentionSeconds: RETENTION_SECONDS }]]);
  assert.equal(RETENTION_SECONDS, 604800);
});

test('Falha da fila vira 503 nas duas rotas, mesmo com status no erro do SDK', async () => {
  const handlers = createHandlers({ env, fetchImpl: async () => json({ success: true, data: event }),
    send: async () => { throw Object.assign(new Error('x'), { status: 429 }); } });
  assert.equal((await handlers.measurements(device())).status, 503);
  assert.equal((await handlers.registrarLeitura(legacy())).status, 503);
  const nameless = createHandlers({ env, send: async () => { throw null; } });
  assert.equal((await nameless.registrarLeitura(legacy())).status, 503);
});

test('Token ausente responde 401 sem corpo e sem publicar', async () => {
  const handlers = createHandlers({ env, send: () => assert.fail() });
  const response = await handlers.measurements(post('https://x.example/api/iot/measurements', {}));
  assert.equal(response.status, 401);
  assert.equal(await response.text(), '');
});

test('registrar-leitura aceita a chave por header ou ?code= e publica', async () => {
  const sent = [];
  const handlers = createHandlers({ env, send: async (...args) => sent.push(args) });
  assert.equal((await handlers.registrarLeitura(legacy())).status, 202);
  assert.equal((await handlers.registrarLeitura(legacy({}, '?code=' + KEY))).status, 202);
  assert.equal(sent.length, 2);
  assert.equal(sent[0][2].idempotencyKey, undefined);
  assert.equal((await handlers.registrarLeitura(legacy(undefined, '', {}))).status, 400);
});

test('registrar-leitura falha fechada', async () => {
  const handlers = createHandlers({ env, send: () => assert.fail() });
  for (const request of [legacy({}), legacy({ 'x-functions-key': KEY + 'x' }), legacy({}, '?code=errada')]) {
    assert.equal((await handlers.registrarLeitura(request)).status, 401);
  }
  for (const value of [undefined, '', 'curta']) {
    assert.equal(hasFunctionKey(legacy({ 'x-functions-key': value || '' }), { CEOS_FUNCTION_KEY: value }), false);
  }
});

test('Consumidor confirma somente com recibos do backend', async () => {
  const handlers = createHandlers({ env, send: null, fetchImpl: async (url) => {
    assert.equal(url, 'https://backend.example/iot/internal/measurements');
    return ack(event);
  } });
  await handlers.consume(event, metadata(1));
  await handlers.consume(event, metadata(7));
});

test('Falhas 1 a 4 só reentregam; a 5ª registra dead-letter e confirma', async () => {
  const urls = [];
  let body;
  let headers;
  const handlers = createHandlers({ env, fetchImpl: async (url, options) => {
    urls.push(url);
    if (!url.endsWith('/dead-letters')) return down();
    body = JSON.parse(options.body); headers = options.headers;
    return json({ success: true }, 201);
  } });
  for (let n = 1; n < host.extensions.queues.maxDequeueCount; n++) {
    await assert.rejects(handlers.consume(event, metadata(n)), { code: 'BACKEND_HTTP_ERROR' });
  }
  assert.ok(urls.every((url) => url.endsWith('/measurements')));
  await handlers.consume(event, metadata(5));
  assert.equal(urls.at(-1), 'https://backend.example/iot/internal/dead-letters');
  assert.equal(headers['x-ceos-service-key'], env.CEOS_SERVICE_KEY);
  assert.deepEqual(body, { source: 'ceos-iot-medicoes', eventId: event.eventId, errorCode: 'BACKEND_HTTP_ERROR', attempts: 5, payload: event });
});

test('Sem confirmação do dead-letter a mensagem continua na fila', async () => {
  for (const reply of [down, async () => json({ success: false }), async () => new Response('<html>'),
    async () => { throw new Error('rede'); }]) {
    const handlers = createHandlers({ env, fetchImpl: (url) => (url.endsWith('/dead-letters') ? reply() : down()) });
    await assert.rejects(handlers.consume(event, metadata(5)));
    await assert.rejects(handlers.consume(event, metadata(40)));
  }
  // Configuração ausente também não descarta.
  await assert.rejects(createHandlers({ env: {} }).consume(event, metadata(9)));
});

test('Mensagem sem eventId válido usa o messageId no dead-letter', async () => {
  let body;
  const fetchImpl = async (_url, options) => { body = JSON.parse(options.body); return json({ success: true }); };
  await createHandlers({ env, fetchImpl }).consume('{', metadata(5));
  assert.equal(body.eventId, 'msg-1');
  assert.equal(body.errorCode, 'INVALID_EVENT');
  await sendDeadLetter({ message: null, error: new Error(), attempts: 5, fallbackId: 'msg-2' }, { env, fetchImpl });
  assert.equal(body.errorCode, 'PROCESSING_ERROR');
});

test('Backoff de 30 s e depois 5 min, sem nunca confirmar pela política', () => {
  const { retry } = createHandlers({ env });
  assert.deepEqual(retry(null, metadata(1)), { afterSeconds: 30 });
  assert.deepEqual(retry(null, metadata(5)), { afterSeconds: 30 });
  assert.deepEqual(retry(null, metadata(6)), { afterSeconds: 300 });
});

test('Rotas públicas e gatilho privado usam o adaptador (SDK simulado)', async () => {
  const sdk = require.resolve('@vercel/queue');
  const calls = {};
  require.cache[sdk] = { id: sdk, filename: sdk, loaded: true, exports: { QueueClient: class {
    send = async () => ({ messageId: 'msg-1' });
    handleCallback = (handler, options) => { Object.assign(calls, { handler, options }); return 'consumer'; };
  } } };
  const load = async (file) => (await import(pathToFileURL(path.join(__dirname, '..', file)))).POST;
  for (const file of Object.keys(config.functions)) assert.ok(await load(file), file);
  assert.equal(await load('api/queues/processar-medicao.mjs'), 'consumer');
  assert.equal((await (await load('api/iot/measurements.mjs'))(post('https://x.example/', {}))).status, 401);
  assert.equal(calls.options.visibilityTimeoutSeconds, 30);
  assert.equal(typeof calls.options.retry, 'function');
  const [trigger] = config.functions['api/queues/processar-medicao.mjs'].experimentalTriggers;
  assert.deepEqual(trigger, { type: 'queue/v2beta', topic: TOPIC, maxConcurrency: 1 });
});
