"""Demonstração pública do circuito 477515597045938177, sem credenciais/envio.

Use o diagram.json e o módulo bmp180.py do projeto original. Este arquivo não
substitui o firmware autenticado esp32-ceos nem altera o contrato IoT v2.
"""
import time
import network
import dht
import ujson
from machine import Pin, SoftI2C
from bmp180 import BMP180

wifi = network.WLAN(network.STA_IF)
wifi.active(True)
wifi.connect("Wokwi-GUEST", "")
dht22 = dht.DHT22(Pin(15))
bmp180 = BMP180(SoftI2C(sda=Pin(21), scl=Pin(22), freq=100000))
button = Pin(5, Pin.IN, Pin.PULL_UP)
last_read = time.ticks_ms()
last_wifi = last_read
last_button = last_read
previous_button = 1
print("CEOS: demonstração pública. Nenhuma credencial ou medição será enviada.")

def read_sensors():
    dht22.measure()
    values = {
        "temperatura_dht22": dht22.temperature(),
        "umidade": dht22.humidity(),
        "temperatura_bmp180": float(bmp180.temperature),
        "pressao_hpa": float(bmp180.pressure) / 100.0,
    }
    ranges = (("temperatura_dht22", -40, 80), ("umidade", 0, 100),
              ("temperatura_bmp180", -40, 85), ("pressao_hpa", 300, 1100))
    for key, minimum, maximum in ranges:
        if not minimum <= values[key] <= maximum:
            raise ValueError("Leitura fora do intervalo; nenhuma amostra substituta foi criada")
    print("Temperatura DHT22: {} °C; umidade: {} %".format(
        str(values["temperatura_dht22"]).replace(".", ","), str(values["umidade"]).replace(".", ",")))
    print("Temperatura BMP180: {} °C; pressão: {} hPa".format(
        str(values["temperatura_bmp180"]).replace(".", ","), str(values["pressao_hpa"]).replace(".", ",")))
    # Marcador de evidência: campos e números técnicos preservados, sem HTTP.
    print("CEOS_DEMO_MEDICAO " + ujson.dumps(values))

while True:
    now = time.ticks_ms()
    current = button.value()
    pressed = previous_button == 1 and current == 0 and time.ticks_diff(now, last_button) > 300
    if pressed:
        last_button = now
    if pressed or time.ticks_diff(now, last_read) >= 5000:
        last_read = now
        try:
            read_sensors()
        except (OSError, ValueError):
            print("Falha ao ler sensores. Confira as conexões; nenhum valor foi inventado.")
    if not wifi.isconnected() and time.ticks_diff(now, last_wifi) >= 10000:
        last_wifi = now
        wifi.connect("Wokwi-GUEST", "")
        print("Wi-Fi desconectado. Tentando reconectar; o modo continua sem envio.")
    previous_button = current
    time.sleep_ms(30)
