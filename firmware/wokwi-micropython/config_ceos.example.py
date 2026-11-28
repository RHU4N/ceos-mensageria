# OPCIONAL desde a v2.2: sem este arquivo o firmware usa a associacao por codigo (recomendado).
# Somente para o modo legado: copie para config_ceos.py com o id gerado no cadastro manual.
# DEVICE_ID nao e segredo; NUNCA coloque tokens aqui.
DEVICE_ID = "<id gerado no cadastro do dispositivo>"

# SOMENTE na ESP32 fisica (arquivo gravado na placa; nunca publique nem versione com valores reais):
# WIFI_SSID = "<nome da rede>"
# WIFI_SENHA = "<senha da rede>"

# SOMENTE no simulador Wokwi: o ESP32 emulado nao conclui a verificacao da cadeia TLS do Azure.
# Com True (e rede Wokwi-GUEST) o HTTPS e aberto SEM verificar certificado e o Serial avisa.
# Em hardware real deixe False ou apague a linha. (DEVICE_ID com o texto de exemplo acima e ignorado.)
SIMULADOR_TLS_SEM_VERIFICACAO = False
