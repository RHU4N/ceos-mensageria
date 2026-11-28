# CEOS - Estacao meteorologica Wokwi (ESP32 + DHT22 + BMP180) - firmware v2.2 (MicroPython)
#
# Base: main.py do projeto Wokwi 480648856075158529 (fluxo v2 com pareamento em execucao).
# Mudancas desta versao:
#   1) HTTPS com verificacao de certificado e de hostname (raiz publica DigiCert Global Root G2).
#      Falha fechada: se a verificacao nao estiver comprovadamente ativa, NADA com credencial e enviado.
#      Autoteste no boot: um handshake com uma raiz ERRADA precisa falhar; se passar, a verificacao nao
#      esta ativa neste firmware e o pareamento e bloqueado.
#   2) READ_ONCE: consulta comandos a cada 10 s, confirma (ACK) e envia as 4 medicoes com requestId/leaseToken.
#      Reentrega do mesmo requestId reutiliza os mesmos valores e o mesmo eventId (sem duplicar medicoes).
#   3) Retry limitado (6 tentativas) com o mesmo eventId; depois pausa ate o botao ser pressionado.
#   4) v2.2: associacao por CODIGO TEMPORARIO. O ESP32 exibe um codigo (ex.: K7P4-QX9M) no Serial;
#      o usuario digita o codigo em CEOS > Meu IoT > Adicionar dispositivo. Ninguem copia tokens.
#   5) Modo simulador (opcional, desligado por padrao): SIMULADOR_TLS_SEM_VERIFICACAO = True em config_ceos.py
#      + rede Wokwi-GUEST abre HTTPS sem verificar certificado e avisa no Serial. Motivo: o ESP32 emulado do
#      Wokwi nao conclui a verificacao da cadeia Azure (ver README). Em hardware real fica sempre desligado.
#
# Credenciais: o deviceToken e entregue pela API apos a confirmacao do codigo e fica SOMENTE na RAM.
# Modo legado (desenvolvimento): com DEVICE_ID real em config_ceos.py, o token de pareamento e digitado no Serial.
# Nunca grave token, deviceToken ou Function Key em main.py, config_ceos.py ou diagram.json (projeto publico).
# Circuito preservado: DHT22 GPIO15, BMP180 SDA21/SCL22, botao verde GPIO5.

print("CEOS: main.py v2.2 iniciado")

import network
import time
import os
import gc
import socket
import ubinascii
import ujson
import dht

try:
    import ssl
except ImportError:
    import ussl as ssl

from machine import Pin, SoftI2C
from bmp180 import BMP180
try:
    import config_ceos as _config   # opcional: modo legado e/ou modo de simulador
except ImportError:
    _config = None
DEVICE_ID_LEGADO = getattr(_config, "DEVICE_ID", None)
if not isinstance(DEVICE_ID_LEGADO, str) or not DEVICE_ID_LEGADO or DEVICE_ID_LEGADO.startswith("<"):
    DEVICE_ID_LEGADO = None
# Somente para o simulador Wokwi (o ESP32 emulado nao conclui a verificacao da cadeia Azure, ver README).
# Exige o valor literal True em config_ceos.py E a rede "Wokwi-GUEST"; em qualquer outra rede e ignorado.
SIMULADOR_TLS_SEM_VERIFICACAO = getattr(_config, "SIMULADOR_TLS_SEM_VERIFICACAO", False) is True
REDE_SIMULADOR = "Wokwi-GUEST"

# ==========================================
# CONFIGURACOES
# ==========================================

# Wokwi: rede aberta "Wokwi-GUEST". ESP32 fisica: WIFI_SSID/WIFI_SENHA em config_ceos.py (somente na placa).
WIFI_SSID = getattr(_config, "WIFI_SSID", None) or "Wokwi-GUEST"
WIFI_SENHA = getattr(_config, "WIFI_SENHA", None) or ""
API_CEOS = "https://loginapi-ceos.azurewebsites.net"
API_IOT = "https://func-ceos-iot-v0kc1f.azurewebsites.net/api/iot/measurements"

INTERVALO_COMANDOS_MS = 10000
INTERVALO_RETRY_MS = 3500
MAX_TENTATIVAS = 6
LIMITE_RESPOSTA = 16384
MAX_CODIGOS = 3          # codigos gerados por boot antes de desistir
MAX_FALHAS_REDE_CODIGO = 5   # falhas de rede (sem resposta HTTP) ao pedir o codigo

