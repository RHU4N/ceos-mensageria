// Ramos restantes: cliente da plataforma, registro das Functions, contrato v2 e configuração do consumidor.
// Nenhum teste acessa Azure ou a API hospedada: fetch e @azure/functions são substituídos.
const test = require('node:test');
const assert = require('node:assert/strict');
const Module = require('node:module');
const path = require('node:path');
const { randomUUID } = require('node:crypto');
const { callBackend, createDevicePublisher } = require('../src/platformClient');
const { createConsumer, backendConfiguration } = require('../src/consumer');
const { validateEvent, parseQueueEvent, EventValidationError } = require('../src/eventContract');
const { normalizeWeatherReading } = require('../src/normalizeWeatherReading');
const v1 = require('./fixtures/event-v1.json');

const KEY = 'k'.repeat(40);
const env = { CEOS_BACKEND_URL: 'https://api.ceos.test', CEOS_SERVICE_KEY: KEY };
const json = (body, init = {}) => ({ ok: init.ok ?? true, status: init.status ?? 200, json: async () => body });

test('callBackend: sucesso, recusa HTTP e resposta inválida', async () => {
  let seen;
  const data = await callBackend('/iot/internal/x', { a: 1 }, { env, fetchImpl: async (url, init) => { seen = { url: String(url), init }; return json({ success: true, data: { ok: 1 } }); } });
  assert.deepEqual(data, { ok: 1 });
  assert.equal(seen.url, 'https://api.ceos.test/iot/internal/x');
  assert.equal(seen.init.headers['x-ceos-service-key'], KEY);
  await assert.rejects(callBackend('/x', {}, { env, fetchImpl: async () => json({}, { ok: false, status: 409 }) }), (e) => e.message === 'BACKEND_REJECTED' && e.status === 409);
  await assert.rejects(callBackend('/x', {}, { env, fetchImpl: async () => json({ success: true }) }), /INVALID_BACKEND_RESPONSE/);
  await assert.rejects(callBackend('/x', {}, { env, fetchImpl: async () => json({ success: false, data: {} }) }), /INVALID_BACKEND_RESPONSE/);
});

test('createDevicePublisher: tamanho, JSON, token, sucesso e erros do backend', async () => {
  const request = (raw, auth) => ({ text: async () => raw, headers: { get: (h) => (h === 'authorization' ? auth : null) } });
  const token = 'a'.repeat(43);
  const enqueued = [];
  const ok = createDevicePublisher(async (event) => enqueued.push(event), { env, fetchImpl: async () => json({ success: true, data: { eventId: 'e1' } }) });
  assert.equal((await ok(request('x'.repeat(40000), `Bearer ${token}`))).status, 413);
  assert.deepEqual(await ok(request('{', `Bearer ${token}`)), { status: 400, jsonBody: { error: 'INVALID_JSON' } });
  assert.equal((await ok(request('{}', null))).status, 401);
  assert.equal((await ok(request('{}', 'Bearer curto'))).status, 401);
  assert.deepEqual(await ok(request('{}', `Bearer ${token}`)), { status: 202, jsonBody: { eventId: 'e1', status: 'QUEUED' } });
  assert.equal(enqueued.length, 1);
  for (const [status, expected] of [[401, 401], [429, 429], [500, 503]]) {
    const rejected = createDevicePublisher(async () => {}, { env, fetchImpl: async () => json({}, { ok: false, status }) });
    assert.equal((await rejected(request('{}', `Bearer ${token}`))).status, expected);
  }
  const broken = createDevicePublisher(async () => {}, { env, fetchImpl: async () => { throw new Error('rede'); } });
  assert.equal((await broken(request('{}', `Bearer ${token}`))).status, 503);
});

