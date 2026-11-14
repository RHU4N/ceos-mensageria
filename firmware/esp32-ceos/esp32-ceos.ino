// ESP32 Arduino: ArduinoJson 7, DHT sensor library, Adafruit BMP085 library.
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#include <Wire.h>
#include <DHT.h>
#include <Adafruit_BMP085.h>
#include <ArduinoJson.h>
#include <Preferences.h>
#include <esp_system.h>
#include <time.h>
#include "config.h"

DHT dht(15, DHT22);
Adafruit_BMP085 bmp;
Preferences nvs;
String deviceToken, pendingPayload, lastRequest, cachedMeasurements, pendingRequest;
unsigned long lastPoll = 0, lastWifi = 0, lastSend = 0, lastButton = 0;
bool previousButton = HIGH, bmpReady = false;
String uuid() {
  uint8_t b[16]; esp_fill_random(b, sizeof(b)); b[6] = (b[6] & 15) | 64; b[8] = (b[8] & 63) | 128;
  char s[37]; snprintf(s, sizeof(s), "%02x%02x%02x%02x-%02x%02x-%02x%02x-%02x%02x-%02x%02x%02x%02x%02x%02x", b[0],b[1],b[2],b[3],b[4],b[5],b[6],b[7],b[8],b[9],b[10],b[11],b[12],b[13],b[14],b[15]); return String(s);
}
int http(const String &url, const char *method, const String &body, String &response, bool legacy = false) {
  if (WiFi.status() != WL_CONNECTED || time(nullptr) < 1700000000) return -1;
  WiFiClientSecure tls; tls.setCACert(CEOS_ROOT_CA); tls.setHandshakeTimeout(5);
  HTTPClient client; client.setConnectTimeout(4000); client.setTimeout(5000); client.setFollowRedirects(HTTPC_DISABLE_FOLLOW_REDIRECTS);
  if (!client.begin(tls, url)) return -1;
  client.addHeader("Content-Type", "application/json");
  if (legacy) client.addHeader("x-functions-key", CEOS_LEGACY_FUNCTION_KEY);
  else if (deviceToken.length()) { client.addHeader("Authorization", "Bearer " + deviceToken); client.addHeader("x-ceos-device-id", CEOS_DEVICE_ID); }
  int code = String(method) == "GET" ? client.GET() : client.POST(body);
  response = code > 0 ? client.getString() : "";
  client.end(); return code;
}
bool readSensors(JsonDocument &out) {
  float t = dht.readTemperature(), h = dht.readHumidity();
  if (!bmpReady || isnan(t) || isnan(h)) return false;
  float bt = bmp.readTemperature(), p = bmp.readPressure() / 100.0;
  if (!isfinite(bt) || !isfinite(p) || p <= 0) return false;
  out["temperatura_dht22"] = t; out["umidade"] = h; out["temperatura_bmp180"] = bt; out["pressao_hpa"] = p;
  return true;
}
void stageReading(const String &requestId = "", const String &leaseToken = "") {
  JsonDocument values;
  if (requestId.length() && requestId == lastRequest && cachedMeasurements.length()) {
    // Reuse the physical reading across redelivery/reboot; no second sensor read.
    if (deserializeJson(values, cachedMeasurements)) return;
  } else {
    if (!readSensors(values)) {
      if (requestId.length()) { JsonDocument error; error["leaseToken"] = leaseToken; error["errorCode"] = "SENSOR_FAILURE"; String body, response; serializeJson(error, body); http(String(CEOS_API) + "/iot/device/commands/" + requestId + "/ack", "POST", body, response); }
      return;
    }
    if (requestId.length()) { lastRequest = requestId; serializeJson(values, cachedMeasurements); nvs.putString("lastReq", lastRequest); nvs.putString("values", cachedMeasurements); }
  }
  JsonDocument event;
  if (CEOS_LEGACY_MODE) event.set(values);
  else {
    event["deviceId"] = CEOS_DEVICE_ID; event["eventId"] = uuid();
    if (requestId.length()) { event["requestId"] = requestId; event["leaseToken"] = leaseToken; }
    const char *fields[] = {"temperatura_dht22", "umidade", "temperatura_bmp180", "pressao_hpa"};
    const char *sensors[] = {"dht22-temperatura", "dht22-umidade", "bmp180-temperatura", "bmp180-pressao"};
    JsonArray measurements = event["measurements"].to<JsonArray>();
    for (int i = 0; i < 4; i++) { JsonObject m = measurements.add<JsonObject>(); m["sensorId"] = sensors[i]; m["valor"] = values[fields[i]]; }
    // No trustworthy collection clock in legacy sketches: server labels receivedAt.
  }
  pendingRequest = requestId; serializeJson(event, pendingPayload);
  nvs.putString("pending", pendingPayload); nvs.putString("pendingReq", pendingRequest);
}
void pairDevice() {
  if (CEOS_LEGACY_MODE || deviceToken.length()) return;
  JsonDocument body; body["deviceId"] = CEOS_DEVICE_ID; body["provisioningToken"] = CEOS_PROVISIONING_TOKEN;
  String payload, response; serializeJson(body, payload);
  if (http(String(CEOS_API) + "/iot/device/pair", "POST", payload, response) == 200) {
    JsonDocument result; if (!deserializeJson(result, response)) { deviceToken = result["data"]["deviceToken"].as<String>(); nvs.putString("deviceToken", deviceToken); }
  }
}
void pollCommands() {
  String response;
  if (http(String(CEOS_API) + "/iot/device/commands", "GET", "", response) != 200) return;
  JsonDocument result; if (deserializeJson(result, response)) return;
  JsonObject command = result["data"][0]; if (command.isNull() || command["type"] != "READ_ONCE") return;
  String requestId = command["requestId"].as<String>(), leaseToken = command["leaseToken"].as<String>();
  JsonDocument ack; ack["leaseToken"] = leaseToken; String payload; serializeJson(ack, payload);
  if (http(String(CEOS_API) + "/iot/device/commands/" + requestId + "/ack", "POST", payload, response) == 200) stageReading(requestId, leaseToken);
}
void setup() {
  Serial.begin(115200); pinMode(5, INPUT_PULLUP); Wire.begin(21, 22); dht.begin(); bmpReady = bmp.begin();
  nvs.begin("ceos", false); deviceToken = nvs.getString("deviceToken", ""); pendingPayload = nvs.getString("pending", ""); pendingRequest = nvs.getString("pendingReq", ""); lastRequest = nvs.getString("lastReq", ""); cachedMeasurements = nvs.getString("values", "");
  WiFi.begin("Wokwi-GUEST", ""); configTime(0, 0, "pool.ntp.org", "time.nist.gov");
}
void loop() {
  unsigned long now = millis();
  if (WiFi.status() != WL_CONNECTED) { if (now - lastWifi > 10000) { lastWifi = now; WiFi.reconnect(); } delay(10); return; }
  if (now - lastPoll >= 10000) { lastPoll = now; pairDevice(); if (!CEOS_LEGACY_MODE && deviceToken.length() && !pendingPayload.length()) pollCommands(); }
  bool button = digitalRead(5);
  if (button == LOW && previousButton == HIGH && now - lastButton > 1000 && !pendingPayload.length()) { lastButton = now; stageReading(); }
  previousButton = button;
  if (pendingPayload.length() && now - lastSend > 3000) {
    lastSend = now; String response; int code = http(CEOS_LEGACY_MODE ? CEOS_LEGACY_URL : CEOS_INGRESS, "POST", pendingPayload, response, CEOS_LEGACY_MODE);
    if (code == 202 || code == 400 || code == 401 || code == 403 || code == 409) {
      // 202: durable delivery accepted; terminal errors require operator repair/new command.
      // After a lease conflict the cached values are reused on the next lease.
      pendingPayload = ""; pendingRequest = ""; nvs.remove("pending"); nvs.remove("pendingReq");
      Serial.printf("CEOS delivery status: %d\n", code); // Never log tokens or response bodies.
    }
  }
  delay(10);
}
