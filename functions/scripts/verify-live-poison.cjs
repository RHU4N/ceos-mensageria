// Falha de contrato controlada na fila real; sem falhas injetadas no banco.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const { randomUUID } = require('node:crypto');
const { QueueClient } = require('@azure/storage-queue');
const { normalizeWeatherReading } = require('../src/normalizeWeatherReading');
const { replay, fingerprint } = require('./poison.cjs');

async function main() {
  const evidence = JSON.parse(fs.readFileSync(process.env.CEOS_LIVE_EVIDENCE_FILE, 'utf8'));
  const queue = new QueueClient(process.env.AzureWebJobsStorage, 'ceos-iot-medicoes');
  const poison = new QueueClient(process.env.AzureWebJobsStorage, 'ceos-iot-medicoes-poison');
  const record = (nome, details = {}) => {
    const item = { nome, resultado: 'aprovado', ...details }; evidence.testes.push(item); console.log(JSON.stringify(item));
    fs.writeFileSync(process.env.CEOS_LIVE_EVIDENCE_FILE, JSON.stringify(evidence, null, 2) + '\n');
  };
  const until = async (check, label, timeout = 240000) => {
    const deadline = Date.now() + timeout; let lastReport = Date.now();
    while (Date.now() < deadline) {
      const result = await check(); if (result) return result;
      if (Date.now() - lastReport > 30000) { console.log(JSON.stringify({ etapa: label, resultado: 'aguardando runtime Azure' })); lastReport = Date.now(); }
      await new Promise((resolve) => setTimeout(resolve, 2000));
    }
    throw new Error(label);
  };
  const invalid = { schemaVersion: 999, eventId: randomUUID(), deviceId: 'wokwi-esp32-001', testeControlado: 'SCRUM-68-poison' };
  const sent = await queue.sendMessage(JSON.stringify(invalid));
  record('mensagem de teste com versao invalida enviada para verificar poison', { eventId: invalid.eventId, messageId: sent.messageId });
  const poisoned = await until(async () => {
    if (!(await poison.exists())) return false;
    const result = await poison.peekMessages({ numberOfMessages: 32 });
    return result.peekedMessageItems.find((m) => { try { return JSON.parse(m.messageText).eventId === invalid.eventId; } catch { return false; } });
  }, 'poison automatico apos limite de tentativas');
  record('host Azure encaminhou versao invalida para poison', { eventId: invalid.eventId, poisonMessageId: poisoned.messageId });
  // Limpeza limitada ao evento sintetico desta execucao, identificado por ID e hash.
  const received = (await poison.receiveMessages({ numberOfMessages: 1, visibilityTimeout: 30 })).receivedMessageItems[0];
  assert.ok(received);
  if (received.messageId !== poisoned.messageId || fingerprint(received.messageText) !== fingerprint(poisoned.messageText)) {
    await poison.updateMessage(received.messageId, received.popReceipt, received.messageText, 0);
    throw new Error('Outra mensagem apareceu na frente; nao remover nem reprocessar automaticamente.');
  }
  await poison.deleteMessage(received.messageId, received.popReceipt);
  record('somente a mensagem sintetica identificada foi removida apos verificacao');
  // Seed explícito de evento recuperável: não afirmar que este evento sofreu falha
  // de Backend em produção. As falhas temporárias são testadas no ambiente isolado.
  const recoverable = normalizeWeatherReading({ temperatura_dht22: 24.5, umidade: 61.2, temperatura_bmp180: 25.3, pressao_hpa: 1013.8 });
  const seeded = await poison.sendMessage(JSON.stringify(recoverable));
  const reviewed = (await poison.peekMessages({ numberOfMessages: 32 })).peekedMessageItems.find((m) => m.messageId === seeded.messageId);
  assert.ok(reviewed);
  await replay({ poison, main: queue, eventId: recoverable.eventId, sha256: fingerprint(reviewed.messageText), review: 'SCRUM-280-validacao-publicada-controlada' });
  await until(async () => (await queue.getProperties()).approximateMessagesCount === 0, 'replay publicado concluido');
  record('replay revisado de evento valido semeado na poison Azure', { eventId: recoverable.eventId, semeaduraControlada: true });
  fs.writeFileSync(process.env.CEOS_RECOVERED_EVENT_FILE, JSON.stringify(recoverable, null, 2));
}
main().catch((error) => { console.error('LIVE_POISON_VERIFICATION_FAILED: ' + (error.code || error.name)); process.exitCode = 1; });
