// Convert Wokwi weather readings into CEOS measurement events.
const { randomUUID } = require('node:crypto');

const FIELDS = Object.freeze({
  temperatura_dht22: ['dht22', 'temperatura', 'C'],
  umidade: ['dht22', 'umidade', '%'],
  temperatura_bmp180: ['bmp180', 'temperatura', 'C'],
  pressao_hpa: ['bmp180', 'pressao', 'hPa'],
});

function normalizeWeatherReading(data) {
  if (!data || typeof data !== 'object' || Array.isArray(data)) {
    throw new TypeError('O corpo JSON deve ser um objeto.');
  }

  const deviceId = data.deviceId ?? 'wokwi-esp32-001';
  if (typeof deviceId !== 'string' || deviceId.length < 1 || deviceId.length > 64) {
    throw new TypeError('deviceId inválido.');
  }

  const eventId = randomUUID();
  const timestamp = new Date().toISOString();
  const measurements = Object.entries(FIELDS).map(([field, [sensorId, sensorTipo, unidade]]) => {
    const valor = data[field];
    if (typeof valor !== 'number' || !Number.isFinite(valor)) {
      throw new TypeError(`Medição obrigatória e numérica inválida: ${field}`);
    }
    return {
      deviceId,
      sensorId,
      sensorTipo,
      valor,
      unidade,
      timestamp,
      idempotencyKey: `${eventId}:${field}`,
    };
  });

  return {
    eventId,
    schemaVersion: 1,
    deviceId,
    timestamp,
    measurements,
  };
}

module.exports = { normalizeWeatherReading };
