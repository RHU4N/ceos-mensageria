# Simulador do ESP32 (Wokwi) para o main.py v2.2, SEM alterar o firmware.
# Hardware simulado: Wi-Fi, DHT22, BMP180 e botao verde (GPIO5).
# Rede: as URLs de producao do firmware sao redirecionadas para a pilha LOCAL
# (LoginAPI + Azure Functions + Azurite); nada sai desta maquina.
import http.client, json, os, sys, time, types, binascii, threading, urllib.parse

FIRMWARE, BACKEND, FUNCAO, CONTROLE = sys.argv[1:5]

t0 = time.monotonic()
time.ticks_ms = lambda: int((time.monotonic() - t0) * 1000)
time.ticks_diff = lambda a, b: a - b
time.ticks_add = lambda a, b: a + b
time.sleep_ms = lambda ms: time.sleep(ms / 1000)
sys.modules["ubinascii"] = binascii
sys.modules["ujson"] = json

network = types.ModuleType("network")
class WLAN:
    def __init__(self, *_): self.ok = False
    def active(self, *_): return True
    def isconnected(self): return self.ok
    def connect(self, *_): self.ok = True
    def ifconfig(self): return ("10.10.0.2", "255.255.255.0", "10.10.0.1", "8.8.8.8")
    def config(self, *_): return bytes.fromhex("24dcc3a1b2c3")
network.WLAN = WLAN; network.STA_IF = 0
sys.modules["network"] = network

machine = types.ModuleType("machine")
class Pin:
    IN = 0; PULL_UP = 1
    def __init__(self, *_a, **_k): pass
    def value(self):
        # botao: o orquestrador cria o arquivo CONTROLE para "apertar" uma vez
        if os.path.exists(CONTROLE):
            os.remove(CONTROLE)
            return 0
        return 1
machine.Pin = Pin; machine.SoftI2C = lambda **_k: object()
sys.modules["machine"] = machine

dht = types.ModuleType("dht")
class DHT22:
    def __init__(self, *_): pass
    def measure(self): pass
    def temperature(self): return 24.6
    def humidity(self): return 61.3
dht.DHT22 = DHT22
sys.modules["dht"] = dht
bmp = types.ModuleType("bmp180")
class BMP180:
    def __init__(self, *_): self.temperature = 25.1; self.pressure = 101325.0
bmp.BMP180 = BMP180
sys.modules["bmp180"] = bmp
sys.modules["ntptime"] = types.SimpleNamespace(settime=lambda: None)

sys.path.insert(0, FIRMWARE)
import main as fw  # main.py v2.2 original

fw.INTERVALO_COMANDOS_MS = 2000  # acelera a consulta de comandos (10 s no Wokwi)
DESTINOS = {
    "https://loginapi-ceos.azurewebsites.net": BACKEND,
    "https://func-ceos-iot-v0kc1f.azurewebsites.net": FUNCAO,
}

def https_local(metodo, url, corpo=None, autenticado=False):
    # Mesmo contrato do https() do firmware: (status, json|None); exige credencial so com TLS verificado.
    for prod, local in DESTINOS.items():
        if url.startswith(prod):
            url = local + url[len(prod):]
            break
    else:
        raise ValueError("destino nao permitido no simulador: " + url)
    alvo = urllib.parse.urlsplit(url)
    cab = {"User-Agent": "ceos-esp32/2.2", "Accept": "application/json", "Connection": "close"}
    dados = None
    if corpo is not None:
        dados = json.dumps(corpo).encode(); cab["Content-Type"] = "application/json"
    if autenticado:
        if not fw.tls_confiavel or fw.token is None:
            raise OSError("credencial bloqueada")
        cab["Authorization"] = "Bearer " + fw.token
        cab["x-ceos-device-id"] = fw.device_id
    c = http.client.HTTPConnection(alvo.hostname, alvo.port, timeout=30)
    c.request(metodo, alvo.path + ("?" + alvo.query if alvo.query else ""), body=dados, headers=cab)
    r = c.getresponse(); bruto = r.read(); c.close()
    try:
        return r.status, json.loads(bruto) if bruto else None
    except ValueError:
        return r.status, None

fw.https = https_local
# A verificacao TLS real (raiz DigiCert, hostname, autoteste negativo) e coberta pelos testes
# TesteTlsReal contra os hosts de producao; aqui a rede local e HTTP, entao o simulador a marca como feita.
fw.tls_confiavel = True
fw.autoteste_tls = lambda: True

fw.iniciar()
