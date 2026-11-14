// Teste controlado publicado. Nao injeta falhas nem remove dados de producao.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const { QueueClient } = require('@azure/storage-queue');
const { parseQueueEvent } = require('../src/eventContract');

async function verify() {
  const base = process.env.CEOS_BACKEND_URL;
  const key = process.env.CEOS_SERVICE_KEY;
  const owner = JSON.parse(fs.readFileSync(process.env.CEOS_OWNER_FILE, 'utf8'));
  assert.equal(base, 'https://loginapiceos.onrender.com');
  assert.ok(key?.length >= 32 && process.env.CEOS_FUNCTION_KEY && process.env.AzureWebJobsStorage);
  const evidence = { checkedAt: new Date().toISOString(), ambiente: 'Azure e Backend publicados', testes: [] };
  const record = (nome, values = {}) => { const result = { nome, resultado: 'aprovado', ...values }; evidence.testes.push(result); console.log(JSON.stringify(result)); };
  const health = await fetch(base + '/iot/internal/health', { headers: { 'x-ceos-service-key': key }, signal: AbortSignal.timeout(20000) });
  assert.equal(health.status, 200); assert.equal((await health.json()).data.ready, true);
  const login = await fetch(base + '/auth/login', { method: 'POST', headers: { 'content-type': 'application/json', 'x-ceos-client': 'mobile' },
    body: JSON.stringify({ email: owner.email, senha: owner.senha }), signal: AbortSignal.timeout(20000) });
  assert.equal(login.status, 200);
  const token = (await login.json()).data.accessToken;
  assert.ok(token);
  record('readiness, indice e login REST da conta tecnica');
  const queue = new QueueClient(process.env.AzureWebJobsStorage, 'ceos-iot-medicoes');
  const initial = await queue.peekMessages({ numberOfMessages: 32 });
  evidence.mensagensIniciais = initial.peekedMessageItems.length;
  const reading = { temperatura_dht22: 24.5, umidade: 61.2, temperatura_bmp180: 25.3, pressao_hpa: 1013.8 };
  // O operador inicia este script com Consumer desabilitado, para provar a publicacao.
  const published = await fetch('https://func-ceos-iot-v0kc1f.azurewebsites.net/api/registrar-leitura', {
    method: 'POST', headers: { 'content-type': 'application/json', 'x-functions-key': process.env.CEOS_FUNCTION_KEY }, body: JSON.stringify(reading), signal: AbortSignal.timeout(30000) });
  assert.equal(published.status, 202);
  const eventId = (await published.json()).eventId;
  const peek = await queue.peekMessages({ numberOfMessages: 32 });
  const item = peek.peekedMessageItems.map((m) => ({ ...m, event: parseQueueEvent(m.messageText) })).find((m) => m.event.eventId === eventId);
  assert.ok(item, 'Evento controlado presente na fila antes de habilitar');
  const event = item.event;
  record('HTTP Function 202 e evento encontrado na Queue Storage', { eventId, medicoes: event.measurements.length });
  // Guarda somente o evento sem credenciais para uma eventual repeticao controlada.
  fs.writeFileSync(process.env.CEOS_LIVE_EVENT_FILE, JSON.stringify(event, null, 2));
  fs.writeFileSync(process.env.CEOS_LIVE_EVIDENCE_FILE, JSON.stringify(evidence, null, 2) + '\n');
  if (process.env.CEOS_LIVE_PHASE === 'publish') return;
  throw new Error('Execute a fase publish e depois continue-live.cjs apos habilitar o Consumer.');
}
verify().catch(() => { console.error('LIVE_PUBLISH_VERIFICATION_FAILED'); process.exitCode = 1; });
