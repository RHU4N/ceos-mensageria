// ESP32 CEOS: circuito confirmado no Wokwi 477515597045938177.
// O modo público lê sensores; transporte autenticado exige ambiente privado.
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
#include "ceos_policy.h"
#include "ceos_event.h"

DHT dht(15, DHT22);
Adafruit_BMP085 bmp;
Preferences nvs;
String deviceToken, pendingPayload, pendingRequest, cachedReading, serialCommand;
uint32_t lastWifi=0, lastPoll=0, lastPeriodic=0, lastButton=0, lastSend=0, retryDelay=0;
uint8_t attempts=0, pairAttempts=0;
bool bmpReady=false, previousButton=HIGH, wasConnected=false, pendingPaused=false;
bool credentialsRejected=false, pairingPaused=false, configuredIdentity=true;
const uint8_t maxAttempts=ceos::MAX_ATTEMPTS;

// HTTPClient decodifica respostas chunked; o coletor limita o corpo em memória.
class BoundedResponse : public Stream {
 public:
  String body;
  bool overflow=false;
  size_t write(uint8_t value) override { return write(&value,1); }
  size_t write(const uint8_t *data,size_t size) override {
    if(size>16384-body.length()) { overflow=true; return 0; }
    if(!body.concat(reinterpret_cast<const char *>(data),size)) { overflow=true; return 0; }
    return size;
  }
  int available() override { return 0; }
  int read() override { return -1; }
  int peek() override { return -1; }
  void flush() override {}
};

