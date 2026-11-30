# Plano A: firmware v2.2 no Wokwi, com TLS verificado

## Por que este carregador existe

Em 28/11/2026, o firmware v2.2 colado como `main.py` no Wokwi falhava em `Falha TLS com a raiz correta: The
certificate is not correctly signed by the trusted CA`. Em 29/11, o diagnóstico no Wokwi real mostrou a causa:
**falta de memória**, não certificado nem emulador.

- O MicroPython do ESP32 compila o `main.py` inteiro de uma vez. Para os cerca de 27 KB do firmware, o heap do
  Python cresce tomando memória do sistema (ESP-IDF), e essa memória não volta.
- A memória livre do sistema cai de cerca de 139 KB (maior bloco de 110 KB) para cerca de 82 KB (maior bloco de
  55 KB). Isso não basta para a verificação RSA-4096/SHA-384 da cadeia Azure no mbedTLS, e às vezes nem para o
  Wi-Fi.
- Prova: o `tools/diagnostico_tls.py`, que é pequeno, verifica a cadeia Azure no mesmo Wokwi (v1.22 e v1.28).
  Quando o heap do Python é inflado artificialmente antes, ele passa a falhar do mesmo jeito.
- Uma placa física com o mesmo MicroPython teria o mesmo problema.

**Correção sem alterar o firmware:** o firmware fica **idêntico** ao `main.py` do repositório, mas salvo como
`ceos_firmware.py`. O `main.py` deste diretório é um carregador pequeno: lê o firmware linha a linha e compila um
bloco de funções por vez, no mesmo namespace. A memória do sistema fica em cerca de 139 KB, e o TLS verificado
passa. Não existe nenhum modo sem verificação.

Validado no Wokwi real (29/11/2026, MicroPython v1.22.0 e v1.28.0, circuito original): `Wi-Fi conectado!`,
`Horario sincronizado (NTP).`, **`TLS verificado (certificado e hostname).`** e `ASSOCIAR ESTE DISPOSITIVO`.

**Ensaio completo em produção (29/11/2026, v1.22):**
- associação pela Web;
- botão verde → `AZURE HTTP: 202`;
- 4 medições no MongoDB em cerca de 4 s (DHT22 24,0 °C / 40 %, BMP180 24,0 °C / 1013,23 hPa);
- READ_ONCE recebido pelo ESP32 em cerca de 18 s e `COMPLETED` em cerca de 44 s;
- ponto de orvalho de 9,56 °C (igual na MathAPI);
- Desconectar (o Serial mostra `Credencial recusada`) e Remover.

## Montar o projeto no Wokwi (cerca de 5 minutos)

Use um projeto **novo**, ou uma cópia; não sobrescreva os projetos antigos.

1. Abra <https://wokwi.com/projects/new/micropython-esp32>. Se quiser guardar o projeto, entre na sua conta e clique
   em **Save**.
2. Aba **main.py**: apague tudo e cole este arquivo,
   [`tools/wokwi-plano-a/main.py`](main.py).
3. Clique na **setinha ▾ ao lado das abas → New file...**, digite `ceos_firmware.py` e cole o **firmware**,
   [`firmware/wokwi-micropython/main.py`](../../main.py), sem alterar nada.
4. **▾ → New file...**, digite `bmp180.py` e cole o driver,
   [`firmware/wokwi-public-demo/bmp180.py`](../../../wokwi-public-demo/bmp180.py), que é o mesmo do projeto
   original (SHA-256 `c98d9c91…`).
5. Aba **diagram.json**: apague tudo e cole o
   [`diagram-circuito-completo.json`](../wokwi-diagnostico/diagram-circuito-completo.json): circuito original
   (DHT22 no GPIO15, BMP180 no I2C 21/22, botão no GPIO5) com MicroPython v1.22 fixado. Também funciona sem o
   `"env"`, com a v1.28.
6. Clique em **▶**. No Serial, espere:
   - `Wi-Fi conectado!`
   - `Horario sincronizado (NTP).`
   - **`TLS verificado (certificado e hostname).`**
   - `ASSOCIAR ESTE DISPOSITIVO` e um código `XXXX-XXXX`
7. No CEOS: **Meu IoT → Adicionar dispositivo**, digite o código, clique em **Continuar** e depois em **Associar
   dispositivo**. No Serial, aparecem `ASSOCIADO COM SUCESSO!` e `DISPOSITIVO PRONTO!`.
8. Clique no **botão verde** do circuito para enviar as medições. Os valores vêm dos sensores do Wokwi: clique no
   DHT22 ou no BMP180 para mudar os valores. Espere `AZURE HTTP: 202`.

O firmware tenta o Wi-Fi até 3 vezes, 30 s cada (`Wi-Fi: nova tentativa 2 de 3`). Se ainda assim aparecer
`Wi-Fi indisponivel.`, pare e inicie a simulação de novo: o gateway público `Wokwi-GUEST` às vezes falha (1 de 2
simulações no ensaio). O botão verde é lido por interrupção, então um clique normal basta, mesmo enquanto o
firmware está no meio de uma conexão HTTPS.

Para ver a memória, troque `MEDIR = False` por `MEDIR = True` no carregador. Ele imprime `idf_livre` e
`maior_bloco` antes e depois de carregar o firmware.