SENSORES = [
    {"sensorId": "dht22-temperatura", "nome": "Temperatura DHT22", "tipo": "temperatura", "unidade": "C"},
    {"sensorId": "dht22-umidade", "nome": "Umidade DHT22", "tipo": "umidade", "unidade": "%"},
    {"sensorId": "bmp180-temperatura", "nome": "Temperatura BMP180", "tipo": "temperatura", "unidade": "C"},
    {"sensorId": "bmp180-pressao", "nome": "Pressao BMP180", "tipo": "pressao", "unidade": "hPa"},
]

# Ancora publica (nao e segredo): DigiCert Global Root G2, SHA-256
# CB3CCBB76031E5E0138F8DD39A23F9DE47FFC35E43C1144CEA27D46A5AB1CB5F, valida ate 2038-01-15.
# Os dois hosts (*.azurewebsites.net) enviam folha + intermediario + "Microsoft TLS RSA Root G2" assinado por ela.
RAIZ_CA_B64 = "MIIDjjCCAnagAwIBAgIQAzrx5qcRqaC7KGSxHQn65TANBgkqhkiG9w0BAQsFADBhMQswCQYDVQQGEwJVUzEVMBMGA1UEChMMRGlnaUNlcnQgSW5jMRkwFwYDVQQLExB3d3cuZGlnaWNlcnQuY29tMSAwHgYDVQQDExdEaWdpQ2VydCBHbG9iYWwgUm9vdCBHMjAeFw0xMzA4MDExMjAwMDBaFw0zODAxMTUxMjAwMDBaMGExCzAJBgNVBAYTAlVTMRUwEwYDVQQKEwxEaWdpQ2VydCBJbmMxGTAXBgNVBAsTEHd3dy5kaWdpY2VydC5jb20xIDAeBgNVBAMTF0RpZ2lDZXJ0IEdsb2JhbCBSb290IEcyMIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAuzfNNNx7a8myaJCtSnX/RrohCgiN9RlUyfuI2/Ou8jqJkTx65qsGGmvPrC3oXgkkRLpimn7Wo6h+4FR1IAWsULecYxpsMNzaHxmx1x7e/dfgy5SDN67sH0NO3Xss0r0upS/kqbitOtSZpLYl6ZtrAGCSYP9PIUkY92eQq2EGnI/yuum06ZIya7XzV+hdG82MHauVBJVJ8zUtluNJbd134/tJS7SsVQepj5WztCO7TG1F8PapspUwtP1MVYwnSlcUfIKdzXOS0xZKBgyMUNGPHgm+F6HmIcr9g+UQvIOlCsRnKPZzFBQ9RnbDhxSJITRNrw9FDKZJobq7nMWxM4MphQIDAQABo0IwQDAPBgNVHRMBAf8EBTADAQH/MA4GA1UdDwEB/wQEAwIBhjAdBgNVHQ4EFgQUTiJUIBiV5uNu5g/6+rkS7QYXjzkwDQYJKoZIhvcNAQELBQADggEBAGBnKJRvDkhj6zHd6mcY1Yl9PMWLSn/pvtsrF9+wX3N3KjITOYFnQoQj8kVnNeyIv/iPsGEMNKSuIEyExtv4NeF22d+mQrvHRAiGfzZ0JFrabA0UWTW98kndth/Jsw1HKj2ZL7tcu7XUIOGZX1NGFdtom/DzMNU+MeKNhJ7jitralj41E6Vf8PlwUHBHQRFXGU7Aj64GxJUTFy8bJZ918rGOmaFvE7FBcf6IKshPECBV1/MUReXgRPTqh5Uykw7+U0b6LJ3/iyK5S9kJRaTepLiaWN0bfVKfjllDiIGknibVb63dDcY3fe0Dkhvld1927jyNxF1WW6LZZm6zNTflMrY="