String uuid() {
  uint8_t b[16]; esp_fill_random(b,sizeof(b)); b[6]=(b[6]&15)|64; b[8]=(b[8]&63)|128;
  char s[37]; snprintf(s,sizeof(s),"%02x%02x%02x%02x-%02x%02x-%02x%02x-%02x%02x-%02x%02x%02x%02x%02x%02x",b[0],b[1],b[2],b[3],b[4],b[5],b[6],b[7],b[8],b[9],b[10],b[11],b[12],b[13],b[14],b[15]); return String(s);
}
String decimal(float value) { String s(value,2); s.replace('.',','); return s; }
bool privateTransport() {
  // O gateway público Wokwi usa 10.10.0.2. Nunca enviar tokens por ele.
  return ceos::transportAllowed(CEOS_DEMO_MODE,CEOS_PRIVATE_TRANSPORT,configuredIdentity,WiFi.localIP()==IPAddress(10,10,0,2));
}
int http(const String &url,const char *method,const String &body,String &response,bool legacy=false,bool pairing=false) {
  response="";
  if (!privateTransport() || WiFi.status()!=WL_CONNECTED || time(nullptr)<1700000000 || !url.startsWith("https://")) return -1;
  WiFiClientSecure tls; tls.setCACert(CEOS_ROOT_CA); tls.setHandshakeTimeout(5);
  HTTPClient client; client.setConnectTimeout(4000); client.setTimeout(5000); client.setFollowRedirects(HTTPC_DISABLE_FOLLOW_REDIRECTS);
  if (!client.begin(tls,url)) return -1;
  client.addHeader("Content-Type","application/json");
  if (legacy) client.addHeader("x-functions-key",CEOS_LEGACY_FUNCTION_KEY);
  else if (!pairing && deviceToken.length()) { client.addHeader("Authorization","Bearer "+deviceToken); client.addHeader("x-ceos-device-id",CEOS_DEVICE_ID); }
  int code=String(method)=="GET"?client.GET():client.POST(body);
  if (code>0 && client.getSize()<=16384) {
    BoundedResponse received;
    if(client.writeToStream(&received)>=0 && !received.overflow) response=received.body;
  }
  client.end(); return code;
}
bool readSensors(JsonDocument &out) {
  const float t=dht.readTemperature(),h=dht.readHumidity();
  if (!bmpReady) { Serial.println("Falha: BMP180 indisponível; coleta interrompida."); return false; }
  if (!isfinite(t) || !isfinite(h) || t< -40 || t>80 || h<0 || h>100) { Serial.println("Falha: DHT22 indisponível ou leitura fora do intervalo."); return false; }
  const float bt=bmp.readTemperature(),p=bmp.readPressure()/100.0f;
  if (!isfinite(bt) || !isfinite(p) || bt< -40 || bt>85 || p<300 || p>1100) { Serial.println("Falha: BMP180 indisponível ou leitura fora do intervalo."); return false; }
  out["temperatura_dht22"]=t; out["umidade"]=h; out["temperatura_bmp180"]=bt; out["pressao_hpa"]=p;
  Serial.println("Temperatura DHT22: "+decimal(t)+" °C; umidade: "+decimal(h)+" %");
  Serial.println("Temperatura BMP180: "+decimal(bt)+" °C; pressão: "+decimal(p)+" hPa");
  return true;
}
void acknowledge(const String &requestId,const String &lease,const char *errorCode=nullptr) {
  JsonDocument ack; ack["leaseToken"]=lease; if(errorCode) ack["errorCode"]=errorCode;
  String body,response; serializeJson(ack,body); http(String(CEOS_API)+"/iot/device/commands/"+requestId+"/ack","POST",body,response);
}
void stageReading(const String &requestId="",const String &leaseToken="") {
  if (pendingPayload.length()) return; // Nunca sobrescrever um evento ainda não confirmado.
  JsonDocument values,cache;
  bool reused=false; String eventId;
  if (requestId.length() && !deserializeJson(cache,cachedReading) && cache["requestId"].as<String>()==requestId) {
    values.set(cache["values"]); eventId=cache["eventId"].as<String>(); reused=eventId.length()==36;
  }
  if (!reused) {
    if (!readSensors(values)) { if(requestId.length()) acknowledge(requestId,leaseToken,"SENSOR_FAILURE"); return; }
    eventId=uuid();
    if(requestId.length()) { cache.clear(); cache["requestId"]=requestId; cache["eventId"]=eventId; cache["values"]=values; serializeJson(cache,cachedReading); nvs.putString("cache",cachedReading); }
  } else Serial.println("Comando repetido: reutilizando a coleta e o identificador do evento.");
  if(CEOS_DEMO_MODE) { Serial.println("Demonstração: sensores lidos; nenhum dado enviado."); Serial.print("CEOS_DEMO_MEDICAO "); serializeJson(values,Serial); Serial.println(); return; }
  JsonDocument event;
  if(CEOS_LEGACY_MODE) event.set(values);
  else {
    if(!ceos::measurementEvent(event,values,CEOS_DEVICE_ID,eventId.c_str(),requestId.c_str(),leaseToken.c_str())) { Serial.println("Evento inválido: coleta e correlação foram preservadas para diagnóstico."); return; }
    // Horário de coleta omitido: o servidor identifica receivedAt; não inventar UTC.
  }
  pendingRequest=requestId; serializeJson(event,pendingPayload); nvs.putString("pending",pendingPayload); nvs.putString("pendingReq",pendingRequest);
  attempts=0; pendingPaused=false; retryDelay=0; nvs.putUChar("attempts",0); nvs.putBool("paused",false);
  Serial.println("Evento preparado. O mesmo corpo será preservado em todas as tentativas.");
}
void pairDevice() {
  if(CEOS_LEGACY_MODE || pairingPaused || !privateTransport() || (deviceToken.length()&&!credentialsRejected)) return;
  String token=CEOS_PROVISIONING_TOKEN;
  if(token.length()<32 || token.startsWith("REPLACE")) return;
  JsonDocument body; body["deviceId"]=CEOS_DEVICE_ID; body["provisioningToken"]=token;
  String payload,response; serializeJson(body,payload); const int code=http(String(CEOS_API)+"/iot/device/pair","POST",payload,response,false,true);
  pairAttempts++;
  if(code==200) {
    JsonDocument result;
    if(!deserializeJson(result,response) && result["success"]==true) {
      String next=result["data"]["deviceToken"].as<String>();
      if(next.length()>=32 && next.length()<=256) { deviceToken=next; nvs.putString("deviceToken",deviceToken); credentialsRejected=false; pairAttempts=0; Serial.println("Pareamento concluído. Credencial guardada localmente; não será exibida."); return; }
    }
  }
  if(code==400 || code==401 || code==403 || code==404 || pairAttempts>=maxAttempts) { pairingPaused=true; Serial.println("Pareamento pausado. Gere um token novo e revise a configuração privada."); }
  else Serial.println("Pareamento não confirmado; nova tentativa limitada no próximo ciclo.");
}
void pollCommands() {
  if(!privateTransport() || credentialsRejected || !deviceToken.length() || pendingPayload.length()) return;
  String response; const int code=http(String(CEOS_API)+"/iot/device/commands","GET","",response);
  if(code==401 || code==403) { credentialsRejected=true; Serial.println("Credencial recusada. É necessário novo pareamento autorizado."); return; }
  if(code!=200) return;
  JsonDocument result; if(deserializeJson(result,response) || result["success"]!=true) { Serial.println("Resposta de comandos inválida."); return; }
  JsonObject command=result["data"][0]; if(command.isNull() || command["type"]!="READ_ONCE") return;
  const String requestId=command["requestId"].as<String>(),lease=command["leaseToken"].as<String>();
  if(requestId.length()!=36 || lease.length()<16) { Serial.println("Comando inválido: correlação ausente."); return; }
  JsonDocument ack; ack["leaseToken"]=lease; String body; serializeJson(ack,body);
  if(http(String(CEOS_API)+"/iot/device/commands/"+requestId+"/ack","POST",body,response)==200) { Serial.println("Solicitação recebida. Realizando medição."); stageReading(requestId,lease); }
}
void sendPending(uint32_t now) {
  if(!pendingPayload.length() || pendingPaused || credentialsRejected || !privateTransport() || (!CEOS_LEGACY_MODE&&!deviceToken.length()) || time(nullptr)<1700000000) return;
  if(uint32_t(now-lastSend)<retryDelay) return;
  lastSend=now; attempts++; nvs.putUChar("attempts",attempts);
  String response; const int code=http(CEOS_LEGACY_MODE?CEOS_LEGACY_URL:CEOS_INGRESS,"POST",pendingPayload,response,CEOS_LEGACY_MODE);
  if(code==202) {
    // Recebimento para processamento não prova persistência no MongoDB.
    pendingPayload=""; pendingRequest=""; nvs.remove("pending"); nvs.remove("pendingReq"); nvs.putUChar("attempts",0);
    Serial.println("Evento recebido para processamento (HTTP 202). Confirme o resultado no painel CEOS."); return;
  }
  if(ceos::authenticationRejected(code)) credentialsRejected=true;
  if(ceos::pauseDelivery(code,attempts)) {
    pendingPaused=true; nvs.putBool("paused",true);
    Serial.printf("Envio pausado (HTTP %d). Evento preservado. Revise o dispositivo; comando local tentar permite nova tentativa.\n",code); return;
  }
  retryDelay=ceos::retryDelayMs(attempts,esp_random());
  Serial.printf("Envio não confirmado (HTTP %d). Nova tentativa em %lu ms, com o mesmo evento.\n",code,(unsigned long)retryDelay);
}
void readLocalCommand() {
  while(Serial.available()) { const char c=Serial.read(); if(c=='\r') continue; if(c=='\n') {
    if(serialCommand=="tentar" && pendingPayload.length() && !credentialsRejected) { attempts=0; retryDelay=0; pendingPaused=false; nvs.putUChar("attempts",0); nvs.putBool("paused",false); Serial.println("Nova tentativa manual habilitada; evento original preservado."); }
    else if(serialCommand=="estado") Serial.println(pendingPayload.length()?"Há um evento local pendente de confirmação.":"Nenhum evento local pendente.");
    else Serial.println("Comandos locais disponíveis: estado e tentar. Não envie credenciais pelo monitor público.");
    serialCommand="";
  } else if(serialCommand.length()<24) serialCommand+=c; else serialCommand=""; }
}
void setup() {
  Serial.begin(115200); pinMode(5,INPUT_PULLUP); Wire.begin(21,22); dht.begin(); bmpReady=bmp.begin();
  if(!CEOS_DEMO_MODE) {
    nvs.begin("ceos",false); deviceToken=nvs.getString("deviceToken",""); pendingPayload=nvs.getString("pending",""); pendingRequest=nvs.getString("pendingReq",""); cachedReading=nvs.getString("cache","");
    attempts=nvs.getUChar("attempts",0); pendingPaused=nvs.getBool("paused",false)||attempts>=maxAttempts;
    String storedId=nvs.getString("deviceId","");
    if(storedId.length() && storedId!=CEOS_DEVICE_ID) { configuredIdentity=false; Serial.println("Identidade diferente da memória local. Reprovisione de forma privada; os dados existentes foram preservados."); }
    else if(!storedId.length()) nvs.putString("deviceId",CEOS_DEVICE_ID);
  }
  Serial.println(CEOS_DEMO_MODE?"CEOS: demonstração pública, sem pareamento nem envio autenticado.":"CEOS: transporte autenticado exige configuração e gateway privados.");
  Serial.println(bmpReady?"BMP180 encontrado no barramento I2C.":"BMP180 não encontrado; nenhuma leitura será inventada.");
  WiFi.begin("Wokwi-GUEST","",6); configTime(0,0,"pool.ntp.org","time.nist.gov");
}
void loop() {
  const uint32_t now=millis(); readLocalCommand();
  const bool connected=WiFi.status()==WL_CONNECTED;
  if(connected!=wasConnected) { Serial.println(connected?"Wi-Fi conectado.":"Wi-Fi desconectado. Aguardando reconexão."); wasConnected=connected; }
  if(!connected) { if(uint32_t(now-lastWifi)>=10000) { lastWifi=now; WiFi.reconnect(); } delay(10); return; }
  if(uint32_t(now-lastPoll)>=10000) { lastPoll=now; pairDevice(); if(!CEOS_LEGACY_MODE) pollCommands(); }
  const bool button=digitalRead(5);
  if(button==LOW && previousButton==HIGH && uint32_t(now-lastButton)>300 && !pendingPayload.length()) { lastButton=now; stageReading(); }
  previousButton=button;
  const uint32_t period=CEOS_DEMO_MODE?5000:CEOS_PERIOD_MS;
  if(period && uint32_t(now-lastPeriodic)>=period && !pendingPayload.length() && (CEOS_DEMO_MODE || privateTransport())) { lastPeriodic=now; stageReading(); }
  sendPending(now); delay(10);
}
