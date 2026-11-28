# Firmware Wokwi MicroPython v2.2 (ESP32 + DHT22 + BMP180)

Fluxo: **Wokwi ESP32 → Function `func-ceos-iot-v0kc1f` (`/api/iot/measurements`, v2) → fila `ceos-iot-medicoes` → Consumer → LoginAPI → MongoDB Atlas → CEOS (Vercel)**.

## v2.2 — associação por código (sem tokens para o usuário)

Ao iniciar sem credencial, o ESP32 chama `POST /iot/device/claim` e mostra no Serial um código como `K7P4-QX9M`.
O usuário abre **CEOS → Meu IoT → Adicionar dispositivo**, digita o código, confere modelo e sensores e confirma
(novo dispositivo ou "Reconectar" um existente, mantendo o histórico). O firmware consulta
`/iot/device/claim/poll` e recebe o `deviceToken`, que fica só na RAM. `config_ceos.py` deixa de ser necessário.
Modo legado: se `config_ceos.py` tiver um `DEVICE_ID` real, o firmware usa o fluxo antigo (token digitado no Serial).

Roteiro curto da demonstração: iniciar a simulação → esperar `TLS verificado` e o código → digitar o código no
CEOS → Serial mostra `ASSOCIADO COM SUCESSO!` → pressionar o botão verde → conferir medições no dashboard.
Após reiniciar a simulação, escolher "Reconectar" para manter o mesmo dispositivo e histórico.

## Qual projeto Wokwi é qual (verificado em 16/11/2026 por SHA-256 dos arquivos públicos)

