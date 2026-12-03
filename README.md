# ceos-mensageria — Ingestão IoT do CEOS

Mensageria e IoT do **CEOS — Calculadora Universal** (projeto integrador da Fatec Cotia). Uma estação
meteorológica ESP32 (simulada no Wokwi) mede temperatura, umidade e pressão. As medições passam por **Azure
Functions** e **Azure Queue Storage** e são gravadas no **MongoDB Atlas** pela
[LoginAPICeos](https://github.com/RHU4N/LoginAPICeos). Depois aparecem no painel "Meu IoT" da Web e do app
Android.

Este repositório contém:

- o firmware;
- as Functions (publicação e consumo da fila);
- o Terraform da infraestrutura IoT;
- os testes, incluindo uma pilha local completa com Azurite e um ESP32 simulado.

## Arquitetura

```mermaid
flowchart LR
    ESP["ESP32 + DHT22 + BMP180<br/>(Wokwi / MicroPython)"]
    subgraph Azure Functions
      HTTP["HTTP Trigger<br/>POST /api/iot/measurements"]
      TIMER["Timer Trigger<br/>despacho de comandos (15 s)"]
      CONS["Queue Trigger<br/>processar_medicao_ceos"]
    end
    Q[("Queue Storage<br/>ceos-iot-medicoes")]
    P[("ceos-iot-medicoes-poison")]
    API["LoginAPICeos<br/>/iot/internal/*"]
    DB[("MongoDB Atlas")]
    UI["Web e Android<br/>Meu IoT"]

    ESP -- "medições (HTTPS + credencial do dispositivo)" --> HTTP
    HTTP -- "evento JSON" --> Q
    Q --> CONS
    CONS -- "chave de serviço" --> API
    API --> DB
    CONS -. "5 falhas" .-> P
    TIMER -- "pedidos de leitura" --> API
    ESP -- "associação por código / comandos" --> API
    UI -- "REST autenticado" --> API
```

Não há MQTT nem Azure IoT Hub: a comunicação é HTTPS e a mensageria usa Azure Queue Storage. O RabbitMQ chegou a
ser estudado e foi substituído pelo Queue Storage; a decisão está em [docs/architecture.md](docs/architecture.md).

## Componentes

### Sensores e firmware

- Circuito: ESP32 DevKit C v4, **DHT22** (temperatura e umidade), **BMP180** (temperatura e pressão em hPa) e
  um botão de envio.
- [`firmware/wokwi-micropython`](firmware/wokwi-micropython): firmware **v2.2** em MicroPython.
  - Sem credencial, o ESP32 pede um código à LoginAPICeos e o mostra no Serial (`XXXX-XXXX`, válido por 10 min).
  - O usuário digita o código em **Meu IoT → Adicionar dispositivo**, e o dispositivo recebe sua credencial
    sozinho.
  - A credencial fica só na RAM, e o firmware sempre verifica o certificado TLS (raiz fixada e hostname). Não
    existe modo sem verificação. Falhas transitórias de rede têm novas tentativas.
  - No Wokwi, use o carregador de [`tools/wokwi-plano-a`](firmware/wokwi-micropython/tools/wokwi-plano-a), que evita
    a falta de memória ao compilar o firmware.
  - `sim/esp32_sim.py --producao` roda o mesmo `main.py` como **emissor virtual** contra o CEOS publicado, com o
    TLS do próprio firmware (alternativa ao Wokwi para demonstração).
  - Responde ao pedido de leitura feito no painel (`READ_ONCE`) e ao botão físico.
- [`firmware/esp32-ceos`](firmware/esp32-ceos): adaptação Arduino (C++) do mesmo circuito.
- [`firmware/wokwi-public-demo`](firmware/wokwi-public-demo): demonstração MicroPython **sem envio** de dados.

### Azure Functions (`functions/`, Node.js 22, modelo v4)

| Function | Gatilho | Papel |
|---|---|---|
| `iot_device_measurements` | HTTP `POST /api/iot/measurements` | Valida a credencial do dispositivo e o contrato v2, e publica o evento na fila |
| `registrar_leitura_ceos` | HTTP `POST /api/registrar-leitura` (Function Key) | Ingestão legada (contrato v1), mantida por compatibilidade |
| `processar_medicao_ceos` | Queue Trigger `ceos-iot-medicoes` | Normaliza as quatro medições e grava via `POST /iot/internal/measurements` da LoginAPICeos |
| `iot_command_dispatch` | Timer (a cada 15 s) | Prepara e despacha pedidos de leitura pendentes |

### Confiabilidade

- **Idempotência**: cada evento tem um `eventId` (UUID). A LoginAPICeos grava por índice único e upsert, então
  entregas duplicadas não duplicam medições. O consumidor só conclui depois de confirmar as quatro gravações.
- **Retentativas**: o host reprocessa a mensagem (`maxDequeueCount: 5`, `visibilityTimeout: 30s`, em
  [functions/host.json](functions/host.json)). Uma indisponibilidade temporária da API (por exemplo, `503`) é
  recuperada sem perda.
- **Fila poison**: depois de 5 falhas, a mensagem vai para `ceos-iot-medicoes-poison`. A inspeção é feita com
  `npm run poison:inspect`. O reprocessamento exige revisão e preserva o `eventId`. Detalhes em
  [docs/reliability.md](docs/reliability.md).

### Infraestrutura (`terraform/`)

Terraform (≥ 1.5, provedor `azurerm` 4.x) que descreve:

- Resource Group;
- Storage Account com a fila `ceos-iot-medicoes` e o contêiner de deploy;
- plano e Function App **Flex Consumption**;
- Log Analytics e Application Insights.

Os recursos já existem em produção (`rg-ceos-iot-v0kc1f`, `func-ceos-iot-v0kc1f`). **Não execute `apply`,
`destroy` ou `import`** sem planejamento: o state não está neste repositório. Modelo de variáveis:
[`terraform/terraform.tfvars.example`](terraform/terraform.tfvars.example).

## Execução e testes locais

Pré-requisitos:

- Node.js 22 ou superior;
- Python 3 (testes do firmware);
- o repositório [LoginAPICeos](https://github.com/RHU4N/LoginAPICeos) clonado **ao lado** deste, com `npm ci`
  (usado pelos testes de integração).

```bash
git clone https://github.com/RHU4N/ceos-mensageria.git
cd ceos-mensageria/functions
npm ci
npm run lint
npm test                      # testes unitários (node:test)
npm run test:integration      # Azure Functions (Core Tools) + Azurite + LoginAPICeos com MongoDB em memória
npm run test:firmware-e2e     # ESP32 simulado executando o main.py real contra a pilha local
cd ..
python -m unittest discover -s firmware/wokwi-micropython/tests
```

Resultados em 29/11/2026:

- testes unitários: 40 aprovados;
- integração local aprovada: idempotência, retentativa após `503`, fila poison após 5 tentativas,
  reprocessamento, contrato legado, fluxo v2 e isolamento multiusuário;
- E2E do firmware aprovado;
- firmware: 38 testes (os 5 de TLS real são pulados por padrão; com `CEOS_TLS_REAL=1`, 31/31 contra a produção,
  só com handshakes e `GET /health`).

O workflow `CI - Mensageria CEOS` executa os jobs `firmware-contract`, `unit` e `integration` em cada push e
pull request.

Para executar as Functions localmente com `func start`, use
[`functions/local.settings.example.json`](functions/local.settings.example.json) como modelo. Ele contém apenas
valores fictícios e aponta para o Azurite. O arquivo real `local.settings.json` está no `.gitignore`.

## Deploy

As Functions são empacotadas com dependências de produção e publicadas pelos scripts em
[`scripts/`](scripts):

- `package-functions.ps1` e `deploy-code.ps1` para publicar;
- `rollback-code.ps1` para reverter.

Os segredos (chave de serviço e conexão do Storage) ficam nas configurações da Function App, nunca no
repositório. Veja [docs/deployment.md](docs/deployment.md) e [docs/troubleshooting.md](docs/troubleshooting.md).

## Wokwi: causa encontrada e corrigida (29/11/2026)

- **Causa:** a falha de 28/11 (`The certificate is not correctly signed by the trusted CA`) era **falta de memória**
  no ESP32. O MicroPython compila o `main.py` de cerca de 27 KB de uma vez; o heap do Python cresce sobre a memória
  do sistema, e sobra pouco para o Wi-Fi e para o mbedTLS verificar a cadeia Azure (RSA-4096/SHA-384).
- **Provas, no Wokwi real:** o diagnóstico pequeno verifica a cadeia Azure nas versões v1.22 e v1.28. Inflar o heap
  antes reproduz a falha. A memória livre do sistema cai de cerca de 139 KB para cerca de 82 KB com o firmware
  carregado de uma vez.
- **Correção, sem alterar o firmware e sem desligar o TLS:**
  [`tools/wokwi-plano-a`](firmware/wokwi-micropython/tools/wokwi-plano-a). O firmware fica idêntico, salvo como
  `ceos_firmware.py`, e um `main.py` pequeno o compila em blocos. A memória fica em cerca de 139 KB.
- **Validado no Wokwi real (v1.22 e v1.28):** `TLS verificado (certificado e hostname).` e código de associação
  exibido.
- **Comprovado em produção (29/11/2026), Wokwi real com o circuito original:**
  - código exibido;
  - associação pela Web;
  - botão verde → `AZURE HTTP: 202` → fila → MongoDB, com 4 medições;
  - painel;
  - READ_ONCE pedido na Web e executado pelo ESP32 (`COMPLETED`);
  - ponto de orvalho;
  - desconexão e remoção.
- **Correções feitas durante o ensaio:**
  - Wi-Fi com até 3 tentativas de 30 s (PR #21);
  - botão por interrupção, para que toques não se percam durante um HTTPS de vários segundos (PR #22).
- **Wi-Fi:** o `Wokwi-GUEST` ainda falha às vezes, mesmo depois das 3 tentativas (1 de 2 simulações no ensaio).
  Nesse caso, reinicie a simulação. O emissor virtual (`sim/esp32_sim.py --producao`) continua como Plano B.
- **TLS sem verificação:** a proposta do PR #14 foi encerrada sem merge.
- **Hardware:** não houve teste com hardware físico. O mesmo limite de memória valeria numa placa com MicroPython.

## Documentação

- **Para quem usa o CEOS:** [Meu IoT: guia de uso](docs/GUIA_IOT_USUARIO.md) (simulador, ESP32, estados,
  reconexão e problemas comuns, sem detalhes técnicos).
- [ESP32 físico: Wi-Fi, associação e credencial após reiniciar](docs/ESP32_PROVISIONAMENTO.md) (registro de
  decisão e pendências).
- [Arquitetura](docs/architecture.md), [contrato de eventos](docs/event-contract.md) e
  [integração com o backend](docs/backend-integration.md).
- [Retentativas, poison e idempotência](docs/reliability.md).
- [Plataforma IoT multiusuário (US42)](docs/us42-platform.md) e [guia do circuito Wokwi](docs/wokwi-477515597045938177.md).
- [Backup do MongoDB](ops/mongo-backup/README.md).
- Evidências e relatórios das sprints em [`docs/`](docs), mantidos para rastreabilidade acadêmica.

## Equipe

Projeto Integrador VI — Fatec Cotia:

- Leonardo Torres
- Maurício Maia
- Rhuan Silva
- Vitor Bastos

## Licença

Este repositório não declara licença. Todos os direitos estão reservados aos autores.
