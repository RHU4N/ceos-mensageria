# CEOS - Estacao meteorologica Wokwi (ESP32 + DHT22 + BMP180) - firmware v2.2 (MicroPython)
#
# Base: main.py do projeto Wokwi 480648856075158529 (fluxo v2 com pareamento em execucao).
# Mudancas desta versao:
#   1) HTTPS com verificacao de certificado e de hostname (raiz publica GTS Root R1).
#      Falha fechada: se a verificacao nao estiver comprovadamente ativa, NADA com credencial e enviado.
#      Autoteste no boot: um handshake com uma raiz ERRADA precisa falhar; se passar, a verificacao nao
#      esta ativa neste firmware e o pareamento e bloqueado.
#   2) READ_ONCE: consulta comandos a cada 10 s, confirma (ACK) e envia as 4 medicoes com requestId/leaseToken.
#      Reentrega do mesmo requestId reutiliza os mesmos valores e o mesmo eventId (sem duplicar medicoes).
#   3) Retry limitado (6 tentativas) com o mesmo eventId; depois pausa ate o botao ser pressionado.
#   4) v2.2: associacao por CODIGO TEMPORARIO. O ESP32 exibe um codigo (ex.: K7P4-QX9M) no Serial;
#      o usuario digita o codigo em CEOS > Meu IoT > Adicionar dispositivo. Ninguem copia tokens.
#   5) TLS SEMPRE verificado (raiz fixada + hostname). Nao existe modo sem verificacao: se o certificado nao
#      puder ser verificado, o firmware nao envia credenciais. Falhas transitorias de rede tem novas tentativas.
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
    import config_ceos as _config   # opcional: modo legado e/ou Wi-Fi da placa fisica
except ImportError:
    _config = None
DEVICE_ID_LEGADO = getattr(_config, "DEVICE_ID", None)
if not isinstance(DEVICE_ID_LEGADO, str) or not DEVICE_ID_LEGADO or DEVICE_ID_LEGADO.startswith("<"):
    DEVICE_ID_LEGADO = None

# ==========================================
# CONFIGURACOES
# ==========================================

# Wokwi: rede aberta "Wokwi-GUEST". ESP32 fisica: WIFI_SSID/WIFI_SENHA em config_ceos.py (somente na placa).
WIFI_SSID = getattr(_config, "WIFI_SSID", None) or "Wokwi-GUEST"
WIFI_SENHA = getattr(_config, "WIFI_SENHA", None) or ""
API_CEOS = getattr(_config, "API_CEOS", None) or "https://ceos-loginapi.vercel.app"
API_IOT = getattr(_config, "API_IOT", None) or "https://ceos-iot.vercel.app/api/iot/measurements"

INTERVALO_COMANDOS_MS = 10000
INTERVALO_RETRY_MS = 3500
MAX_TENTATIVAS = 6
LIMITE_RESPOSTA = 16384
MAX_CODIGOS = 3          # codigos gerados por boot antes de desistir
MAX_FALHAS_REDE_CODIGO = 5   # falhas de rede (sem resposta HTTP) ao pedir o codigo
WIFI_TENTATIVAS = 3          # conexoes ao Wi-Fi antes de desistir
WIFI_TIMEOUT_MS = 30000      # espera por tentativa

SENSORES = [
    {"sensorId": "dht22-temperatura", "nome": "Temperatura DHT22", "tipo": "temperatura", "unidade": "C"},
    {"sensorId": "dht22-umidade", "nome": "Umidade DHT22", "tipo": "umidade", "unidade": "%"},
    {"sensorId": "bmp180-temperatura", "nome": "Temperatura BMP180", "tipo": "temperatura", "unidade": "C"},
    {"sensorId": "bmp180-pressao", "nome": "Pressao BMP180", "tipo": "pressao", "unidade": "hPa"},
]

