const test = require('node:test');
const assert = require('node:assert/strict');
const { createPublisher } = require('../src/publisher');
const { createConsumer } = require('../src/consumer');
const { parseQueueEvent, validateEvent } = require('../src/eventContract');
const event = require('./fixtures/event-v1.json');
const env = { CEOS_BACKEND_URL: 'https://backend.example', CEOS_SERVICE_KEY: 'test-only-service-key-of-at-least-32-characters' };
const context = () => ({ log() {}, triggerMetadata: { dequeueCount: 1 } });
const ack = (value) => ({ success: true, data: { eventId: value.eventId, deviceId: value.deviceId, persisted: 4,
  measurements: value.measurements.map((m, i) => ({ id: String(i), idempotencyKey: m.idempotencyKey })) } });
const reading = { temperatura_dht22: 24.5, umidade: 61.2, temperatura_bmp180: 25.3, pressao_hpa: 1013.8 };

test('Publisher aceita Wokwi e encaminha quatro medições', async () => {
  let published;
  const response = await createPublisher(async (value) => { published = value; })({ json: async () => reading }, context());
  assert.equal(response.status, 202); validateEvent(published);
  assert.equal(new Set(published.measurements.map((m) => m.physicalSensorId)).size, 2);
  assert.equal(new Set(published.measurements.map((m) => m.sensorId)).size, 4);
});
test('Publisher rejeita JSON malformado e payload incompleto sem publicar', async () => {
  const publisher = createPublisher(() => assert.fail('Não publicar'));
  assert.equal((await publisher({ json: async () => { throw new Error(); } }, context())).status, 400);
  assert.equal((await publisher({ json: async () => ({ umidade: 1 }) }, context())).status, 400);
});
test('Publisher sinaliza erro local de binding sem expor credenciais', async () => {
  const response = await createPublisher(() => { throw new Error(env.CEOS_SERVICE_KEY); })({ json: async () => reading }, context());
  assert.equal(response.status, 503); assert.ok(!JSON.stringify(response).includes(env.CEOS_SERVICE_KEY));
});
test('Consumer autentica e só confirma o evento com quatro recibos', async () => {
  await createConsumer({ env, fetchImpl: async (url, options) => {
    assert.equal(url, 'https://backend.example/iot/internal/measurements');
    assert.equal(options.headers['x-ceos-service-key'], env.CEOS_SERVICE_KEY);
    assert.equal(options.redirect, 'error');
    return new Response(JSON.stringify(ack(JSON.parse(options.body))), { status: 200 });
  } })(JSON.stringify(event), context());
});
for (const [name, mutate] of [
  ['versão desconhecida', (e) => { e.schemaVersion = 2; }],
  ['UUID ausente', (e) => { delete e.eventId; }],
  ['dispositivo inválido', (e) => { e.deviceId = '../invalid'; }],
  ['medição ausente', (e) => { e.measurements.pop(); }],
  ['NaN', (e) => { e.measurements[0].valor = NaN; }],
  ['sensor duplicado', (e) => { e.measurements[1] = e.measurements[0]; }],
  ['unidade errada', (e) => { e.measurements[0].unidade = 'K'; }],
  ['timestamp inválido', (e) => { e.receivedAt = '2026-02-30T00:00:00.000Z'; }],
  ['chave divergente', (e) => { e.measurements[0].idempotencyKey = 'outra'; }],
  ['userId externo', (e) => { e.userId = 'arbitrario'; }],
]) test(`Contrato rejeita ${name}`, () => { const value = structuredClone(event); mutate(value); assert.throws(() => validateEvent(value)); });
test('Consumer rejeita JSON inválido antes do HTTP', async () => {
  await assert.rejects(createConsumer({ env, fetchImpl: () => assert.fail() })('{', context()), { code: 'INVALID_EVENT' });
});
for (const status of [400, 401, 403, 409, 422, 429, 500, 503]) test(`HTTP ${status} falha a invocação para retry/poison`, async () => {
  await assert.rejects(createConsumer({ env, fetchImpl: async () => new Response('{}', { status }) })(event, context()),
    (e) => e.status === status && e.transient === (status === 429 || status >= 500));
});
test('Consumer detecta erro de rede, sem registrar mensagem sensível', async () => {
  const logs = [];
  await assert.rejects(createConsumer({ env, fetchImpl: async () => { throw new Error(env.CEOS_SERVICE_KEY); } })(event, { log: (x) => logs.push(x) }), { code: 'BACKEND_NETWORK_ERROR' });
  assert.ok(!logs.join('').includes(env.CEOS_SERVICE_KEY));
});
test('Consumer cancela timeout inclusive durante a resposta', async () => {
  const fetchImpl = async (_url, { signal }) => new Promise((_resolve, reject) => signal.addEventListener('abort', () => reject(new Error('abort'))));
  await assert.rejects(createConsumer({ env: { ...env, CEOS_BACKEND_TIMEOUT_MS: '10' }, fetchImpl })(event, context()), { code: 'BACKEND_TIMEOUT' });
});
test('Consumer não aceita sucesso sem prova de persistência', async () => {
  for (const body of [{ success: true }, { ...ack(event), data: { ...ack(event).data, persisted: 2 } }]) {
    await assert.rejects(createConsumer({ env, fetchImpl: async () => new Response(JSON.stringify(body)) })(event, context()), { code: 'INVALID_PERSISTENCE_ACK' });
  }
});
test('Consumer recusa URL insegura e segredo ausente', async () => {
  for (const overrides of [{ CEOS_BACKEND_URL: 'http://example.com' }, { CEOS_SERVICE_KEY: '' }, { CEOS_BACKEND_URL: 'https://user:secret@example.com' }]) {
    await assert.rejects(createConsumer({ env: { ...env, ...overrides }, fetchImpl: () => assert.fail() })(event, context()), { code: 'BACKEND_CONFIGURATION' });
  }
});
test('Reentrega após 503 mantém eventId e recupera', async () => {
  let attempts = 0;
  const consume = createConsumer({ env, fetchImpl: async () => ++attempts === 1 ? new Response('{}', { status: 503 }) : new Response(JSON.stringify(ack(event))) });
  await assert.rejects(consume(event, context())); await consume(event, context()); assert.equal(attempts, 2);
});
test('Converte envelope antigo e Base64 preservando IDs e chaves', () => {
  const fields = ['temperatura_dht22', 'umidade', 'temperatura_bmp180', 'pressao_hpa'];
  const legacy = { ...event, timestamp: event.receivedAt, measurements: event.measurements.map((m, i) => ({ ...m, sensorId: m.physicalSensorId,
    idempotencyKey: event.eventId + ':' + fields[i] })) };
  delete legacy.receivedAt;
  const converted = parseQueueEvent(Buffer.from(JSON.stringify(legacy)).toString('base64'));
  assert.equal(converted.eventId, legacy.eventId);
  assert.deepEqual(converted.measurements.map((m) => m.idempotencyKey), legacy.measurements.map((m) => m.idempotencyKey));
  assert.deepEqual(converted.measurements.map((m) => m.sensorId), event.measurements.map((m) => m.sensorId));
});
test('Contrato aceita frações ISO reduzidas pelo output binding do Azure', () => {
  for (const fraction of ['', '.0', '.09', '.090']) {
    const value = structuredClone(event);
    value.receivedAt = '2026-11-14T10:00:00' + fraction + 'Z';
    value.measurements.forEach((m) => { m.timestamp = value.receivedAt; });
    validateEvent(value);
  }
});
