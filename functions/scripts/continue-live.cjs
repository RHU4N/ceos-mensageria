const assert = require('node:assert/strict');
const fs = require('node:fs');
const { QueueClient } = require('@azure/storage-queue');

async function main() {
  const event = JSON.parse(fs.readFileSync(process.env.CEOS_LIVE_EVENT_FILE, 'utf8'));
  const evidence = JSON.parse(fs.readFileSync(process.env.CEOS_LIVE_EVIDENCE_FILE, 'utf8'));
  const owner = JSON.parse(fs.readFileSync(process.env.CEOS_OWNER_FILE, 'utf8'));
  const base = process.env.CEOS_BACKEND_URL;
  assert.equal(base, 'https://loginapiceos.onrender.com');
  const queue = new QueueClient(process.env.AzureWebJobsStorage, 'ceos-iot-medicoes');
  const login = await fetch(base + '/auth/login', { method: 'POST', headers: { 'content-type': 'application/json', 'x-ceos-client': 'mobile' },
    body: JSON.stringify({ email: owner.email, senha: owner.senha }), signal: AbortSignal.timeout(20000) });
  assert.equal(login.status, 200); const token = (await login.json()).data.accessToken; assert.ok(token);
  const read = async () => {
    const response = await fetch(base + '/iot/measurements?deviceId=' + encodeURIComponent(event.deviceId) + '&limit=1000',
      { headers: { authorization: 'Bearer ' + token }, signal: AbortSignal.timeout(20000) });
    assert.equal(response.status, 200);
    const body = await response.json();
    const records = body.data.filter((m) => m.deviceId === event.deviceId && new Date(m.timestamp).getTime() === new Date(event.receivedAt).getTime());
    return { records, total: body.pagination.total };
  };
  const until = async (check, label) => {
    const deadline = Date.now() + 180000;
    while (Date.now() < deadline) { const result = await check(); if (result) return result; await new Promise((resolve) => setTimeout(resolve, 2000)); }
    throw new Error(label);
  };
  const record = (nome, details = {}) => {
    const item = { nome, resultado: 'aprovado', ...details }; evidence.testes.push(item); console.log(JSON.stringify(item));
    fs.writeFileSync(process.env.CEOS_LIVE_EVIDENCE_FILE, JSON.stringify(evidence, null, 2) + '\n');
  };
  const persisted = await until(async () => { const result = await read(); return result.records.length === 4 && result; }, 'Persistencia publicada nao confirmada.');
  for (const m of event.measurements) assert.ok(persisted.records.some((r) => r.sensorId === m.sensorId && r.valor === m.valor && r.unidade === m.unidade));
  await until(async () => (await queue.getProperties()).approximateMessagesCount === 0, 'Fila principal nao ficou vazia.');
  record('Queue Trigger Azure -> Backend -> consulta REST autenticada', { eventId: event.eventId, registros: 4,
    measurementIds: persisted.records.map((r) => r.id), filaPrincipalVazia: true });
  await queue.sendMessage(JSON.stringify(event));
  await until(async () => (await queue.getProperties()).approximateMessagesCount === 0, 'Reentrega nao foi concluida.');
  const after = await read(); assert.equal(after.records.length, 4);
  assert.deepEqual(after.records.map((r) => r.id).sort(), persisted.records.map((r) => r.id).sort());
  record('reenvio do mesmo evento pela Queue preserva os quatro IDs', { eventId: event.eventId, registros: 4 });
  const ack = await fetch(base + '/iot/internal/measurements', { method: 'POST', headers: { 'content-type': 'application/json',
    'x-ceos-service-key': process.env.CEOS_SERVICE_KEY }, body: JSON.stringify(event), signal: AbortSignal.timeout(20000) });
  assert.equal(ack.status, 200); const receipts = (await ack.json()).data.measurements;
  assert.deepEqual(receipts.map((r) => r.id).sort(), persisted.records.map((r) => r.id).sort());
  record('endpoint interno confirma duplicata com os mesmos recibos');
  evidence.finalCheckedAt = new Date().toISOString();
  fs.writeFileSync(process.env.CEOS_LIVE_EVIDENCE_FILE, JSON.stringify(evidence, null, 2) + '\n');
}
main().catch((error) => { console.error('LIVE_CONSUMPTION_VERIFICATION_FAILED: ' + (error.code || error.name)); process.exitCode = 1; });