# Ancora publica (nao e segredo): GTS Root R1 (hosts *.vercel.app), SHA-256
# D947432ABDE7B7FA90FC2E6B59101B1280E0E1C7E4E40FA3C6887FFF57A7F4CF, valida ate 2036-06-22.
# Ambiente Azure: defina API_CEOS, API_IOT e RAIZ_CA_B64 (DigiCert Global Root G2) em config_ceos.py.
RAIZ_CA_B64 = getattr(_config, "RAIZ_CA_B64", None) or "MIIFVzCCAz+gAwIBAgINAgPlk28xsBNJiGuiFzANBgkqhkiG9w0BAQwFADBHMQswCQYDVQQGEwJVUzEiMCAGA1UEChMZR29vZ2xlIFRydXN0IFNlcnZpY2VzIExMQzEUMBIGA1UEAxMLR1RTIFJvb3QgUjEwHhcNMTYwNjIyMDAwMDAwWhcNMzYwNjIyMDAwMDAwWjBHMQswCQYDVQQGEwJVUzEiMCAGA1UEChMZR29vZ2xlIFRydXN0IFNlcnZpY2VzIExMQzEUMBIGA1UEAxMLR1RTIFJvb3QgUjEwggIiMA0GCSqGSIb3DQEBAQUAA4ICDwAwggIKAoICAQC2EQKLHuOhd5s73L+UPreVp0A8of2C+X0yBoJx9vaMf/vo27xqLpeXo4xL+Sv2sfnOhB2x+cWX3u+58qPpvBKJXqeqUqv4IyfLpLGcY9vXmX7wCl7raKb0xlpHDU0QM+NOsROjyBhsS+z8CZDfnWQpJSMHobTSPS5g4M/SCYe7zUjwTcLCeoiKu7rPWRnWr4+wB7CeMfGCwcDfLqZtbBkOtdh+JhpFAz2weaSUKK0PfyblqAj+lug8aJRT7oM6iCsVlgmy4HqMLnXWnOunVmSPlk9orj2XwoSPwLxAwAtcvfaHszVsrBhQf4TgTM2S0yDpM7xSma8ytSmzJSq0SPly4cpk9+aCEI3oncKKiPo4Zor8Y/kB+Xj9e1x3+naH+uzfsQ55lVe0vSbv1gHR6xYKu44LtcXFilWr06zqkUspzBmkMiVOKvFlRNACzqrOSbTqn3yDsEB750Orp2yjj32JgfpMpf/VjsPOS+C12LOORc92wO1AK/1TD7Cn1TsNsYqiA94xrcx36m97PtbfkSIS5r762DL8EGMUUXLeXdYWk70paDPvOmbsB4om3xPXV2V4J95eSRQAogB/mqghtqmxlbCluQ0WEdrHbEg8QOB+DVrNVjzRlwW5y0vtOUucxD/SVRNuJLDWcfr0wbrM7Rv1/oFB2ACYPTrIrnqYNxgFlQIDAQABo0IwQDAOBgNVHQ8BAf8EBAMCAYYwDwYDVR0TAQH/BAUwAwEB/zAdBgNVHQ4EFgQU5K8rJnEaK0gnhS9SZizv8IkTcT4wDQYJKoZIhvcNAQEMBQADggIBAJ+qQibbC5u+/x6Wki4+omVKapi6Ist9wTrYggoGxval3sBOh2Z5ofmmWJyq+bXmYOfg6LEeQkEzCzc9zolwFcq1JKjPa7XSQCGYzyI0zzvFIoTgxQ6KfF2I5DUkzps+GlQebtuyh6f88/qBVRRiClmpIgUxPoLW7ttXNLwzldMXG+gnoot7TiYaelpkttGsN/H9oPM47HLwEXWdyzRSjeZ2axfG34arJ45JK3VmgRAhpuo+9K4l/3wV3s6MJT/KYnAK9y8JZgfIPxz88NtFMN9iiMG1D53Dn0reWVlHxYciNuaCp+0KueIHoI17eko8cdLiA6EfMgfdG+RCzgwARWGAtQsgWSl4vflVy2PFPEz0tv/bal8xa5meLMFrUKTX5hgUvYU/Z6tGn6D/Qqc6f1zLXbBwHSs09dR2CQzreExZBfMzQsNhFRAbd03OIozUhfJFfbdT6u9AWpQKXCBfTkBdYiJ23//OYb2MI3jSNwLgjt7RETeJ9r/tSQdirpLsQBqvFAnZ0E6yove+7u7Y/9waLd64NnHi/Hm3lCXRSHNboTXns5lndcEZOitHTtNCjv0xyBZm2tIMPNuzjsmhDYAPexZ3FL//2wmUspO8IFgV6dtxQ/PeEMMA3KgqlbbC1j+Qa3bbbP6MvPJwNQzcmRk13NfIRmPVNnGuV/u3gm3c"

