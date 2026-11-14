const test = require('node:test');
const assert = require('node:assert/strict');
const { normalizeWeatherReading } = require('../src/normalizeWeatherReading');

const valid = {
  temperatura_dht22: 24.5,
  umidade: 61.2,
  temperatura_bmp180: 25.3,
  pressao_hpa: 1013.8,
};

test('normaliza as quatro medições da POC Wokwi', () => {
  const event = normalizeWeatherReading(valid);
  assert.equal(event.deviceId, 'wokwi-esp32-001');
  assert.equal(event.measurements.length, 4);
  assert.deepEqual(event.measurements.map((x) => x.sensorTipo), ['temperatura', 'umidade', 'temperatura', 'pressao']);
  assert.deepEqual(event.measurements.map((x) => x.unidade), ['C', '%', 'C', 'hPa']);
  assert.ok(event.measurements.every(x => x.idempotencyKey.startsWith(event.eventId)));
});

test('aceita deviceId da origem', () => {
  assert.equal(normalizeWeatherReading({...valid, deviceId: 'ESP32-02'}).deviceId, 'ESP32-02');
});

test('rejeita valor ausente', () => {
  assert.throws(() => normalizeWeatherReading({...valid, umidade: undefined}), /umidade/);
});

test('rejeita Infinity e NaN', () => {
  assert.throws(() => normalizeWeatherReading({...valid, pressao_hpa: Infinity}), /pressao_hpa/);
  assert.throws(() => normalizeWeatherReading({...valid, umidade: NaN}), /umidade/);
});

test('rejeita objeto que não é medição', () => {
  assert.throws(() => normalizeWeatherReading(null), /JSON/);
  assert.throws(() => normalizeWeatherReading([]), /JSON/);
});