# Raiz publica NAO relacionada (ISRG Root X1), usada apenas no autoteste negativo.
CA_ERRADA_B64 = "MIIFazCCA1OgAwIBAgIRAIIQz7DSQONZRGPgu2OCiwAwDQYJKoZIhvcNAQELBQAwTzELMAkGA1UEBhMCVVMxKTAnBgNVBAoTIEludGVybmV0IFNlY3VyaXR5IFJlc2VhcmNoIEdyb3VwMRUwEwYDVQQDEwxJU1JHIFJvb3QgWDEwHhcNMTUwNjA0MTEwNDM4WhcNMzUwNjA0MTEwNDM4WjBPMQswCQYDVQQGEwJVUzEpMCcGA1UEChMgSW50ZXJuZXQgU2VjdXJpdHkgUmVzZWFyY2ggR3JvdXAxFTATBgNVBAMTDElTUkcgUm9vdCBYMTCCAiIwDQYJKoZIhvcNAQEBBQADggIPADCCAgoCggIBAK3oJHP0FDfzm54rVygch77ct984kIxuPOZXoHj3dcKi/vVqbvYATyjb3miGbESTtrFj/RQSa78f0uoxmyF+0TM8ukj13Xnfs7j/EvEhmkvBioZxaUpmZmyPfjxwv60pIgbz5MDmgK7iS4+3mX6UA5/TR5d8mUgjU+g4rk8Kb4Mu0UlXjIB0ttov0DiNewNwIRt18jA8+o+u3dpjq+sWT8KOEUt+zwvo/7V3LvSye0rgTBIlDHCNAymg4VMk7BPZ7hm/ELNKjD+Jo2FR3qyHB5T0Y3HsLuJvW5iB4YlcNHlsdu87kGJ55tukmi8mxdAQ4Q7e2RCOFvu396j3x+UCB5iPNgiV5+I3lg02dZ77DnKxHZu8A/lJBdiB3QW0KtZB6awBdpUKD9jf1b0SHzUvKBds0pjBqAlkd25HN7rOrFleaJ1/ctaJxQZBKT5ZPt0m9STJEadao0xAH0ahmbWnOlFuhjuefXKnEgV4We0+UXgVCwOPjdAvBbI+e0ocS3MFEvzG6uBQE3xDk3SzynTnjh8BCNAw1FtxNrQHusEwMFxIt4I7mKZ9YIqioymCzLq9gwQbooMDQaHWBfEbwrbwqHyGO0aoSCqI3Haadr8faqU9GY/rOPNk3sgrDQoo//fb4hVC1CLQJ13hef4Y53CIrU7m2Ys6xt0nUW7/vGT1M0NPAgMBAAGjQjBAMA4GA1UdDwEB/wQEAwIBBjAPBgNVHRMBAf8EBTADAQH/MB0GA1UdDgQWBBR5tFnme7bl5AFzgAiIyBpY9umbbjANBgkqhkiG9w0BAQsFAAOCAgEAVR9YqbyyqFDQDLHYGmkgJykIrGF1XIpu+ILlaS/V9lZLubhzEFnTIZd+50xx+7LSYK05qAvqFyFWhfFQDlnrzuBZ6brJFe+GnY+EgPbk6ZGQ3BebYhtF8GaV0nxvwuo77x/Py9auJ/GpsMiu/X1+mvoiBOv/2X/qkSsisRcOj/KKNFtY2PwByVS5uCbMiogziUwthDyC3+6WVwW6LLv3xLfHTjuCvjHIInNzktHCgKQ5ORAzI4JMPJ+GslWYHb4phowim57iaztXOoJwTdwJx4nLCgdNbOhdjsnvzqvHu7UrTkXWStAmzOVyyghqpZXjFaH3pO3JLF+l+/+sKAIuvtd7u+Nxe5AW0wdeRlN8NwdCjNPElpzVmbUq4JUagEiuTDkHzsxHpFKVK7q4+63SM1N95R1NbdWhscdCb+ZAJzVcoyi3B43njTOQ5yOf+1CceWxG1bQVs5ZufpsMljq4Ui0/1lvh+wjChP4kqKOJ2qxq4RgqsahDYVvTH9w7jXbyLeiNdd8XM2w9U/t7y0Ff/9yi0GE44Za4rF2LN9d11TPAmRGunUHBcnWEvgJBQl9nJEiU0Zsnvgc/ubhPgXRR4Xq37Z0j4r7g1SgEEzwxA57demyPxgcYxn/eR44/KJ4EBs+lVDR3veyJm+kXQ99b21/+jh5Xos1AnX5iItreGCc="

RAIZ_CA = ubinascii.a2b_base64(RAIZ_CA_B64)

# ==========================================
# ESTADO (somente RAM)
# ==========================================

