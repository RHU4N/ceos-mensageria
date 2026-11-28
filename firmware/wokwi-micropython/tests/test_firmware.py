"""Testes do firmware Wokwi v2.1 em CPython (dubles de hardware e de rede).

Executar: python -m unittest discover -s firmware/wokwi-micropython/tests -v
Os testes de logica usam um servidor falso (sem rede). Os testes TLS_REAL (opcionais) fazem apenas
GET /health em producao e handshakes de verificacao; definir CEOS_TLS_REAL=1 para executa-los.
Nao enviam medicoes nem credenciais.
"""
import binascii
import importlib
import io
import json
import os
import sys
import time
import types
import unittest
from contextlib import redirect_stdout

AQUI = os.path.dirname(os.path.abspath(__file__))
FIRMWARE = os.path.dirname(AQUI)
DEVICE = "dev-ficticio-0123456789"


def instalar_dubles():
    # time do MicroPython
    t0 = time.monotonic()
    time.ticks_ms = lambda: int((time.monotonic() - t0) * 1000)
    time.ticks_diff = lambda a, b: a - b
    time.ticks_add = lambda a, b: a + b
    time.sleep_ms = lambda ms: None
    sys.modules["ubinascii"] = binascii
    sys.modules["ujson"] = json
    network = types.ModuleType("network")
    class WLAN:
        def __init__(self, *_): self.ok = True
        def active(self, *_): return True
        def isconnected(self): return self.ok
        def connect(self, *_): self.ok = True
        def ifconfig(self): return ("10.10.0.2",)
    network.WLAN = WLAN; network.STA_IF = 0
    sys.modules["network"] = network
    machine = types.ModuleType("machine")
    class Pin:
        IN = 0; PULL_UP = 1
        def __init__(self, *_a, **_k): self.v = 1
        def value(self): return self.v
    machine.Pin = Pin; machine.SoftI2C = lambda **_k: object()
    sys.modules["machine"] = machine
    dht = types.ModuleType("dht")
    class DHT22:
        leituras = 0
        def __init__(self, *_): pass
        def measure(self): DHT22.leituras += 1
        def temperature(self): return 24.16
        def humidity(self): return 60.16
    dht.DHT22 = DHT22
    sys.modules["dht"] = dht
    bmp = types.ModuleType("bmp180")
    class BMP180:
        def __init__(self, *_): self.temperature = 25.16; self.pressure = 101316.0
    bmp.BMP180 = BMP180
    sys.modules["bmp180"] = bmp
    cfg = types.ModuleType("config_ceos"); cfg.DEVICE_ID = DEVICE
    sys.modules["config_ceos"] = cfg
    sys.modules["ntptime"] = types.SimpleNamespace(settime=lambda: None)
    return DHT22


DHT22 = instalar_dubles()
sys.path.insert(0, FIRMWARE)
with redirect_stdout(io.StringIO()):
    fw = importlib.import_module("main")


class ServidorFalso:
    """Simula LoginAPI + Function conforme os contratos reais (pair, commands, ack, measurements)."""
    def __init__(self):
        self.chamadas = []
        self.respostas_iot = []      # fila de status para POST measurements
        self.comandos = []           # fila de respostas para GET commands
        self.ack_status = 200
        self.pair_token = "D" * 43
        self.claim_status = 201
        self.poll_respostas = []     # fila de (status, data) para POST claim/poll

    def https(self, metodo, url, corpo=None, autenticado=False):
        if autenticado and (not fw.tls_confiavel or fw.token is None):
            raise OSError("credencial bloqueada")
        self.chamadas.append((metodo, url, json.loads(json.dumps(corpo)) if corpo is not None else None, autenticado))
        if url.endswith("/iot/device/pair"):
            if corpo.get("provisioningToken") == "P" * 43:
                return 200, {"success": True, "data": {"deviceId": DEVICE, "deviceToken": self.pair_token}}
            return 401, {}
        if url.endswith("/iot/device/claim"):
            return self.claim_status, {"success": True, "data": {
                "claimId": "claim-1", "pairingCode": "K7P4-QX9M", "pollSecret": "S" * 43,
                "pollIntervalSeconds": 5}}
        if url.endswith("/iot/device/claim/poll"):
            st, data = self.poll_respostas.pop(0) if self.poll_respostas else (410, {})
            return st, {"success": True, "data": data}
        if url.endswith("/iot/device/commands"):
            return self.comandos.pop(0) if self.comandos else (200, {"data": []})
        if "/ack" in url:
            return self.ack_status, {"data": {"acknowledged": True}}
        if url.endswith("/api/iot/measurements"):
            return (self.respostas_iot.pop(0) if self.respostas_iot else 202), {}
        if url.endswith("/health"):
            return 200, {}
        return 404, {}


