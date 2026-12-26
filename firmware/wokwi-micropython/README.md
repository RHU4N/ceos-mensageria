# Firmware Wokwi MicroPython v2.2 (ESP32 + DHT22 + BMP180)

Fluxo atual (desde 26/12/2026): **Wokwi ESP32 → `ceos-iot.vercel.app/api/iot/measurements` → Vercel Queues → consumidor → LoginAPI → MongoDB Atlas → CEOS**.

## Atualizar o projeto Wokwi em uso

No projeto [482083225679215617](https://wokwi.com/projects/482083225679215617), entre com a conta dona, abra
**`ceos_firmware.py`**, substitua todo o conteúdo pelo [`main.py`](main.py) desta pasta e salve. **Não** altere o
`main.py` do Wokwi: ele é o carregador que evita falta de memória na verificação TLS. A raiz fixada agora é a
GTS Root R1. Este procedimento foi executado no simulador em 26/12/2026, sem salvar o projeto: TLS, associação
por código, botão verde e leitura sob demanda funcionaram. As seções abaixo que citam Azure são históricas.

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

## Emissor virtual contra o CEOS publicado (alternativa ao Wokwi)

Roda o **mesmo `main.py`** em CPython, com o hardware simulado (Wi-Fi, DHT22, BMP180 e botão), mas com a rede e o TLS **do próprio firmware**: raiz DigiCert fixada, hostname verificado e autoteste negativo. Fala com o CEOS publicado, usando a associação por código e sem nenhuma credencial no código.

```bash
cd firmware/wokwi-micropython
python -u -I sim/esp32_sim.py --producao . --somente-tls   # só o autoteste TLS (GET /health), não grava nada
python -u -I sim/esp32_sim.py --producao .                 # demonstração: código no terminal, ENTER = botão verde
```

O modo completo **grava dados reais** na conta que confirmar o código (dispositivo, medições, histórico). Use a sua conta de demonstração. Para encerrar o vínculo, use "Desconectar" no CEOS. Os valores dos sensores são fixos: 24,6 °C e 61,3 % no DHT22; 25,1 °C e 1013,25 hPa no BMP180.

## Wokwi: falta de memória, não certificado (diagnóstico de 29/11/2026)

**Sintoma (28/11, PR #14):** colado como `main.py`, o firmware falhava em `Falha TLS com a raiz correta: The
certificate is not correctly signed by the trusted CA`. Às vezes também falhavam o Wi-Fi ou o HTTPS na v1.28.

**Diagnóstico no Wokwi real** (navegador automatizado, projeto novo não salvo, sem credenciais):

| Teste | Resultado |
|---|---|
| `tools/diagnostico_tls.py` (pequeno), v1.22 e v1.28 | Wi-Fi, NTP e **cadeia Azure verificada**; `/health` 200; raiz errada recusada |
| Mesmo diagnóstico, com o heap do Python inflado antes | Memória do sistema de 139 KB → 84 KB; Azure (RSA-4096) **falha** com "not correctly signed"; Vercel (RSA-2048) passa; depois, `abort()` |
| Firmware como `main.py` (27 KB) | "not correctly signed" ou Wi-Fi indisponível; com medição, memória do sistema de 144 KB → 82 KB (maior bloco de 55 KB) |
| Firmware **inalterado** como `ceos_firmware.py` + carregador [`tools/wokwi-plano-a/main.py`](tools/wokwi-plano-a/main.py), v1.22 e v1.28 | memória do sistema em 139 KB (maior bloco de 110 KB); **`TLS verificado (certificado e hostname).`** e código exibido |

**Causa:** o MicroPython do ESP32 compila o `main.py` inteiro de uma vez. Para cerca de 27 KB, o heap do Python cresce
tomando memória do ESP-IDF, e essa memória não volta. O mbedTLS e o Wi-Fi alocam dessa mesma memória, e a
verificação RSA-4096/SHA-384 da cadeia Azure falha por falta dela; o mbedTLS relata isso como "not correctly
signed". Não é defeito do emulador nem da cadeia, e uma placa física com o mesmo MicroPython teria o mesmo
limite. A hipótese anterior, de RSA-4096 não suportado pelo emulador, foi descartada.

**Correção:** [`tools/wokwi-plano-a`](tools/wokwi-plano-a), com o passo a passo. O firmware não muda, a verificação
TLS continua obrigatória, e não há modo sem verificação. O teste `TesteCarregadorWokwi` garante que a compilação
em blocos produz exatamente as mesmas funções e constantes do firmware.

O diagnóstico [`tools/diagnostico_tls.py`](tools/diagnostico_tls.py) e o passo a passo de
[`tools/wokwi-diagnostico`](tools/wokwi-diagnostico) continuam disponíveis.

## Roteiro manual da demonstração (Wokwi real)

Pré-requisito: conta CEOS própria. Não é preciso cadastrar o dispositivo antes.

1. Montar o projeto conforme [`tools/wokwi-plano-a`](tools/wokwi-plano-a): carregador em `main.py`, este firmware **inalterado** em `ceos_firmware.py`, mais `bmp180.py` e o circuito original. **Sem `config_ceos.py`**: com um `DEVICE_ID` real, o firmware entra no modo legado de token. Colar o firmware direto como `main.py` esgota a memória do ESP32 e faz o TLS falhar.
2. Iniciar a simulação. No Serial, esperar `Wi-Fi conectado!`, `Horario sincronizado (NTP).` e **`TLS verificado (certificado e hostname).`** — se aparecer `TLS INSEGURO` ou `Falha TLS`, **parar**. Com o carregador, este passo foi aprovado no Wokwi real em 29/11/2026 (v1.22 e v1.28).
3. O Serial mostra **ASSOCIAR ESTE DISPOSITIVO** e um código como `K7P4-QX9M`. No CEOS (Vercel ou app), **Meu IoT → Adicionar dispositivo**, digitar o código, conferir modelo e sensores e confirmar (**Novo dispositivo**, ou **Reconectar** um existente para manter o histórico). Esperado no Serial: `ASSOCIADO COM SUCESSO!` e `DISPOSITIVO PRONTO!`. Se o código expirar (10 min), o firmware gera outro, até 3 vezes.
4. Ajustar os sensores no Wokwi (ex.: 24,16 °C / 60,16 %) e **pressionar o botão verde**. Esperado: 4 leituras no Serial, `AZURE HTTP: 202` e o `EventId`.
5. **202 não é persistência.** No CEOS, abrir o painel do dispositivo e confirmar as 4 medições com o mesmo horário; o cartão do dispositivo mostra **Conectado**.
6. READ_ONCE: no painel, **Solicitar leitura**. O comando passa pelo despacho (timer de 15 s) e pelo polling do dispositivo (10 s); no Wokwi cada HTTPS leva vários segundos (em produção, COMPLETED entre 55 s e 90 s). O Serial mostra `READ_ONCE recebido. RequestId: …` e depois `AZURE HTTP: 202`.
7. Evidências (sem segredos): Serial (`TLS verificado`, código, `ASSOCIADO`, `EventId`, `RequestId`, `202`) e painel com as medições e o pedido COMPLETED. O código é de uso único e expira: pode aparecer na captura.
8. Ao final, **Desconectar** no CEOS: o Serial mostra `Credencial recusada…` e um novo código. Para usar de novo, digite o novo código e escolha **Reconectar**.