token = None          # deviceToken: nunca impresso, nunca gravado
device_id = None      # recebido na associacao (nao e segredo)
tls_confiavel = False  # libera o uso de credenciais (TLS verificado, ou modo simulador aceito)
tls_sem_verificacao = False  # True somente no modo simulador aceito em autoteste_tls()
pendente = None       # evento aguardando 202 (mesmo eventId em todos os retries)
tentativas = 0
pausado = False
pedido_cache = None   # {"requestId", "eventId", "measurements"} do ultimo READ_ONCE
ultimo_sensor = None

wifi = None
sensor_dht = None
sensor_bmp = None
botao = None


def iniciar_hardware():
    global wifi, sensor_dht, sensor_bmp, botao
    wifi = network.WLAN(network.STA_IF)
    wifi.active(True)
    sensor_dht = dht.DHT22(Pin(15))
    i2c = SoftI2C(sda=Pin(21), scl=Pin(22), freq=100000)
    sensor_bmp = BMP180(i2c)
    botao = Pin(5, Pin.IN, Pin.PULL_UP)


# ==========================================
# WI-FI E HORARIO
# ==========================================

def conectar_wifi():
    if wifi.isconnected():
        return True
    print("Conectando ao Wi-Fi...")
    wifi.connect(WIFI_SSID, WIFI_SENHA)
    inicio = time.ticks_ms()
    while not wifi.isconnected():
        if time.ticks_diff(time.ticks_ms(), inicio) > 30000:
            print("Wi-Fi indisponivel.")
            return False
        time.sleep_ms(250)
    print("Wi-Fi conectado!")
    print("IP:", wifi.ifconfig()[0])
    return True


def sincronizar_horario():
    # A validade do certificado depende do relogio. Sem NTP o handshake pode falhar (falha fechada).
    try:
        import ntptime
        ntptime.settime()
        print("Horario sincronizado (NTP).")
        return True
    except Exception as erro:
        print("NTP indisponivel:", repr(erro))
        return False


# ==========================================
# TLS COM VERIFICACAO
# ==========================================

def _abrir_tls(sock, host, cadata):
    if hasattr(ssl, "SSLContext") and hasattr(ssl, "PROTOCOL_TLS_CLIENT") and hasattr(ssl, "CERT_REQUIRED"):
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        ctx.verify_mode = ssl.CERT_REQUIRED
        ctx.load_verify_locations(cadata=cadata)
        return ctx.wrap_socket(sock, server_hostname=host)
    if hasattr(ssl, "wrap_socket") and hasattr(ssl, "CERT_REQUIRED"):
        return ssl.wrap_socket(sock, server_hostname=host, cert_reqs=ssl.CERT_REQUIRED, cadata=cadata)
    raise OSError("TLS com verificacao indisponivel neste firmware")


def _abrir_tls_sem_verificacao(sock, host):
    # Usado SOMENTE quando autoteste_tls() aceitou o modo simulador (tls_sem_verificacao = True).
    if hasattr(ssl, "SSLContext") and hasattr(ssl, "PROTOCOL_TLS_CLIENT"):
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        if hasattr(ctx, "check_hostname"):
            ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        return ctx.wrap_socket(sock, server_hostname=host)
    return ssl.wrap_socket(sock, server_hostname=host)


def _conectar(host, cadata):
    ai = socket.getaddrinfo(host, 443, 0, socket.SOCK_STREAM)[0]
    s = socket.socket(ai[0], ai[1], ai[2])
    try:
        s.settimeout(15)
        s.connect(ai[-1])
        if tls_sem_verificacao:
            return _abrir_tls_sem_verificacao(s, host)
        return _abrir_tls(s, host, cadata)
    except Exception:
        try:
            s.close()
        except Exception:
            pass
        raise


def rede_atual():
    try:
        nome = wifi.config("essid")
        return nome if isinstance(nome, str) else ""
    except Exception:
        return ""


def modo_simulador_aceito():
    return SIMULADOR_TLS_SEM_VERIFICACAO and rede_atual() == REDE_SIMULADOR


TENTATIVAS_HEALTH = 3


def _health(rotulo_falha):
    # GET /health com ate 3 tentativas: a primeira conexao apos o boot pode falhar (ex.: EBUSY no Wokwi).
    for tentativa in range(1, TENTATIVAS_HEALTH + 1):
        try:
            status, _ = https("GET", API_CEOS + "/health")
            return status
        except Exception as erro:
            print(rotulo_falha, repr(erro), "| tentativa", tentativa, "de", TENTATIVAS_HEALTH)
            if tentativa < TENTATIVAS_HEALTH:
                time.sleep_ms(2000)
    return None


