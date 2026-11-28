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
| [480648856075158529](https://wokwi.com/projects/480648856075158529) | `main.py` novo (v2: pareamento pelo Serial, LoginAPI e Function de Rhuan), `config_ceos.py` com `DEVICE_ID`, `diagram.json` idêntico ao original | **Projeto em uso para a demonstração** — receber este `main.py` v2.1 |
| [477515597045938177](https://wokwi.com/projects/477515597045938177) | `main.py` **original** (envia para o `api-pi-ceos-iot` legado com `?code=` público) | Legado — não usar; ver incidente B |

Os dois são projetos distintos. O circuito (`diagram.json`) é o mesmo.

## O que mudou em relação ao `main.py` do 480648856075158529

1. **TLS verificado**: o `urequests` do MicroPython não verifica o certificado do servidor. A v2.1 usa `ssl.SSLContext` com `CERT_REQUIRED`, a raiz pública DigiCert Global Root G2 e verificação de hostname. **Autoteste no boot**: um handshake com uma raiz *errada* (ISRG Root X1) precisa falhar; se não falhar, o firmware bloqueia pareamento e envio (falha fechada).
2. **READ_ONCE**: consulta `GET /iot/device/commands` a cada 10 s, envia o ACK com o `leaseToken`, lê os 4 sensores e envia o evento com `requestId` + `leaseToken`. Se o mesmo pedido for reentregue (lease vencido), reutiliza os mesmos valores e o mesmo `eventId`.
3. **Retry limitado**: até 6 tentativas com o mesmo `eventId`; depois pausa até o botão ser pressionado (reenvia o mesmo evento, sem nova leitura).
4. Sem mudança em pinos, sensores, `sensorId`s, mensagens principais ou `diagram.json`.

Credenciais: o token de pareamento é **digitado no Serial** (uso único, expira em 15 min) e o `deviceToken` fica **somente na RAM**. Nada de credencial em `main.py`, `config_ceos.py` ou `diagram.json` (os arquivos do plano Free são públicos). `DEVICE_ID` é identificador, não credencial.

## Testes locais (CPython, sem hardware)

```bash
python -m unittest discover -s firmware/wokwi-micropython/tests -v                 # 14 testes de lógica
CEOS_TLS_REAL=1 python -m unittest discover -s firmware/wokwi-micropython/tests -v  # + 5 testes TLS reais (só GET /health)
```

Limite: CPython valida a lógica e a cadeia TLS com a mesma raiz e o mesmo código, **não** o mbedTLS do ESP32. A comprovação no ESP32 é o autoteste do boot (linha `TLS verificado (certificado e hostname).` no Serial).

## Roteiro manual da demonstração (Wokwi real)

Pré-requisitos: conta CEOS própria; dispositivo cadastrado em **Meus dispositivos** com os 4 sensores `dht22-temperatura`, `dht22-umidade`, `bmp180-temperatura`, `bmp180-pressao` e com "leitura sob demanda" habilitada (para READ_ONCE).

1. No projeto **480648856075158529**, substituir o conteúdo de `main.py` por este arquivo. Não alterar `diagram.json` nem `bmp180.py`. Conferir que `config_ceos.py` contém apenas `DEVICE_ID = "<id do cadastro>"`.
2. Iniciar a simulação. No Serial, esperar: `Wi-Fi conectado!`, `Horario sincronizado (NTP).` e **`TLS verificado (certificado e hostname).`** — se aparecer `TLS INSEGURO` ou `Falha TLS`, **parar**: não digitar token.
3. No CEOS (Vercel), **Meus dispositivos → Rotacionar credencial** para gerar um token **novo** (não reutilizar tokens divulgados). Colar no Serial em até 15 min. Esperado: `PAREADO COM SUCESSO!`.
4. Ajustar os sensores no Wokwi (ex.: 24,16 °C / 60,16 %) e **pressionar o botão verde**. Esperado: 4 leituras no Serial, `AZURE HTTP: 202` e o `EventId`.
5. **202 não é persistência.** No CEOS, abrir o dashboard IoT do dispositivo e confirmar as 4 medições com o mesmo horário; abrir o histórico.
6. READ_ONCE: no dashboard, **Solicitar leitura**. O comando passa pelo despacho (timer de 15 s) e pelo polling do dispositivo (10 s); no Wokwi, cada HTTPS leva vários segundos. Em produção (16/11) o dispositivo pegou o comando entre 31 s e 74 s e a solicitação chegou a **COMPLETED** entre 55 s e 90 s. O Serial mostra `READ_ONCE recebido. RequestId: …` e depois `AZURE HTTP: 202`. Desde o LoginAPICeos #19 o lease é de 120 s e o prazo total de 300 s.
7. Evidências (sem segredos): captura do Serial (mostrando `TLS verificado`, `EventId`, `RequestId`, `202`), captura do dashboard com as medições e do pedido COMPLETED, horário. **Não** capturar o momento em que o token é digitado.
8. Encerrar a simulação. Para revogar ao final: **Rotacionar credencial** ou **Revogar** no CEOS (o `deviceToken` anterior deixa de valer na hora).

Se o Serial não aceitar entrada, o `input()` do MicroPython está aguardando: clique no painel do Serial antes de colar.
