# Diagnóstico TLS no Wokwi (cópia descartável, sem credenciais)

O teste roda num projeto Wokwi **novo e não salvo**. Os projetos 480648856075158529 e 477515597045938177 não são
abertos nem alterados. O script só faz handshakes TLS e `GET /health`; não usa token, senha nem conta.

## Arquivos

| Arquivo | Uso |
|---|---|
| [`diagram.json`](diagram.json) | ESP32 sozinho, com MicroPython **v1.22.0** fixado (`"env": "micropython-20231227-v1.22.0"`) |
| [`../diagnostico_tls.py`](../diagnostico_tls.py) | Vai no lugar do `main.py` do projeto |
| [`diagram-circuito-completo.json`](diagram-circuito-completo.json) | Circuito original (DHT22, BMP180 e botão), com as mesmas conexões, e v1.22 fixado. Só para o Plano A, se o diagnóstico liberar |

## Passo a passo (cerca de 3 minutos)

1. Abra <https://wokwi.com/projects/new/micropython-esp32>. Não é preciso salvar o projeto.
2. Clique na aba **diagram.json**, apague todo o conteúdo e cole o conteúdo de `diagram.json` desta pasta.
3. Clique na aba **main.py**, apague todo o conteúdo e cole o conteúdo de `tools/diagnostico_tls.py`.
4. Clique no botão verde **▶ (Start the simulation)**.
5. Espere aparecer `=== fim do diagnostico: copie TODO o texto acima ===` no Serial Monitor. Leva de 1 a 2
   minutos, porque cada caso tenta até 3 vezes em falha de rede.
6. Clique dentro do Serial Monitor, selecione tudo (Ctrl+A), copie (Ctrl+C) e envie o texto.
7. **Segunda execução (MicroPython padrão, v1.28):** pare a simulação. No `diagram.json`, troque
   `"attrs": { "env": "micropython-20231227-v1.22.0" }` por `"attrs": {}`. Rode de novo e envie também esse texto.

## Como ler o resultado

| Casos | Conclusão |
|---|---|
| 6 (controle RSA-2048) **VERIFICADO**; 1 e 2 (Azure) **FALHOU etapa=TLS** | O ESP32 emulado não verifica a cadeia RSA-4096/SHA-384 da Azure. A limitação é do simulador. |
| 6 também falha em `etapa=TLS` | A verificação TLS do ESP32 emulado não funciona nem com cadeia RSA-2048. |
| `etapa=DNS` ou `etapa=TCP` | Problema de rede do `Wokwi-GUEST`. Repita mais tarde. |
| 3 e 4 (Vercel) com `MBEDTLS_ERR_SSL_FATAL_ALERT_MESSAGE` | A Vercel recusa o handshake da v1.22, como na referência abaixo. Uma rota pela Vercel não resolve. |
| 5 (negativo) **VERIFICADO** | A verificação não está ativa. Grave e informe: seria um defeito grave. |

## Referência fora do Wokwi (29/11/2026, mesmo script)

| Ambiente | Azure (1, 2) | Vercel (3, 4) | Negativo (5) | Controle (6) |
|---|---|---|---|---|
| MicroPython 1.22, porta Unix (mbedTLS em software) | verificado | **handshake recusado** (`FATAL_ALERT`) | recusado | verificado |
| MicroPython 1.28, porta Unix | verificado | verificado | recusado | verificado |
| CPython 3.13 | verificado | verificado | recusado | verificado |

O MicroPython verifica a cadeia Azure quando o mbedTLS roda em software. Se o Wokwi falhar nos casos 1 e 2, a
causa está na emulação do ESP32, não no firmware nem nos certificados.

## Resultado no Wokwi real (29/11/2026)

Executado por navegador automatizado, num projeto novo não salvo:

- **v1.22 e v1.28:** todos os casos deram o resultado esperado, inclusive a cadeia Azure verificada.
- **Com o heap inflado antes:** os casos RSA-4096 falharam, e o RSA-2048 passou.

A falha do firmware era falta de memória do sistema. Correção em [`../wokwi-plano-a`](../wokwi-plano-a).