def autoteste_tls_simulador():
    global tls_confiavel, tls_sem_verificacao
    tls_sem_verificacao = True
    print("")
    print("!!! ATENCAO: TLS NAO VERIFICADO (somente simulador Wokwi) !!!")
    print("Certificado e hostname NAO sao conferidos. Nunca use em hardware real.")
    status = _health("Falha HTTPS no modo simulador:")
    if status is None:
        tls_sem_verificacao = False
        return False
    if status == 200:
        tls_confiavel = True
        print("Conexao HTTPS aberta SEM verificacao (modo simulador).")
        return True
    print("Servidor respondeu HTTP", status)
    tls_sem_verificacao = False
    return False


def autoteste_tls():
    # Precisa FALHAR com a raiz errada; se conectar, a verificacao nao esta ativa -> bloquear credenciais.
    global tls_confiavel, tls_sem_verificacao
    tls_confiavel = False
    tls_sem_verificacao = False
    if SIMULADOR_TLS_SEM_VERIFICACAO:
        if modo_simulador_aceito():
            return autoteste_tls_simulador()
        print("SIMULADOR_TLS_SEM_VERIFICACAO ignorado: rede diferente de", REDE_SIMULADOR)
    host = API_CEOS[8:]
    try:
        s = _conectar(host, ubinascii.a2b_base64(CA_ERRADA_B64))
        try:
            s.close()
        except Exception:
            pass
        print("TLS INSEGURO: certificado nao foi verificado. Pareamento bloqueado.")
        return False
    except Exception:
        pass
    status = _health("Falha TLS com a raiz correta:")
    if status is None:
        return False
    if status == 200:
        tls_confiavel = True
        print("TLS verificado (certificado e hostname).")
        return True
    print("Servidor respondeu HTTP", status)
    return False


# ==========================================
# HTTPS MINIMO (sem redirects, resposta limitada)
# ==========================================

def _escrever(s, dados):
    mv = memoryview(dados)
    enviado = 0
    while enviado < len(dados):
        n = s.write(mv[enviado:])
        if n is None:
            n = len(dados) - enviado
        enviado += n


def _ler_tudo(s):
    partes = []
    total = 0
    while total < LIMITE_RESPOSTA:
        try:
            parte = s.read(1024)
        except Exception:
            if total:
                break
            raise
        if not parte:
            break
        partes.append(parte)
        total += len(parte)
    return b"".join(partes)


def _desfazer_chunked(corpo):
    saida = b""
    while corpo:
        fim = corpo.find(b"\r\n")
        if fim < 0:
            break
        tamanho = int(corpo[:fim].split(b";")[0].strip() or b"0", 16)
        if tamanho == 0:
            break
        saida += corpo[fim + 2:fim + 2 + tamanho]
        corpo = corpo[fim + 2 + tamanho + 2:]
    return saida


def _interpretar(bruto):
    sep = bruto.find(b"\r\n\r\n")
    if sep < 0:
        return None, {}
    cabecalho = bruto[:sep].decode()
    corpo = bruto[sep + 4:]
    linhas = cabecalho.split("\r\n")
    partes = linhas[0].split(" ")
    status = int(partes[1]) if len(partes) > 1 else None
    chunked = False
    for linha in linhas[1:]:
        if linha.lower().startswith("transfer-encoding:") and "chunked" in linha.lower():
            chunked = True
    if chunked:
        corpo = _desfazer_chunked(corpo)
    try:
        dados = ujson.loads(corpo) if corpo else {}
    except Exception:
        dados = {}
    return status, dados


def https(metodo, url, corpo=None, autenticado=False):
    if not url.startswith("https://"):
        raise ValueError("somente HTTPS")
    resto = url[8:]
    i = resto.find("/")
    host = resto if i < 0 else resto[:i]
    caminho = "/" if i < 0 else resto[i:]
    cab = [metodo + " " + caminho + " HTTP/1.1", "Host: " + host, "User-Agent: ceos-esp32/2.2",
           "Accept: application/json", "Connection: close"]
    dados = b""
    if corpo is not None:
        dados = ujson.dumps(corpo).encode()
        cab.append("Content-Type: application/json")
        cab.append("Content-Length: " + str(len(dados)))
    if autenticado:
        if not tls_confiavel or token is None:
            raise OSError("credencial bloqueada: TLS nao verificado ou dispositivo nao pareado")
        cab.append("Authorization: Bearer " + token)
        cab.append("x-ceos-device-id: " + device_id)
    pedido = ("\r\n".join(cab) + "\r\n\r\n").encode() + dados
    gc.collect()
    s = _conectar(host, RAIZ_CA)
    try:
        _escrever(s, pedido)
        bruto = _ler_tudo(s)
    finally:
        try:
            s.close()
        except Exception:
            pass
    return _interpretar(bruto)