class TesteLogica(unittest.TestCase):
    def setUp(self):
        self.srv = ServidorFalso()
        fw.https = self.srv.https
        fw.iniciar_hardware()
        fw.token = None; fw.device_id = None; fw.tls_confiavel = True; fw.pendente = None; fw.tentativas = 0
        fw.pausado = False; fw.pedido_cache = None; fw.ultimo_sensor = None
        DHT22.leituras = 0

    def parear(self, valor="P" * 43):
        saida = io.StringIO()
        with redirect_stdout(saida):
            import builtins
            original = builtins.input
            builtins.input = lambda *_: valor
            try:
                ok = fw.parear()
            finally:
                builtins.input = original
        return ok, saida.getvalue()

    def test_pareamento_guarda_token_so_em_ram_e_nao_imprime(self):
        ok, saida = self.parear()
        self.assertTrue(ok)
        self.assertEqual(fw.token, "D" * 43)
        self.assertNotIn("D" * 43, saida)
        self.assertNotIn("P" * 43, saida)
        metodo, url, corpo, aut = self.srv.chamadas[0]
        self.assertEqual(corpo, {"deviceId": DEVICE, "provisioningToken": "P" * 43})
        self.assertFalse(aut)

    def test_pareamento_bloqueado_sem_tls_verificado(self):
        fw.tls_confiavel = False
        ok, saida = self.parear()
        self.assertFalse(ok)
        self.assertEqual(self.srv.chamadas, [])
        self.assertIn("bloqueado", saida)

    def test_token_com_tamanho_errado_nem_e_enviado(self):
        ok, _ = self.parear("curto")
        self.assertFalse(ok)
        self.assertEqual(self.srv.chamadas, [])

    def associar(self):
        saida = io.StringIO()
        legado = fw.DEVICE_ID_LEGADO
        fw.DEVICE_ID_LEGADO = None
        try:
            with redirect_stdout(saida):
                ok = fw.parear()
        finally:
            fw.DEVICE_ID_LEGADO = legado
        return ok, saida.getvalue()

    def test_associacao_por_codigo_exibe_codigo_e_nao_imprime_segredos(self):
        self.srv.poll_respostas = [
            (200, {"status": "PENDING"}),
            (200, {"status": "APPROVED", "deviceId": "ceos-novo", "deviceToken": "T" * 43}),
        ]
        ok, saida = self.associar()
        self.assertTrue(ok)
        self.assertEqual(fw.token, "T" * 43)
        self.assertEqual(fw.device_id, "ceos-novo")
        self.assertIn("K7P4-QX9M", saida)
        self.assertNotIn("T" * 43, saida)
        self.assertNotIn("S" * 43, saida)
        metodo, url, corpo, aut = self.srv.chamadas[0]
        self.assertTrue(url.endswith("/iot/device/claim"))
        self.assertFalse(aut)
        self.assertEqual([x["sensorId"] for x in corpo["sensores"]],
                         ["dht22-temperatura", "dht22-umidade", "bmp180-temperatura", "bmp180-pressao"])
        self.assertTrue(corpo["capacidades"]["supportsOnDemand"])
        self.assertEqual(self.srv.chamadas[1][2], {"claimId": "claim-1", "pollSecret": "S" * 43})
        # Depois de associado, eventos usam o deviceId recebido.
        with redirect_stdout(io.StringIO()):
            fw.medicao_espontanea()
        self.assertEqual(self.srv.chamadas[-1][2]["deviceId"], "ceos-novo")

    def test_codigo_expirado_gera_novo_ate_o_limite(self):
        ok, saida = self.associar()
        self.assertFalse(ok)
        pedidos = [c for c in self.srv.chamadas if c[1].endswith("/iot/device/claim")]
        self.assertEqual(len(pedidos), fw.MAX_CODIGOS)
        self.assertIsNone(fw.token)

    def test_falha_de_rede_ao_pedir_codigo_tenta_de_novo(self):
        self.srv.poll_respostas = [(200, {"status": "APPROVED", "deviceId": "ceos-novo", "deviceToken": "T" * 43})]
        original = self.srv.https
        falhas = [OSError(116)]
        def https_instavel(metodo, url, corpo=None, autenticado=False):
            if url.endswith("/iot/device/claim") and falhas:
                raise falhas.pop(0)
            return original(metodo, url, corpo, autenticado)
        fw.https = https_instavel
        ok, saida = self.associar()
        self.assertTrue(ok)
        self.assertIn("Nova tentativa 1 de", saida)
        self.assertEqual(fw.token, "T" * 43)

    def test_falha_de_rede_persistente_desiste_sem_credencial(self):
        def https_fora(*_a, **_k):
            raise OSError(116)
        fw.https = https_fora
        ok, _ = self.associar()
        self.assertFalse(ok)
        self.assertIsNone(fw.token)

    def test_associacao_recusada_nao_guarda_credencial(self):
        self.srv.poll_respostas = [(409, {})]
        ok, _ = self.associar()
        self.assertFalse(ok)
        self.assertIsNone(fw.token)
        self.assertEqual(len([c for c in self.srv.chamadas if c[1].endswith("/iot/device/claim")]), 1)

    def test_associacao_bloqueada_sem_tls(self):
        fw.tls_confiavel = False
        ok, _ = self.associar()
        self.assertFalse(ok)
        self.assertEqual(self.srv.chamadas, [])

    def test_uuid_v4_valido(self):
        for _ in range(50):
            u = fw.gerar_uuid()
            self.assertTrue(fw.uuid_valido(u))
            self.assertEqual(u[14], "4")
            self.assertIn(u[19], "89ab")

    def test_evento_espontaneo_payload_v2_com_quatro_sensores(self):
        self.parear()
        with redirect_stdout(io.StringIO()):
            fw.medicao_espontanea()
        metodo, url, corpo, aut = self.srv.chamadas[-1]
        self.assertEqual(url, fw.API_IOT)
        self.assertTrue(aut)
        self.assertEqual(set(corpo), {"eventId", "deviceId", "measurements"})
        self.assertEqual([m["sensorId"] for m in corpo["measurements"]],
                         ["dht22-temperatura", "dht22-umidade", "bmp180-temperatura", "bmp180-pressao"])
        self.assertAlmostEqual(corpo["measurements"][3]["valor"], 1013.16)
        self.assertIsNone(fw.pendente)

    def test_retry_reutiliza_o_mesmo_event_id_e_pausa_apos_seis(self):
        self.parear()
        self.srv.respostas_iot = [503] * 10
        with redirect_stdout(io.StringIO()):
            fw.medicao_espontanea()
            for _ in range(10):
                if fw.pausado:
                    break
                fw.enviar_medicao()
        envios = [c for c in self.srv.chamadas if c[1] == fw.API_IOT]
        self.assertEqual(len(envios), 6)
        self.assertEqual(len({c[2]["eventId"] for c in envios}), 1)
        self.assertEqual(DHT22.leituras, 1)
        self.assertTrue(fw.pausado)

    def test_rejeicao_permanente_descarta_evento(self):
        self.parear()
        self.srv.respostas_iot = [401]
        with redirect_stdout(io.StringIO()):
            fw.medicao_espontanea()
        self.assertIsNone(fw.pendente)

    def test_read_once_ack_e_envio_com_request_e_lease(self):
        self.parear()
        rid = "11111111-2222-4333-8444-555555555555"
        self.srv.comandos = [(200, {"data": [{"type": "READ_ONCE", "requestId": rid, "leaseToken": "L1", "leaseSeconds": 30}]})]
        with redirect_stdout(io.StringIO()):
            cmd = fw.verificar_comandos()
            r = fw.executar_read_once(cmd)
        self.assertEqual(r, "ACEITO")
        urls = [c[1] for c in self.srv.chamadas]
        self.assertTrue(urls[-2].endswith("/iot/device/commands/" + rid + "/ack"))
        self.assertEqual(self.srv.chamadas[-2][2], {"leaseToken": "L1"})
        corpo = self.srv.chamadas[-1][2]
        self.assertEqual(corpo["requestId"], rid)
        self.assertEqual(corpo["leaseToken"], "L1")
        self.assertEqual(len(corpo["measurements"]), 4)

    def test_reentrega_do_mesmo_pedido_reutiliza_valores_e_event_id(self):
        self.parear()
        rid = "11111111-2222-4333-8444-555555555555"
        self.srv.respostas_iot = [409]  # lease vencido na primeira tentativa
        with redirect_stdout(io.StringIO()):
            fw.executar_read_once({"type": "READ_ONCE", "requestId": rid, "leaseToken": "L1"})
            fw.executar_read_once({"type": "READ_ONCE", "requestId": rid, "leaseToken": "L2"})
        envios = [c[2] for c in self.srv.chamadas if c[1] == fw.API_IOT]
        self.assertEqual(len(envios), 2)
        self.assertEqual(envios[0]["eventId"], envios[1]["eventId"])
        self.assertEqual(envios[0]["measurements"], envios[1]["measurements"])
        self.assertEqual([envios[0]["leaseToken"], envios[1]["leaseToken"]], ["L1", "L2"])
        self.assertEqual(DHT22.leituras, 1)

    def test_ack_recusado_nao_le_nem_envia(self):
        self.parear()
        self.srv.ack_status = 409
        with redirect_stdout(io.StringIO()):
            r = fw.executar_read_once({"type": "READ_ONCE", "requestId": "11111111-2222-4333-8444-555555555555", "leaseToken": "L1"})
        self.assertEqual(r, "ACK_RECUSADO")
        self.assertEqual(DHT22.leituras, 0)
        self.assertFalse(any(c[1] == fw.API_IOT for c in self.srv.chamadas))

    def test_comando_invalido_e_ignorado(self):
        self.parear()
        with redirect_stdout(io.StringIO()):
            r = fw.executar_read_once({"type": "READ_ONCE", "requestId": "../x", "leaseToken": "L1"})
        self.assertEqual(r, "COMANDO_INVALIDO")

    def test_credencial_revogada_e_detectada(self):
        self.parear()
        self.srv.comandos = [(401, {})]
        with redirect_stdout(io.StringIO()):
            self.assertEqual(fw.verificar_comandos(), "REVOGADO")

    def test_interpretar_http_chunked_e_content_length(self):
        bruto = b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n7\r\n{\"a\":1}\r\n0\r\n\r\n"
        self.assertEqual(fw._interpretar(bruto), (200, {"a": 1}))
        bruto = b"HTTP/1.1 202 Accepted\r\nContent-Length: 0\r\n\r\n"
        self.assertEqual(fw._interpretar(bruto), (202, {}))

    def test_sem_segredos_no_arquivo(self):
        with open(os.path.join(FIRMWARE, "main.py"), encoding="utf-8") as f:
            texto = f.read()
        self.assertNotIn("code=", texto)
        self.assertNotIn("api-pi-ceos-iot", texto)
        self.assertIn('DEVICE_ID', texto)


class TesteModoSimulador(unittest.TestCase):
    """SIMULADOR_TLS_SEM_VERIFICACAO: so com True literal + rede Wokwi-GUEST; nunca por padrao."""
    def setUp(self):
        self.srv = ServidorFalso()
        self.https_original = fw.https
        fw.https = self.srv.https
        fw.iniciar_hardware()
        fw.tls_confiavel = False; fw.tls_sem_verificacao = False
        self.flag_original = fw.SIMULADOR_TLS_SEM_VERIFICACAO
        self.rede = "Wokwi-GUEST"
        fw.wifi.config = lambda chave: self.rede if chave == "essid" else b"\x00" * 6

    def tearDown(self):
        fw.https = self.https_original
        fw.SIMULADOR_TLS_SEM_VERIFICACAO = self.flag_original
        fw.tls_sem_verificacao = False
        del fw.wifi.config

    def autoteste(self):
        saida = io.StringIO()
        with redirect_stdout(saida):
            ok = fw.autoteste_tls()
        return ok, saida.getvalue()

    def test_desligado_por_padrao(self):
        self.assertFalse(self.flag_original)
        self.assertFalse(fw.modo_simulador_aceito())

    def test_config_so_aceita_true_literal(self):
        cfg = sys.modules["config_ceos"]
        for valor, esperado in (("True", False), (1, False), (True, True)):
            cfg.SIMULADOR_TLS_SEM_VERIFICACAO = valor
            try:
                with redirect_stdout(io.StringIO()):
                    importlib.reload(fw)
                self.assertEqual(fw.SIMULADOR_TLS_SEM_VERIFICACAO, esperado, repr(valor))
            finally:
                del cfg.SIMULADOR_TLS_SEM_VERIFICACAO
        with redirect_stdout(io.StringIO()):
            importlib.reload(fw)
        self.assertFalse(fw.SIMULADOR_TLS_SEM_VERIFICACAO)
        fw.https = self.srv.https
        fw.iniciar_hardware()
        fw.wifi.config = lambda chave: self.rede if chave == "essid" else b"\x00" * 6

    def test_wifi_padrao_wokwi_e_configuravel_para_placa_fisica(self):
        self.assertEqual((fw.WIFI_SSID, fw.WIFI_SENHA), ("Wokwi-GUEST", ""))
        cfg = sys.modules["config_ceos"]
        cfg.WIFI_SSID, cfg.WIFI_SENHA = "RedeDeTeste", "senha-ficticia"
        try:
            with redirect_stdout(io.StringIO()):
                importlib.reload(fw)
            self.assertEqual((fw.WIFI_SSID, fw.WIFI_SENHA), ("RedeDeTeste", "senha-ficticia"))
            fw.iniciar_hardware()
            conectado = []
            fw.wifi.ok = False
            fw.wifi.connect = lambda ssid, senha: (conectado.append((ssid, senha)), setattr(fw.wifi, "ok", True))
            with redirect_stdout(io.StringIO()) as saida:
                fw.conectar_wifi()
            self.assertEqual(conectado, [("RedeDeTeste", "senha-ficticia")])
            self.assertNotIn("senha-ficticia", saida.getvalue())
        finally:
            del cfg.WIFI_SSID, cfg.WIFI_SENHA
            with redirect_stdout(io.StringIO()):
                importlib.reload(fw)
            fw.https = self.srv.https
            fw.iniciar_hardware()
            fw.wifi.config = lambda chave: self.rede if chave == "essid" else b"\x00" * 6

    def test_modo_simulador_avisa_e_libera_credenciais(self):
        fw.SIMULADOR_TLS_SEM_VERIFICACAO = True
        ok, saida = self.autoteste()
        self.assertTrue(ok)
        self.assertTrue(fw.tls_confiavel)
        self.assertTrue(fw.tls_sem_verificacao)
        self.assertIn("TLS NAO VERIFICADO (somente simulador Wokwi)", saida)
        self.assertNotIn("TLS verificado (certificado e hostname).", saida)
        self.assertEqual([c[1] for c in self.srv.chamadas], [fw.API_CEOS + "/health"])

    def test_modo_simulador_ignorado_fora_da_rede_wokwi(self):
        fw.SIMULADOR_TLS_SEM_VERIFICACAO = True
        self.rede = "RedeDeCasa"
        chamados = []
        original = fw._conectar
        def conectar_falso(host, cadata):
            chamados.append(fw.tls_sem_verificacao)
            raise OSError("handshake recusado")
        fw._conectar = conectar_falso
        try:
            ok, saida = self.autoteste()
        finally:
            fw._conectar = original
        self.assertIn("ignorado", saida)
        self.assertFalse(fw.tls_sem_verificacao)
        self.assertEqual(chamados, [False])  # seguiu o autoteste com verificacao (raiz errada recusada)
        self.assertTrue(ok)                  # e o /health do servidor falso pelo caminho verificado
        self.assertIn("TLS verificado (certificado e hostname).", saida)
        self.assertNotIn("TLS NAO VERIFICADO", saida)

    def test_health_tenta_de_novo_apos_falha_transitoria(self):
        fw.SIMULADOR_TLS_SEM_VERIFICACAO = True
        respostas = [OSError(16), (200, {})]
        def https_instavel(*_a, **_k):
            r = respostas.pop(0)
            if isinstance(r, Exception):
                raise r
            return r
        fw.https = https_instavel
        ok, saida = self.autoteste()
        self.assertTrue(ok)
        self.assertIn("tentativa 1 de 3", saida)
        self.assertEqual(respostas, [])

    def test_falha_persistente_desiste_apos_tres_tentativas(self):
        fw.SIMULADOR_TLS_SEM_VERIFICACAO = True
        chamadas = []
        def https_quebrado(*_a, **_k):
            chamadas.append(1)
            raise OSError(16)
        fw.https = https_quebrado
        ok, _ = self.autoteste()
        self.assertFalse(ok)
        self.assertEqual(len(chamadas), 3)
        self.assertFalse(fw.tls_confiavel)
        self.assertFalse(fw.tls_sem_verificacao)

    def test_falha_no_modo_simulador_nao_libera_credenciais(self):
        fw.SIMULADOR_TLS_SEM_VERIFICACAO = True
        fw.https = lambda *a, **k: (503, {})
        ok, _ = self.autoteste()
        self.assertFalse(ok)
        self.assertFalse(fw.tls_confiavel)
        self.assertFalse(fw.tls_sem_verificacao)

    def test_conectar_usa_verificacao_quando_modo_desligado(self):
        usados = []
        orig_v, orig_s = fw._abrir_tls, fw._abrir_tls_sem_verificacao
        fw._abrir_tls = lambda s, h, c: usados.append("verificado") or s
        fw._abrir_tls_sem_verificacao = lambda s, h: usados.append("sem_verificacao") or s
        orig_sock = fw.socket
        class SockFalso:
            def settimeout(self, *_): pass
            def connect(self, *_): pass
            def close(self): pass
        fw.socket = types.SimpleNamespace(getaddrinfo=lambda *a: [(0, 0, 0, "", ("1.2.3.4", 443))],
                                          socket=lambda *a: SockFalso(), SOCK_STREAM=1)
        try:
            fw.tls_sem_verificacao = False
            fw._conectar("h", b"")
            fw.tls_sem_verificacao = True
            fw._conectar("h", b"")
        finally:
            fw._abrir_tls, fw._abrir_tls_sem_verificacao, fw.socket = orig_v, orig_s, orig_sock
        self.assertEqual(usados, ["verificado", "sem_verificacao"])


@unittest.skipUnless(os.environ.get("CEOS_TLS_REAL") == "1", "defina CEOS_TLS_REAL=1 para testar TLS real")
class TesteTlsReal(unittest.TestCase):
    """Usa as funcoes TLS do proprio firmware contra os hosts reais (somente GET /health e handshakes)."""
    def setUp(self):
        importlib.reload(fw)  # restaura https real
        fw.token = None; fw.tls_confiavel = False

    def test_autoteste_aprova_verificacao_real(self):
        with redirect_stdout(io.StringIO()):
            self.assertTrue(fw.autoteste_tls())
        self.assertTrue(fw.tls_confiavel)

    def test_raiz_errada_e_rejeitada(self):
        with self.assertRaises(Exception):
            fw._conectar("loginapi-ceos.azurewebsites.net", binascii.a2b_base64(fw.CA_ERRADA_B64))

    def test_hostname_errado_e_rejeitado(self):
        import socket, ssl
        ai = socket.getaddrinfo("loginapi-ceos.azurewebsites.net", 443, 0, socket.SOCK_STREAM)[0]
        s = socket.socket(ai[0], ai[1], ai[2]); s.settimeout(15); s.connect(ai[-1])
        with self.assertRaises(ssl.SSLError):
            fw._abrir_tls(s, "ceos-hostname-errado.example.com", fw.RAIZ_CA)
        s.close()

    def test_function_v2_tambem_valida_com_a_mesma_raiz(self):
        s = fw._conectar("func-ceos-iot-v0kc1f.azurewebsites.net", fw.RAIZ_CA)
        s.close()

    def test_health_real_por_https_verificado(self):
        status, dados = fw.https("GET", fw.API_CEOS + "/health")
        self.assertEqual(status, 200)
        self.assertTrue(dados.get("success"))


if __name__ == "__main__":
    unittest.main()
