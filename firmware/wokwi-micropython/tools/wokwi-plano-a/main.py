# CEOS - carregador do firmware v2.2 no Wokwi / ESP32 (MicroPython).
#
# Por que existe: o MicroPython compila o main.py inteiro de uma vez. Compilar os ~27 KB do firmware
# faz o heap do Python crescer tomando memoria do sistema (ESP-IDF), e ela nao volta. Sobra pouca
# memoria para o Wi-Fi e para o mbedTLS, e a verificacao do certificado falha com
# "The certificate is not correctly signed by the trusted CA" (falta de memoria, nao certificado ruim).
#
# Como funciona: o firmware fica INALTERADO no arquivo ceos_firmware.py (copia exata do main.py do
# repositorio). Este carregador le o arquivo linha a linha e compila um bloco de funcoes por vez,
# no mesmo namespace, liberando memoria entre os blocos. A verificacao TLS continua obrigatoria.
import gc

MEDIR = False  # True imprime a memoria livre do sistema antes e depois de carregar

if MEDIR:
    import esp32

    def _idf():
        i = esp32.idf_heap_info(esp32.HEAP_DATA)
        return "idf_livre=%d maior_bloco=%d" % (sum(x[1] for x in i), max(x[2] for x in i))

    print("[carregador] antes:", _idf())

_G = {"__name__": "ceos_firmware"}
_bloco = []
_tamanho = 0


def _compilar():
    global _bloco, _tamanho
    if _bloco:
        exec("".join(_bloco), _G)
        _bloco = []
        _tamanho = 0
        gc.collect()


with open("ceos_firmware.py") as _f:
    for _linha in _f:
        # So corta antes de um def/class/secao de nivel superior: nunca no meio de um comando.
        if _tamanho > 2500 and (_linha.startswith("def ") or _linha.startswith("class ") or _linha.startswith("# =====")):
            _compilar()
        _bloco.append(_linha)
        _tamanho += len(_linha)
_compilar()

if MEDIR:
    print("[carregador] firmware carregado:", _idf(), "gc_livre=%d" % gc.mem_free())

_G["iniciar"]()