| Projeto | Conteúdo | Uso |
|---|---|---|
| [480648856075158529](https://wokwi.com/projects/480648856075158529) | `main.py` novo (v2: pareamento pelo Serial, LoginAPI e Function de Rhuan), `config_ceos.py` com `DEVICE_ID`, `diagram.json` idêntico ao original | **Projeto em uso para a demonstração** — receber este `main.py` v2.2 e apagar `config_ceos.py` |
| [477515597045938177](https://wokwi.com/projects/477515597045938177) | `main.py` **original** (envia para o `api-pi-ceos-iot` legado com `?code=` público) | Legado — não usar; ver incidente B |
| [481951112674235393](https://wokwi.com/projects/481951112674235393) | Cópia de teste (28/11/2026): `main.py` deste repositório, `config_ceos.py` só com `SIMULADOR_TLS_SEM_VERIFICACAO = True`, `diagram.json` com MicroPython v1.22.0 fixado | Teste do modo simulador; ver "Limitação conhecida no Wokwi" |

Os dois são projetos distintos. O circuito (`diagram.json`) é o mesmo.

## O que mudou em relação ao `main.py` do 480648856075158529

1. **TLS verificado**: o `urequests` do MicroPython não verifica o certificado do servidor. A v2.1 usa `ssl.SSLContext` com `CERT_REQUIRED`, a raiz pública DigiCert Global Root G2 e verificação de hostname. **Autoteste no boot**: um handshake com uma raiz *errada* (ISRG Root X1) precisa falhar; se não falhar, o firmware bloqueia pareamento e envio (falha fechada).
2. **READ_ONCE**: consulta `GET /iot/device/commands` a cada 10 s, envia o ACK com o `leaseToken`, lê os 4 sensores e envia o evento com `requestId` + `leaseToken`. Se o mesmo pedido for reentregue (lease vencido), reutiliza os mesmos valores e o mesmo `eventId`.
3. **Retry limitado**: até 6 tentativas com o mesmo `eventId`; depois pausa até o botão ser pressionado (reenvia o mesmo evento, sem nova leitura).
4. Sem mudança em pinos, sensores, `sensorId`s, mensagens principais ou `diagram.json`.

Credenciais: na v2.2 ninguém digita token: o usuário só digita o **código temporário** (uso único, expira em 10 min) no CEOS, e o `deviceToken` fica **somente na RAM**. Nada de credencial em `main.py`, `config_ceos.py` ou `diagram.json` (os arquivos do plano Free são públicos). `DEVICE_ID` é identificador, não credencial.

## Testes locais (CPython, sem hardware)

```bash
python -m unittest discover -s firmware/wokwi-micropython/tests -v                 # 14 testes de lógica
CEOS_TLS_REAL=1 python -m unittest discover -s firmware/wokwi-micropython/tests -v  # + 5 testes TLS reais (só GET /health)
```

Limite: CPython valida a lógica e a cadeia TLS com a mesma raiz e o mesmo código, **não** o mbedTLS do ESP32. A comprovação no ESP32 é o autoteste do boot (linha `TLS verificado (certificado e hostname).` no Serial).

## Simulador ponta a ponta (sem Wokwi, sem produção)

`sim/esp32_sim.py` roda o `main.py` **original** num ESP32 simulado (Wi-Fi, DHT22, BMP180 e botão) e redireciona as URLs de produção para uma pilha local real: LoginAPICeos com Mongo em memória, Azure Functions (Core Tools) e Azurite (fila). Com o LoginAPICeos clonado ao lado deste repositório (ou `CEOS_BACKEND_ROOT`):

```bash
cd functions && npm ci && npm run test:firmware-e2e
```

O roteiro verifica: código exibido no Serial → usuário confirma pelas rotas da tela "Adicionar dispositivo" → firmware recebe a credencial (só RAM) → leitura pedida no painel (READ_ONCE) → HTTP 202 → fila → 4 medições gravadas e pedido `COMPLETED` → botão gera nova medição sem duplicar → painel mostra `CONECTADO` → "Desconectar" faz o firmware receber 401 e gerar um novo código. Roda no CI (job `integration`). A verificação TLS real fica com os testes acima, porque a pilha local usa HTTP.

## Limitação conhecida no Wokwi (verificada em 28/11/2026)

Teste no Wokwi real numa cópia do projeto ([481951112674235393](https://wokwi.com/projects/481951112674235393), `main.py` v2.2 com SHA-256 conferido, sem `config_ceos.py`). Usei só `GET /health` e handshakes; nada foi gravado no CEOS.

| MicroPython no Wokwi | Resultado |
|---|---|
| **v1.28.0** (padrão atual, sem `env` no `diagram.json`) | Nenhum HTTPS funciona, **nem sem verificação** (`CERT_NONE`, igual ao `urequests` da v2): `MBEDTLS_ERR_PK_INVALID_PUBKEY` nos dois hosts Azure; example.com trava; google.com dá timeout. Com a raiz correta o handshake trava e numa execução gerou erro fatal com reboot. Por isso o fluxo antigo com token também deixou de funcionar. |
| **v1.22.0** (`"attrs": { "env": "micropython-20231227-v1.22.0" }` na `board-esp32-devkit-c-v4`) | HTTPS sem verificação funciona (`urequests` → `HTTP 200`, com falhas de rede intermitentes). Com verificação, o firmware para em `Falha TLS com a raiz correta: The certificate is not correctly signed by the trusted CA`, tanto com a DigiCert Global Root G2 quanto com o certificado cruzado "Microsoft TLS RSA Root G2" como âncora. |

A cadeia servida (`*.azurewebsites.net` → `Microsoft TLS G2 RSA CA OCSP 16/02` → `Microsoft TLS RSA Root G2` cruzado pela DigiCert Global Root G2, toda em `sha384WithRSAEncryption`, intermediários RSA 4096) valida com OpenSSL (`openssl verify` → `OK`) e nos testes CPython. A falha não está na cadeia nem na lógica do `main.py`. A hipótese mais provável (não comprovada) é que a verificação de assinaturas RSA-4096/SHA-384 no mbedTLS do ESP32 emulado falhe. Consequência: **no Wokwi atual, a v2.2 com TLS verificado não completa o pareamento**. O autoteste negativo (raiz errada) continua recusando corretamente. Como o projeto usa somente o Wokwi, a demonstração depende do modo simulador abaixo.

**Modo simulador (opcional, desligado por padrão).** Com `SIMULADOR_TLS_SEM_VERIFICACAO = True` (valor literal) em `config_ceos.py` **e** a rede conectada sendo `Wokwi-GUEST`, o firmware abre o HTTPS sem verificar certificado e mostra no Serial `!!! ATENCAO: TLS NAO VERIFICADO (somente simulador Wokwi) !!!`. Em outra rede a flag é ignorada e o autoteste verificado roda normalmente. Cobertura: `TesteModoSimulador` em `tests/test_firmware.py`. Também foram adicionadas novas tentativas para falhas transitórias de rede: `/health` do autoteste (3×) e pedido do código (5×).

**Rede do Wokwi em 28/11/2026.** Com o modo simulador e o v1.22.0, o `/health` passou na 2ª tentativa, mas todas as 5 tentativas de `POST /iot/device/claim` falharam com `OSError 116/16/113`. Num REPL em seguida, 6 de 6 `GET /health` deram `OSError 16` (EBUSY). O gateway público do Wokwi (`Wokwi-GUEST`) estava instável. O mesmo firmware passou de ponta a ponta no simulador local (`npm run test:firmware-e2e`).

## ESP32 física (fora do escopo atual)

O projeto roda **somente no Wokwi**; não há placa física. Por isso a demonstração usa o modo simulador (seção acima) e a hipótese de que a recusa da cadeia é só do emulador fica sem confirmação em hardware. Se um dia houver placa, o roteiro abaixo confirma a verificação TLS (DigiCert Global Root G2, RSA-4096/SHA-384 na cadeia) no hardware real.

1. Gravar o MicroPython oficial para ESP32 (v1.22 ou mais novo) e montar o circuito (DHT22 GPIO15, BMP180 SDA21/SCL22, botão GPIO5 com pull-up).
2. Criar `config_ceos.py` **somente na placa** com `WIFI_SSID` e `WIFI_SENHA`, **sem** `SIMULADOR_TLS_SEM_VERIFICACAO` e sem `DEVICE_ID`. Ele está no `.gitignore`; não publique.
3. Copiar `main.py`, `bmp180.py` e `config_ceos.py` (ex.: `mpremote cp main.py bmp180.py config_ceos.py :` e depois `mpremote reset`).
4. No Serial (`mpremote repl`), aprovar somente com **`TLS verificado (certificado e hostname).`**. Seguir os passos 3 a 8 do roteiro abaixo.
5. Resultado esperado se a hipótese estiver certa: `TLS verificado` na placa física. Se aparecer `Falha TLS com a raiz correta`, a limitação também existe no hardware: registrar e reabrir a análise da cadeia.

## Roteiro manual da demonstração (Wokwi real)

Pré-requisito: conta CEOS própria. Não é preciso cadastrar o dispositivo antes.

1. No projeto **480648856075158529**, substituir o conteúdo de `main.py` por este arquivo e **apagar `config_ceos.py`** (com um `DEVICE_ID` real o firmware entra no modo legado de token). Não alterar `diagram.json` nem `bmp180.py`. **Wokwi em 28/11/2026:** com TLS verificado o pareamento não completa (ver "Limitação conhecida no Wokwi"). Para a demonstração no simulador, use o projeto 481951112674235393, que já tem o `config_ceos.py` com o modo simulador e o MicroPython v1.22.0 fixado, e registre a limitação.
2. Iniciar a simulação. No Serial, esperar `Wi-Fi conectado!`, `Horario sincronizado (NTP).` e **`TLS verificado (certificado e hostname).`**. Se aparecer `TLS INSEGURO` ou `Falha TLS`, **parar**. No modo simulador, o esperado é o aviso `TLS NAO VERIFICADO (somente simulador Wokwi)` seguido de `Conexao HTTPS aberta SEM verificacao (modo simulador).`.
3. O Serial mostra **ASSOCIAR ESTE DISPOSITIVO** e um código como `K7P4-QX9M`. No CEOS (Vercel ou app), **Meu IoT → Adicionar dispositivo**, digitar o código, conferir modelo e sensores e confirmar (**Novo dispositivo**, ou **Reconectar** um existente para manter o histórico). Esperado no Serial: `ASSOCIADO COM SUCESSO!` e `DISPOSITIVO PRONTO!`. Se o código expirar (10 min), o firmware gera outro, até 3 vezes.
4. Ajustar os sensores no Wokwi (ex.: 24,16 °C / 60,16 %) e **pressionar o botão verde**. Esperado: 4 leituras no Serial, `AZURE HTTP: 202` e o `EventId`.
5. **202 não é persistência.** No CEOS, abrir o painel do dispositivo e confirmar as 4 medições com o mesmo horário; o cartão do dispositivo mostra **Conectado**.
6. READ_ONCE: no painel, **Solicitar leitura**. O comando passa pelo despacho (timer de 15 s) e pelo polling do dispositivo (10 s); no Wokwi cada HTTPS leva vários segundos (em produção, COMPLETED entre 55 s e 90 s). O Serial mostra `READ_ONCE recebido. RequestId: …` e depois `AZURE HTTP: 202`.
7. Evidências (sem segredos): Serial (`TLS verificado`, código, `ASSOCIADO`, `EventId`, `RequestId`, `202`) e painel com as medições e o pedido COMPLETED. O código é de uso único e expira: pode aparecer na captura.
8. Ao final, **Desconectar** no CEOS: o Serial mostra `Credencial recusada…` e um novo código. Para usar de novo, digite o novo código e escolha **Reconectar**.