def chamar(metodo, url, corpo=None, autenticado=False):
    if not conectar_wifi():
        return None, None
    try:
        return https(metodo, url, corpo, autenticado)
    except Exception as erro:
        print("Erro HTTPS:", repr(erro))
        return None, None


# ==========================================
# UUID
# ==========================================

def gerar_uuid():
    dados = bytearray(os.urandom(16))
    dados[6] = (dados[6] & 15) | 64
    dados[8] = (dados[8] & 63) | 128
    h = ubinascii.hexlify(dados).decode()
    return h[:8] + "-" + h[8:12] + "-" + h[12:16] + "-" + h[16:20] + "-" + h[20:]


def uuid_valido(valor):
    if not isinstance(valor, str) or len(valor) != 36:
        return False
    for i, c in enumerate(valor):
        if i in (8, 13, 18, 23):
            if c != "-":
                return False
        elif c not in "0123456789abcdefABCDEF":
            return False
    return True


# ==========================================
# PAREAMENTO
# ==========================================

def identificador_hardware():
    try:
        return ubinascii.hexlify(wifi.config("mac"), ":").decode()
    except Exception:
        return ""


def descricao_dispositivo():
    return {
        "nome": "Estacao meteorologica Wokwi",
        "modelo": "ESP32 DevKit + DHT22 + BMP180 (Wokwi)",
        "fabricante": "Espressif",
        "tipoDispositivo": "estacao-meteorologica",
        "hardwareId": identificador_hardware(),
        "sensores": SENSORES,
        "capacidades": {"supportsPush": True, "supportsOnDemand": True,
                        "supportsCommandPolling": True, "supportsMultipleSensors": True},
    }


def parear():
    if not tls_confiavel:
        print("Pareamento bloqueado: TLS nao verificado.")
        return False
    if DEVICE_ID_LEGADO:
        return parear_com_token()
    codigos = 0
    falhas_rede = 0
    while codigos < MAX_CODIGOS and falhas_rede < MAX_FALHAS_REDE_CODIGO:
        resultado = parear_por_codigo()
        if resultado == "REDE":
            falhas_rede += 1
            print("Falha de rede ao pedir o codigo. Nova tentativa", falhas_rede, "de", MAX_FALHAS_REDE_CODIGO)
            time.sleep_ms(3000)
            continue
        if resultado != "EXPIRADO":
            return resultado == "PAREADO"
        codigos += 1
        print("Codigo expirado. Gerando um novo codigo...")
    print("Nenhum codigo foi confirmado. Reinicie a simulacao para tentar de novo.")
    return False


def parear_por_codigo():
    global token, device_id
    status, dados = chamar("POST", API_CEOS + "/iot/device/claim", descricao_dispositivo())
    if status is None:
        return "REDE"
    if status != 201 or not isinstance(dados, dict):
        print("Nao foi possivel solicitar o codigo. HTTP:", status)
        return "FALHA"
    d = dados.get("data") or {}
    claim_id, segredo, codigo = d.get("claimId"), d.get("pollSecret"), d.get("pairingCode")
    if not isinstance(claim_id, str) or not isinstance(segredo, str) or not isinstance(codigo, str):
        print("Resposta de associacao invalida.")
        return "FALHA"
    intervalo = d.get("pollIntervalSeconds") if isinstance(d.get("pollIntervalSeconds"), int) else 5
    print("")
    print("================================")
    print("ASSOCIAR ESTE DISPOSITIVO")
    print("================================")
    print("No CEOS: Meu IoT > Adicionar dispositivo")
    print("Digite o codigo:")
    print("")
    print("        " + codigo)
    print("")
    print("O codigo vale 10 minutos e so pode ser usado uma vez.")
    print("Aguardando confirmacao...")
    inicio = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), inicio) < 11 * 60000:
        time.sleep_ms(max(3, intervalo) * 1000)
        status, dados = chamar("POST", API_CEOS + "/iot/device/claim/poll",
                               {"claimId": claim_id, "pollSecret": segredo})
        if status == 200 and isinstance(dados, dict):
            r = dados.get("data") or {}
            if r.get("status") == "APPROVED":
                novo, ident = r.get("deviceToken"), r.get("deviceId")
                if isinstance(novo, str) and len(novo) == 43 and isinstance(ident, str):
                    token, device_id = novo, ident
                    print("")
                    print("ASSOCIADO COM SUCESSO!")
                    print("Dispositivo:", device_id)
                    print("Credencial guardada somente na RAM.")
                    return "PAREADO"
                print("Resposta de associacao invalida.")
                return "FALHA"
        elif status == 410:
            return "EXPIRADO"
        elif status in (401, 409):
            print("Associacao recusada ou cancelada. HTTP:", status)
            return "FALHA"
    return "EXPIRADO"