# Raiz publica NAO relacionada (ISRG Root X1), usada apenas no autoteste negativo.
CA_ERRADA_B64 = "MIIFazCCA1OgAwIBAgIRAIIQz7DSQONZRGPgu2OCiwAwDQYJKoZIhvcNAQELBQAwTzELMAkGA1UEBhMCVVMxKTAnBgNVBAoTIEludGVybmV0IFNlY3VyaXR5IFJlc2VhcmNoIEdyb3VwMRUwEwYDVQQDEwxJU1JHIFJvb3QgWDEwHhcNMTUwNjA0MTEwNDM4WhcNMzUwNjA0MTEwNDM4WjBPMQswCQYDVQQGEwJVUzEpMCcGA1UEChMgSW50ZXJuZXQgU2VjdXJpdHkgUmVzZWFyY2ggR3JvdXAxFTATBgNVBAMTDElTUkcgUm9vdCBYMTCCAiIwDQYJKoZIhvcNAQEBBQADggIPADCCAgoCggIBAK3oJHP0FDfzm54rVygch77ct984kIxuPOZXoHj3dcKi/vVqbvYATyjb3miGbESTtrFj/RQSa78f0uoxmyF+0TM8ukj13Xnfs7j/EvEhmkvBioZxaUpmZmyPfjxwv60pIgbz5MDmgK7iS4+3mX6UA5/TR5d8mUgjU+g4rk8Kb4Mu0UlXjIB0ttov0DiNewNwIRt18jA8+o+u3dpjq+sWT8KOEUt+zwvo/7V3LvSye0rgTBIlDHCNAymg4VMk7BPZ7hm/ELNKjD+Jo2FR3qyHB5T0Y3HsLuJvW5iB4YlcNHlsdu87kGJ55tukmi8mxdAQ4Q7e2RCOFvu396j3x+UCB5iPNgiV5+I3lg02dZ77DnKxHZu8A/lJBdiB3QW0KtZB6awBdpUKD9jf1b0SHzUvKBds0pjBqAlkd25HN7rOrFleaJ1/ctaJxQZBKT5ZPt0m9STJEadao0xAH0ahmbWnOlFuhjuefXKnEgV4We0+UXgVCwOPjdAvBbI+e0ocS3MFEvzG6uBQE3xDk3SzynTnjh8BCNAw1FtxNrQHusEwMFxIt4I7mKZ9YIqioymCzLq9gwQbooMDQaHWBfEbwrbwqHyGO0aoSCqI3Haadr8faqU9GY/rOPNk3sgrDQoo//fb4hVC1CLQJ13hef4Y53CIrU7m2Ys6xt0nUW7/vGT1M0NPAgMBAAGjQjBAMA4GA1UdDwEB/wQEAwIBBjAPBgNVHRMBAf8EBTADAQH/MB0GA1UdDgQWBBR5tFnme7bl5AFzgAiIyBpY9umbbjANBgkqhkiG9w0BAQsFAAOCAgEAVR9YqbyyqFDQDLHYGmkgJykIrGF1XIpu+ILlaS/V9lZLubhzEFnTIZd+50xx+7LSYK05qAvqFyFWhfFQDlnrzuBZ6brJFe+GnY+EgPbk6ZGQ3BebYhtF8GaV0nxvwuo77x/Py9auJ/GpsMiu/X1+mvoiBOv/2X/qkSsisRcOj/KKNFtY2PwByVS5uCbMiogziUwthDyC3+6WVwW6LLv3xLfHTjuCvjHIInNzktHCgKQ5ORAzI4JMPJ+GslWYHb4phowim57iaztXOoJwTdwJx4nLCgdNbOhdjsnvzqvHu7UrTkXWStAmzOVyyghqpZXjFaH3pO3JLF+l+/+sKAIuvtd7u+Nxe5AW0wdeRlN8NwdCjNPElpzVmbUq4JUagEiuTDkHzsxHpFKVK7q4+63SM1N95R1NbdWhscdCb+ZAJzVcoyi3B43njTOQ5yOf+1CceWxG1bQVs5ZufpsMljq4Ui0/1lvh+wjChP4kqKOJ2qxq4RgqsahDYVvTH9w7jXbyLeiNdd8XM2w9U/t7y0Ff/9yi0GE44Za4rF2LN9d11TPAmRGunUHBcnWEvgJBQl9nJEiU0Zsnvgc/ubhPgXRR4Xq37Z0j4r7g1SgEEzwxA57demyPxgcYxn/eR44/KJ4EBs+lVDR3veyJm+kXQ99b21/+jh5Xos1AnX5iItreGCc="

