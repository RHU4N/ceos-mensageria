// Convert Wokwi weather readings into CEOS measurement events.
const { randomUUID } = require('node:crypto');
const { FIELDS, DEVICE, validateEvent } = require('./eventContract');

function normalizeWeatherReading(data) {
  if (!data || typeof data !== 'object' || Array.isArray(data)) {
    throw new TypeError('O corpo JSON deve ser um objeto.');
  }

  const deviceId = data.deviceId ?? process.env.CEOS_DEVICE_ID ?? 'wokwi-esp32-001';
  if (typeof deviceId !== 'string' || !DEVICE.test(deviceId)) {
    throw new TypeError('deviceId inválido.');
  }

  const eventId = randomUUID();
  const timestamp = new Date().toISOString();
  const measurements = Object.entries(FIELDS).map(([field, [sensorId, physicalSensorId, sensorTipo, unidade]]) => {
    const valor = data[field];
    if (typeof valor !== 'number' || !Number.isFinite(valor)) {
      throw new TypeError(`Medição obrigatória e numérica inválida: ${field}`);
    }
    return {
      deviceId,
      sensorId,
      physicalSensorId,
      sensorTipo,
      valor,
      unidade,
      timestamp,
      timestampOrigin: 'receivedAt',
      idempotencyKey: `${eventId}:${sensorId}`,
    };
  });

  return validateEvent({
    eventId,
    schemaVersion: 1,
    deviceId,
    receivedAt: timestamp,
    measurements,
  });
}

module.exports = { normalizeWeatherReading };
