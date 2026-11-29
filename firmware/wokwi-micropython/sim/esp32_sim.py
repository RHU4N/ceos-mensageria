# Simulador do ESP32 (Wokwi) para o main.py v2.2, SEM alterar o firmware.
# Hardware simulado: Wi-Fi, DHT22, BMP180 e botao verde (GPIO5).
#
# Modo local (testes, CI):   esp32_sim.py FIRMWARE BACKEND_URL FUNCAO_URL ARQUIVO_BOTAO
#   As URLs de producao do firmware sao redirecionadas para a pilha LOCAL
#   (LoginAPI + Azure Functions + Azurite); nada sai desta maquina.
#
# Modo producao (emissor virtual para demonstracao):   esp32_sim.py --producao FIRMWARE [--somente-tls]
#   Usa a rede e o TLS do PROPRIO firmware (raiz DigiCert fixada, hostname verificado, autoteste negativo)
#   contra o CEOS publicado. Nenhuma credencial fica no codigo: o deviceToken vem da associacao por codigo
#   e fica so na memoria. ENTER no terminal = botao verde. --somente-tls roda so o autoteste (somente leitura).
#   Opcional: CEOS_SIM_BOTAO=<arquivo> -> criar o arquivo tambem "aperta" o botao (uso sem terminal interativo).
#   O dispositivo se identifica no CEOS como "Emissor virtual (simulacao)", nunca como Wokwi.
import http.client, json, os, sys, time, types, binascii, threading, urllib.parse

PRODUCAO = len(sys.argv) > 1 and sys.argv[1] == "--producao"
SOMENTE_TLS = PRODUCAO and "--somente-tls" in sys.argv
if PRODUCAO:
    FIRMWARE, BACKEND, FUNCAO, CONTROLE = sys.argv[2], None, None, None
    _botao_pressionado = threading.Event()
    def _ler_enter():
        for _linha in sys.stdin:
            _botao_pressionado.set()
    threading.Thread(target=_ler_enter, daemon=True).start()
else:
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
        if PRODUCAO:  # ENTER no terminal (ou o arquivo CEOS_SIM_BOTAO) "aperta" o botao uma vez
            arquivo = os.environ.get("CEOS_SIM_BOTAO")
            if arquivo and os.path.exists(arquivo):
                os.remove(arquivo)
                return 0
            if _botao_pressionado.is_set():
                _botao_pressionado.clear()
                return 0
            return 1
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

if PRODUCAO:
    _descricao_original = fw.descricao_dispositivo
    def _descricao_simulacao():
        # Mesmo contrato e sensores do ESP32; nome e modelo deixam claro que e uma simulacao.
        d = _descricao_original()
        d["nome"] = "Emissor virtual CEOS (simulacao)"
        d["modelo"] = "Emissor virtual - firmware v2.2 em CPython (simulacao, nao e Wokwi)"
        d["fabricante"] = "CEOS (simulacao)"
        return d
    fw.descricao_dispositivo = _descricao_simulacao
    print("=" * 64)
    print("SIMULACAO - EMISSOR VIRTUAL (nao e o Wokwi) -> CEOS PUBLICADO")
    print("Hardware simulado; firmware main.py v2.2 real executado em CPython.")
    print("TLS: raiz fixada + hostname, com autoteste negativo. Sem modo sem verificacao.")
    print("Sensores simulados: DHT22 24,6 C / 61,3 %; BMP180 25,1 C / 1013,25 hPa.")
    print("ENTER = botao verde. Ctrl+C encerra.")
    print("=" * 64)
    if SOMENTE_TLS:
        fw.iniciar_hardware()
        ok = fw.autoteste_tls()
        print("AUTOTESTE TLS:", "APROVADO" if ok else "REPROVADO")
        sys.exit(0 if ok else 1)
    fw.iniciar()
    sys.exit(0)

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