def parear_com_token():
    # Modo legado de desenvolvimento: deviceId em config_ceos.py + token digitado no Serial.
    global token, device_id
    print("")
    print("================================")
    print("PAREAMENTO CEOS")
    print("================================")
    print("Gere um NOVO token no CEOS (uso unico, vale 15 min).")
    print("Meus dispositivos > Rotacionar credencial")
    provis = input("Token temporario: ").strip()
    if len(provis) != 43:
        print("Token invalido.")
        return False
    status, dados = chamar("POST", API_CEOS + "/iot/device/pair",
                           {"deviceId": DEVICE_ID_LEGADO, "provisioningToken": provis})
    provis = None
    if status == 200 and isinstance(dados, dict):
        resultado = dados.get("data") or {}
        novo = resultado.get("deviceToken")
        if isinstance(novo, str) and len(novo) == 43:
            token = novo
            device_id = DEVICE_ID_LEGADO
            print("")
            print("PAREADO COM SUCESSO!")
            print("Credencial guardada somente na RAM.")
            return True
    print("Pareamento falhou. HTTP:", status)
    return False


# ==========================================
# SENSORES
# ==========================================

def ler_sensores():
    global ultimo_sensor
    agora = time.ticks_ms()
    if ultimo_sensor is not None:
        espera = 2000 - time.ticks_diff(agora, ultimo_sensor)
        if espera > 0:
            time.sleep_ms(espera)
    sensor_dht.measure()
    ultimo_sensor = time.ticks_ms()
    temperatura_dht = float(sensor_dht.temperature())
    umidade = float(sensor_dht.humidity())
    temperatura_bmp = float(sensor_bmp.temperature)
    pressao = float(sensor_bmp.pressure) / 100.0
    print("Temperatura DHT22:", temperatura_dht)
    print("Umidade:", umidade)
    print("Temperatura BMP180:", temperatura_bmp)
    print("Pressao:", pressao)
    return [
        {"sensorId": "dht22-temperatura", "valor": temperatura_dht},
        {"sensorId": "dht22-umidade", "valor": umidade},
        {"sensorId": "bmp180-temperatura", "valor": temperatura_bmp},
        {"sensorId": "bmp180-pressao", "valor": pressao},
    ]


# ==========================================
# ENVIO (v2)
# ==========================================

def preparar_evento():
    return {"eventId": gerar_uuid(), "deviceId": device_id, "measurements": ler_sensores()}


def enviar_medicao():
    # Envia `pendente`. O mesmo corpo (e eventId) e reenviado em falhas temporarias.
    global pendente, tentativas, pausado
    if pendente is None:
        return "SEM_EVENTO"
    tentativas += 1
    status, _ = chamar("POST", API_IOT, pendente, True)
    print("AZURE HTTP:", status, "| EventId:", pendente["eventId"], "| tentativa", tentativas)
    if status == 202:
        print("==============================")
        print("ACEITO PARA PROCESSAMENTO (fila Azure).")
        print("202 nao e gravacao: confira no CEOS.")
        print("==============================")
        pendente = None
        tentativas = 0
        return "ACEITO"
    if status in (400, 401, 403, 409, 413):
        print("Evento rejeitado (HTTP", status, "). Confira cadastro, credencial ou lease.")
        pendente = None
        tentativas = 0
        return "REJEITADO"
    if tentativas >= MAX_TENTATIVAS:
        pausado = True
        print("Pausado apos", tentativas, "tentativas. Pressione o botao para reenviar o MESMO evento.")
        return "PAUSADO"
    print("Falha temporaria. O mesmo evento sera reenviado.")
    return "RETRY"