RAIZ_CA = ubinascii.a2b_base64(RAIZ_CA_B64)

# ==========================================
# ESTADO (somente RAM)
# ==========================================

token = None          # deviceToken: nunca impresso, nunca gravado
device_id = None      # recebido na associacao (nao e segredo)
tls_confiavel = False  # libera o uso de credenciais somente apos o autoteste TLS verificado
pendente = None       # evento aguardando 202 (mesmo eventId em todos os retries)
tentativas = 0
pausado = False
pedido_cache = None   # {"requestId", "eventId", "measurements"} do ultimo READ_ONCE
ultimo_sensor = None

wifi = None
sensor_dht = None
sensor_bmp = None
botao = None
toque_registrado = False  # setado pela interrupcao do botao; consumido no laco


def iniciar_hardware():
    global wifi, sensor_dht, sensor_bmp, botao
    wifi = network.WLAN(network.STA_IF)
    wifi.active(True)
    sensor_dht = dht.DHT22(Pin(15))
    i2c = SoftI2C(sda=Pin(21), scl=Pin(22), freq=100000)
    sensor_bmp = BMP180(i2c)
    botao = Pin(5, Pin.IN, Pin.PULL_UP)
    # Interrupcao na borda de descida: um toque curto durante um HTTPS demorado (varios segundos no
    # Wokwi) nao se perde. Sem suporte a IRQ (simuladores), o laco continua lendo o pino.
    try:
        botao.irq(trigger=Pin.IRQ_FALLING, handler=_ao_tocar)
    except Exception:
        pass


def _ao_tocar(_pino):
    # Executa no contexto da interrupcao: so marca o toque (sem alocar memoria nem imprimir).
    global toque_registrado
    toque_registrado = True


def toque_pendente():
    global toque_registrado
    if toque_registrado:
        toque_registrado = False
        return True
    return False


# ==========================================
# WI-FI E HORARIO
# ==========================================

def conectar_wifi():
    if wifi.isconnected():
        return True
    print("Conectando ao Wi-Fi...")
    # O gateway Wokwi-GUEST as vezes leva mais de 30 s: ate 3 tentativas, chamando connect de novo.
    for tentativa in range(1, WIFI_TENTATIVAS + 1):
        if tentativa > 1:
            print("Wi-Fi: nova tentativa", tentativa, "de", WIFI_TENTATIVAS)
            try:
                wifi.disconnect()
            except Exception:
                pass
        wifi.connect(WIFI_SSID, WIFI_SENHA)
        inicio = time.ticks_ms()
        while not wifi.isconnected() and time.ticks_diff(time.ticks_ms(), inicio) <= WIFI_TIMEOUT_MS:
            time.sleep_ms(250)
        if wifi.isconnected():
            break
    else:
        print("Wi-Fi indisponivel.")
        return False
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


def _conectar(host, cadata):
    ai = socket.getaddrinfo(host, 443, 0, socket.SOCK_STREAM)[0]
    s = socket.socket(ai[0], ai[1], ai[2])
    try:
        s.settimeout(15)
        s.connect(ai[-1])
        return _abrir_tls(s, host, cadata)
    except Exception:
        try:
            s.close()
        except Exception:
            pass
        raise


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


def autoteste_tls():
    # Precisa FALHAR com a raiz errada; se conectar, a verificacao nao esta ativa -> bloquear credenciais.
    global tls_confiavel
    tls_confiavel = False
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
    print("NUVEM HTTP:", status, "| EventId:", pendente["eventId"], "| tentativa", tentativas)
    if status == 202:
        print("==============================")
        print("ACEITO PARA PROCESSAMENTO (fila na nuvem).")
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
        tocou = toque_pendente() or (estado_anterior == 1 and estado == 0)
        if tocou and time.ticks_diff(agora, ultimo_toque) > 300:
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
    print("CEOS IoT: HTTPS + fila")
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
