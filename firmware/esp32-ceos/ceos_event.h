#pragma once
#include <ArduinoJson.h>
#include <math.h>
#include <string.h>

namespace ceos {
inline bool measurementEvent(JsonDocument &event, const JsonDocument &values,
    const char *deviceId, const char *eventId, const char *requestId = "", const char *leaseToken = "") {
  if (!deviceId || !*deviceId || !eventId || strlen(eventId) != 36 || (!!*requestId != !!*leaseToken)) return false;
  const char *fields[] = {"temperatura_dht22", "umidade", "temperatura_bmp180", "pressao_hpa"};
  const char *sensors[] = {"dht22-temperatura", "dht22-umidade", "bmp180-temperatura", "bmp180-pressao"};
  for (int i=0;i<4;i++) if (!values[fields[i]].is<double>() || !isfinite(values[fields[i]].as<double>())) return false;
  event.clear(); event["deviceId"]=deviceId; event["eventId"]=eventId;
  if (*requestId) { event["requestId"]=requestId; event["leaseToken"]=leaseToken; }
  JsonArray list=event["measurements"].to<JsonArray>();
  for (int i=0;i<4;i++) { JsonObject measurement=list.add<JsonObject>(); measurement["sensorId"]=sensors[i]; measurement["valor"]=values[fields[i]]; }
  return true;
}
}