def medicao_espontanea():
    global pendente, tentativas
    if pendente is not None:
        return
    try:
        pendente = preparar_evento()
        tentativas = 0
        print("Leitura preparada! EventId:", pendente["eventId"])
    except Exception as erro:
        print("Erro nos sensores:", repr(erro))
        return
    enviar_medicao()


# ==========================================
# READ_ONCE
# ==========================================

def verificar_comandos():
    status, dados = chamar("GET", API_CEOS + "/iot/device/commands", None, True)
    if status in (401, 403):
        return "REVOGADO"
    if status != 200 or not isinstance(dados, dict):
        return None
    lista = dados.get("data")
    if not isinstance(lista, list) or not lista:
        return None
    cmd = lista[0]
    if not isinstance(cmd, dict) or cmd.get("type") != "READ_ONCE":
        return None
    return cmd


def executar_read_once(cmd):
    global pendente, pedido_cache, tentativas
    rid = cmd.get("requestId")
    lease = cmd.get("leaseToken")
    if not uuid_valido(rid) or not isinstance(lease, str):
        return "COMANDO_INVALIDO"
    print("")
    print("READ_ONCE recebido. RequestId:", rid)
    status, _ = chamar("POST", API_CEOS + "/iot/device/commands/" + rid + "/ack", {"leaseToken": lease}, True)
    if status != 200:
        print("ACK recusado. HTTP:", status)
        return "ACK_RECUSADO"
    if pedido_cache is not None and pedido_cache["requestId"] == rid:
        print("Reentrega do mesmo pedido: reutilizando valores e EventId.")
    else:
        try:
            medicoes = ler_sensores()
        except Exception as erro:
            print("Erro nos sensores:", repr(erro))
            chamar("POST", API_CEOS + "/iot/device/commands/" + rid + "/ack",
                   {"leaseToken": lease, "errorCode": "SENSOR_READ_FAILED"}, True)
            return "FALHA_SENSOR"
        pedido_cache = {"requestId": rid, "eventId": gerar_uuid(), "measurements": medicoes}
    pendente = {"eventId": pedido_cache["eventId"], "deviceId": device_id, "requestId": rid,
                "leaseToken": lease, "measurements": pedido_cache["measurements"]}
    tentativas = 0
    return enviar_medicao()


# ==========================================
# INICIO
# ==========================================

def laco():
    global pausado, pendente
    estado_anterior = botao.value()
    ultimo_envio = time.ticks_ms()
    ultimo_toque = time.ticks_ms()
    ultimo_comando = time.ticks_add(time.ticks_ms(), -INTERVALO_COMANDOS_MS) if hasattr(time, "ticks_add") else 0
    while True:
        agora = time.ticks_ms()
        estado = botao.value()
        if estado_anterior == 1 and estado == 0 and time.ticks_diff(agora, ultimo_toque) > 300:
            ultimo_toque = agora
            print("")
            print("BOTAO VERDE PRESSIONADO!")
            if pausado and pendente is not None:
                pausado = False
                enviar_medicao()
            elif pendente is None:
                medicao_espontanea()
        estado_anterior = estado
        if pendente is not None and not pausado and time.ticks_diff(agora, ultimo_envio) >= INTERVALO_RETRY_MS:
            ultimo_envio = agora
            enviar_medicao()
        if pendente is None and time.ticks_diff(agora, ultimo_comando) >= INTERVALO_COMANDOS_MS:
            ultimo_comando = agora
            cmd = verificar_comandos()
            if cmd == "REVOGADO":
                print("Credencial recusada (revogada, reconectada ou removida). Associe novamente.")
                if not parear():
                    return
            elif cmd:
                executar_read_once(cmd)
        time.sleep_ms(30)


def iniciar():
    print("")
    print("================================")
    print("CEOS - ESTACAO METEOROLOGICA")
    print("ESP32 + DHT22 + BMP180")
    print("Azure Functions + Queue Storage")
    print("================================")
    iniciar_hardware()
    if not conectar_wifi():
        print("Dispositivo nao iniciado: sem Wi-Fi.")
        return
    sincronizar_horario()
    if not autoteste_tls() or not parear():
        print("Dispositivo nao iniciado. Verifique TLS e pareamento.")
        return
    print("")
    print("DISPOSITIVO PRONTO!")
    print("Pressione o botao verde para medir. READ_ONCE consultado a cada 10 s.")
    laco()


if __name__ == "__main__":
    iniciar()