test('registro das Functions e despacho periódico de comandos', async (t) => {
  const registered = {};
  const fakeFunctions = {
    app: {
      http: (name, def) => { registered[name] = def; },
      timer: (name, def) => { registered[name] = def; },
      storageQueue: (name, def) => { registered[name] = def; },
    },
    output: { storageQueue: (def) => ({ type: 'queue', ...def }) },
  };
  const originalResolve = Module._resolveFilename;
  t.after(() => { Module._resolveFilename = originalResolve; delete require.cache['@azure/functions:fake']; });
  require.cache['@azure/functions:fake'] = { id: '@azure/functions:fake', filename: '@azure/functions:fake', loaded: true, exports: fakeFunctions };
  Module._resolveFilename = function resolve(request, ...rest) {
    return request === '@azure/functions' ? '@azure/functions:fake' : originalResolve.call(this, request, ...rest);
  };
  for (const file of ['iotPlatform', 'processarMedicao', 'registrarLeitura']) {
    delete require.cache[path.join(__dirname, '..', 'src', 'functions', `${file}.js`)];
    require(`../src/functions/${file}`);
  }
  assert.deepEqual(Object.keys(registered).sort(), ['iot_command_dispatch', 'iot_device_measurements', 'processar_medicao_ceos', 'registrar_leitura_ceos']);

  // Publicadores gravam no binding de saída da fila.
  const outputs = [];
  const context = { extraOutputs: { set: (binding, value) => outputs.push([binding.queueName, value]) }, log: () => {} };
  const reading = { temperatura_dht22: 25, umidade: 60, temperatura_bmp180: 24.5, pressao_hpa: 1013 };
  const legacy = await registered.registrar_leitura_ceos.handler({ json: async () => reading }, context);
  assert.equal(legacy.status, 202);
  const originalFetch = globalThis.fetch;
  const originalEnv = { ...process.env };
  t.after(() => { globalThis.fetch = originalFetch; process.env = originalEnv; });
  Object.assign(process.env, env);
  globalThis.fetch = async () => json({ success: true, data: { eventId: 'e2', dispatched: 1 } });
  const device = await registered.iot_device_measurements.handler({ text: async () => '{}', headers: { get: () => `Bearer ${'b'.repeat(43)}` } }, context);
  assert.equal(device.status, 202);
  assert.equal(outputs.length, 2);

  // Despacho: desabilitado por padrão e habilitado por variável.
  const logs = [];
  delete process.env.CEOS_IOT_COMMANDS_ENABLED;
  await registered.iot_command_dispatch.handler({}, { log: (m) => logs.push(m) });
  assert.equal(logs.length, 0);
  process.env.CEOS_IOT_COMMANDS_ENABLED = 'true';
  await registered.iot_command_dispatch.handler({}, { log: (m) => logs.push(m) });
  assert.match(logs[0], /"etapa":"despacho"/);
});

test('configuração do backend recusa URL inválida, HTTP remoto, credenciais e timeout fora do limite', () => {
  const bad = [
    { ...env, CEOS_BACKEND_URL: 'não é url' },
    { ...env, CEOS_BACKEND_URL: 'http://api.ceos.test' },
    { ...env, CEOS_BACKEND_URL: 'http://localhost:8081' },
    { ...env, CEOS_BACKEND_URL: 'https://user:pass@api.ceos.test' },
    { ...env, CEOS_BACKEND_URL: 'https://user@api.ceos.test' },
    { ...env, CEOS_BACKEND_URL: 'https://api.ceos.test/?a=1' },
    { ...env, CEOS_BACKEND_URL: 'https://api.ceos.test/#x' },
    { ...env, CEOS_SERVICE_KEY: undefined },
    { ...env, CEOS_SERVICE_KEY: 'curta' },
    { ...env, CEOS_BACKEND_TIMEOUT_MS: '5' },
    { ...env, CEOS_BACKEND_TIMEOUT_MS: '1.5' },
    { ...env, CEOS_BACKEND_TIMEOUT_MS: '70000' },
  ];
  for (const e of bad) assert.throws(() => backendConfiguration(e), /BACKEND_CONFIGURATION/);
  assert.equal(backendConfiguration({ ...env, CEOS_BACKEND_URL: 'http://127.0.0.1:8081', CEOS_ALLOW_LOCAL_HTTP: 'true', CEOS_BACKEND_TIMEOUT_MS: '2000' }).timeoutMs, 2000);
});

