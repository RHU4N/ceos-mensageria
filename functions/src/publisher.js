'use strict';
const { normalizeWeatherReading } = require('./normalizeWeatherReading');

function createPublisher(publish) {
  return async (request, context) => {
    let reading;
    try { reading = await request.json(); }
    catch { return { status: 400, jsonBody: { success: false, error: 'JSON inválido.' } }; }
    let event;
    try { event = normalizeWeatherReading(reading); }
    catch (error) { return { status: 400, jsonBody: { success: false, error: error.message } }; }
    try {
      await publish(event, context);
      context.log(JSON.stringify({ eventId: event.eventId, deviceId: event.deviceId, etapa: 'publicacao', resultado: 'aceito' }));
      return { status: 202, jsonBody: { success: true, status: 'queued', eventId: event.eventId, quantity: 4 } };
    } catch {
      context.log(JSON.stringify({ eventId: event.eventId, deviceId: event.deviceId, etapa: 'publicacao', resultado: 'falha', tipoErro: 'QUEUE_PUBLICATION' }));
      return { status: 503, jsonBody: { success: false, error: 'Não foi possível publicar a leitura.' } };
    }
  };
}
module.exports = { createPublisher };
