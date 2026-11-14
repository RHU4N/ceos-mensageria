const test = require('node:test');
const assert = require('node:assert/strict');
const { inspect, replay, fingerprint } = require('../scripts/poison.cjs');
const event = require('./fixtures/event-v1.json');
function setup({ failSend = false, failDelete = false } = {}) {
  const messageText = JSON.stringify(event); const calls = [];
  return { calls, messageText, poison: {
    receiveMessages: async () => ({ receivedMessageItems: [{ messageText, messageId: 'poison-id', popReceipt: 'lease' }] }),
    updateMessage: async () => calls.push('release'),
    deleteMessage: async () => { calls.push('delete'); if (failDelete) throw new Error('delete'); },
  }, main: { sendMessage: async (text) => { calls.push('send'); assert.equal(JSON.parse(text).eventId, event.eventId); if (failSend) throw new Error('send'); return { messageId: 'main-id' }; } } };
}
test('inspeção valida e diagnostica sem expor payload', () => {
  assert.equal(inspect({ messageId: 'id', messageText: '{' }).valido, false);
  const result = inspect({ messageId: 'id', messageText: JSON.stringify(event) });
  assert.equal(result.eventId, event.eventId); assert.ok(!JSON.stringify(result).includes('valor'));
});
test('replay exige revisão e publica antes de excluir', async () => {
  const state = setup();
  await assert.rejects(replay({ ...state, eventId: event.eventId })); assert.deepEqual(state.calls, []);
  await replay({ ...state, eventId: event.eventId, sha256: fingerprint(state.messageText), review: 'SCRUM-280' });
  assert.deepEqual(state.calls, ['send', 'delete']);
});
test('falha de envio preserva e libera a mensagem', async () => {
  const state = setup({ failSend: true });
  await assert.rejects(replay({ ...state, eventId: event.eventId, sha256: fingerprint(state.messageText), review: 'SCRUM-280' }));
  assert.deepEqual(state.calls, ['send', 'release']);
});
test('mensagem diferente da revisão não é publicada nem removida', async () => {
  const state = setup();
  await assert.rejects(replay({ ...state, eventId: 'outro', sha256: fingerprint(state.messageText), review: 'SCRUM-280' }));
  assert.deepEqual(state.calls, ['release']);
});