test('consumidor: ACK sem JSON e erro sem código', async () => {
  const context = { log: () => {}, triggerMetadata: {} };
  const consumer = createConsumer({ env, fetchImpl: async () => ({ ok: true, status: 200, json: async () => { throw new Error('não é json'); } }) });
  await assert.rejects(consumer(JSON.stringify(v1), context), (e) => e.code === 'INVALID_PERSISTENCE_ACK' && e.transient === true);
  const logs = [];
  const broken = createConsumer({ env, fetchImpl: async () => json({}) });
  await assert.rejects(broken({ get schemaVersion() { throw new TypeError('quebrado'); } }, { log: (m) => logs.push(m) }), TypeError);
  assert.match(logs[0], /"tipoErro":"PROCESSING_ERROR"/);
});

test('contrato v2: requestId, sensores, unidades, valores, origem e chave', () => {
  const eventId = randomUUID();
  const m = (extra = {}) => ({ sensorId: 's1', sensorTipo: 'temperatura', unidade: 'C', valor: 1, timestamp: '2026-01-01T00:00:00Z', timestampOrigin: 'collectedAt', idempotencyKey: `${eventId}:s1`, ...extra });
  const base = { schemaVersion: 2, eventId, deviceId: 'esp32', receivedAt: '2026-01-01T00:00:01.5Z', credentialVersion: 1, requestId: randomUUID(), measurements: [m()] };
  assert.equal(validateEvent(base), base);
  const cases = [
    [{ requestId: 'x' }, 'requestId'],
    [{ measurements: [{}] }, 'Sensor inválido'],
    [{ measurements: [m(), m()] }, 'Sensor inválido'],
    [{ measurements: [m({ sensorTipo: undefined })] }, 'Tipo ou unidade'],
    [{ measurements: [m({ unidade: '' })] }, 'Tipo ou unidade'],
    [{ measurements: [m({ unidade: 5 })] }, 'Tipo ou unidade'],
    [{ measurements: [m({ unidade: 'x'.repeat(25) })] }, 'Tipo ou unidade'],
    [{ measurements: [m({ valor: 'x' })] }, 'Valor ou data'],
    [{ measurements: [m({ valor: Infinity })] }, 'Valor ou data'],
    [{ measurements: [m({ timestamp: 'ontem' })] }, 'Valor ou data'],
    [{ measurements: [m({ timestampOrigin: 'x' })] }, 'Origem'],
    [{ measurements: [m({ userId: 'u' })] }, 'Origem'],
    [{ measurements: [m({ idempotencyKey: 'x' })] }, 'Chave'],
  ];
  for (const [patch, message] of cases) assert.throws(() => validateEvent({ ...base, ...patch }), (e) => e instanceof EventValidationError && e.message.includes(message), message);
});

test('decodificação: Buffer e Base64 que não é JSON', () => {
  assert.equal(parseQueueEvent(Buffer.from(JSON.stringify(v1))).eventId, v1.eventId);
  assert.throws(() => parseQueueEvent('AAAA'), /JSON ou Base64 inválido/);
});

test('normalização: deviceId inválido e padrão do ambiente', () => {
  const reading = { temperatura_dht22: 25, umidade: 60, temperatura_bmp180: 24.5, pressao_hpa: 1013 };
  assert.throws(() => normalizeWeatherReading({ ...reading, deviceId: '-ruim' }), /deviceId inválido/);
  assert.throws(() => normalizeWeatherReading({ ...reading, deviceId: 5 }), /deviceId inválido/);
  const previous = process.env.CEOS_DEVICE_ID;
  process.env.CEOS_DEVICE_ID = 'esp32-ambiente';
  assert.equal(normalizeWeatherReading(reading).deviceId, 'esp32-ambiente');
  if (previous === undefined) delete process.env.CEOS_DEVICE_ID; else process.env.CEOS_DEVICE_ID = previous;
});
