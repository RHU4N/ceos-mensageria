#include <assert.h>
#include <string>
#include <iostream>
#include "../esp32-ceos/ceos_policy.h"
#include "../esp32-ceos/ceos_event.h"

int main() {
  assert(!ceos::transportAllowed(true,true,true,false));
  assert(!ceos::transportAllowed(false,true,true,true));
  assert(!ceos::transportAllowed(false,false,true,false));
  assert(!ceos::transportAllowed(false,true,false,false));
  assert(ceos::transportAllowed(false,true,true,false));
  for (int code: {-1,408,429,500,503}) {
    assert(!ceos::pauseDelivery(code,1));
    assert(ceos::pauseDelivery(code,6));
  }
  for (int code: {400,401,403,404,409,410,422}) assert(ceos::pauseDelivery(code,1));
  assert(!ceos::pauseDelivery(202,6)); // Só 202 permite liberar o pendente no sketch.
  assert(ceos::retryDelayMs(1,0)==1000);
  assert(ceos::retryDelayMs(2,0)==2000);
  assert(ceos::retryDelayMs(250,500)<=60500);
  JsonDocument values,event;
  values["temperatura_dht22"]=24.16; values["umidade"]=60.16;
  values["temperatura_bmp180"]=25.16; values["pressao_hpa"]=1013.16;
  const char *id="00000000-0000-4000-8000-000000000001";
  const char *request="00000000-0000-4000-8000-000000000002";
  assert(ceos::measurementEvent(event,values,"device-local",id));
  assert(!event["userId"].is<const char*>());
  assert(event["measurements"].size()==4);
  assert(event["measurements"][3]["valor"].as<double>()==1013.16);
  assert(event["measurements"][3]["sensorId"]=="bmp180-pressao");
  std::string first,second; serializeJson(event,first);
  assert(ceos::measurementEvent(event,values,"device-local",id)); serializeJson(event,second);
  assert(first==second); // Reenvio não cria eventId novo nem refaz a coleta.
  assert(!ceos::measurementEvent(event,values,"device-local",id,request,""));
  assert(ceos::measurementEvent(event,values,"device-local",id,request,"local-lease"));
  assert(event["requestId"]==request); assert(event["leaseToken"]=="local-lease");
  values["umidade"]=nullptr; assert(!ceos::measurementEvent(event,values,"device-local",id));
  std::cout << "Política de transporte, retry limitado e contrato v2 do firmware: aprovados.\n";
}
