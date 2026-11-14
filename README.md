# CEOS Mensageria

Serviço de ingestão de medições IoT do CEOS. Uma Azure Function HTTP em Node.js recebe leituras do ESP32/Wokwi, valida os valores e publica um evento na Azure Queue Storage `ceos-iot-medicoes`.

O objetivo é separar a recepção das medições do processamento posterior. **O consumidor da fila, a integração com LoginAPICeos e a persistência no MongoDB ainda estão pendentes.** HTTP `202` não confirma gravação no banco.

A infraestrutura Azure já foi criada com Terraform no Azure Cloud Shell. Este repositório organiza o código e a configuração utilizada. O estado permanece na pasta original do Cloud Shell: não reconstrua um estado local nem copie estados ou credenciais para cá.

## Tecnologias

- Node.js 22 no runtime Azure; pacote local exige Node.js >= 22.
- Azure Functions, modelo de programação v4 (`@azure/functions`).
- Azure Queue Storage e Azure Functions Flex Consumption em Linux.
- Terraform >= 1.5, AzureRM >= 4.73.0 e < 5.0.0, Random ~> 3.0.
- Testes nativos com `node:test` e `node:assert/strict`.
- Bash, Azure CLI e zip para publicação futura.

## Arquitetura

```mermaid
flowchart LR
    ESP[ESP32 / Wokwi] -->|POST HTTPS + Function key| HTTP[Function registrar_leitura_ceos]
    HTTP -->|Evento JSON| QUEUE[Azure Queue: ceos-iot-medicoes]
    QUEUE -.->|Pendente| CONSUMER[Consumidor da fila]
    CONSUMER -.->|Integração autenticada pendente| API[LoginAPICeos]
    API -.->|Persistência pendente neste fluxo| DB[(MongoDB)]
```

As setas contínuas representam o fluxo implementado no código; as tracejadas representam a evolução prevista. Detalhes em [docs/architecture.md](docs/architecture.md).

## Estrutura

```text
ceos-mensageria/
├── functions/
│   ├── src/
│   │   ├── functions/registrarLeitura.js
│   │   └── normalizeWeatherReading.js
│   ├── test/normalizeWeatherReading.test.js
│   ├── host.json
│   └── package.json
├── terraform/
│   ├── .terraform.lock.hcl
│   ├── main.tf
│   ├── variables.tf
│   ├── versions.tf
│   ├── outputs.tf
│   └── terraform.tfvars.example
├── scripts/deploy.sh
├── docs/architecture.md
├── .gitattributes
├── .gitignore
└── README.md
```

O pacote original não inclui `package-lock.json`. Caso um lock seja gerado e revisado, versione-o e use `npm ci` para instalações reproduzíveis. `.terraform.lock.hcl` também deve ser preservado quando gerado por uma inicialização segura.

O lock Terraform foi gerado nesta validação local (AzureRM 4.81.0 e Random 3.9.1). Ele não foi comparado com o ambiente do Cloud Shell e não deve substituir o lock operacional sem revisão.

## Function HTTP

Endpoint: `POST /api/registrar-leitura`. Nome registrado: `registrar_leitura_ceos`. Na Azure, o nível `function` exige Function key; envie-a pelo cabeçalho `x-functions-key`, sem gravá-la no código ou em URLs compartilhadas.

Exemplo de corpo sem credenciais:

```json
{
  "deviceId": "ESP32-02",
  "temperatura_dht22": 24.5,
  "umidade": 61.2,
  "temperatura_bmp180": 25.3,
  "pressao_hpa": 1013.8
}
```

Os quatro valores são obrigatórios, numéricos e finitos. `deviceId` é opcional, assume `wokwi-esp32-001` e deve ter entre 1 e 64 caracteres quando informado. O código atual não valida faixas físicas dos sensores.

A normalização gera `eventId` UUID, `schemaVersion: 1`, `deviceId`, timestamp UTC e quatro medições com sensor, tipo, valor, unidade e `idempotencyKey`. Cada chave combina UUID e campo de origem. Um novo POST gera outro UUID; ainda não existe deduplicação de reenvios do dispositivo.

- `400`: JSON inválido ou dados rejeitados pela normalização.
- `202`: resposta com `status: "queued"`, `eventId` e `quantity: 4`; o runtime efetiva a publicação pelo output binding.

O binding usa o nome literal `ceos-iot-medicoes` e a configuração `AzureWebJobsStorage`. O Terraform define também `CEOS_QUEUE_NAME`, mas o código atual não lê essa variável. Esse comportamento foi preservado.

## Terraform e infraestrutura existente

Os arquivos em `terraform/` descrevem Resource Group, Storage Account Standard LRS, fila, container privado de deployment, plano FC1 e Function App Node.js 22. Application Insights e Log Analytics são opcionais, controlados por `enable_monitoring`, com padrão `false`.

`location` tem padrão `eastus2` e aceita `centralus`, `eastus2`, `mexicocentral`, `canadacentral` e `northcentralus`. Os outputs incluem nomes dos recursos, URL base, rota HTTP e indicação de monitoramento. Não há backend remoto declarado; o estado operacional existente permanece no Cloud Shell.

Mover os arquivos para `terraform/` não altera os endereços dos recursos. Esta preparação não executa `apply`, `destroy`, `import`, `refresh`, plano ou deploy. Manutenções futuras devem partir da pasta e do estado existentes, sob revisão específica.

## Ambiente local e testes

Na raiz, com Node.js >= 22 e npm:

```powershell
cd functions
npm install
npm test
node --check src/normalizeWeatherReading.js
node --check src/functions/registrarLeitura.js
cd ..
```

Os cinco testes existentes cobrem normalização, `deviceId` informado, valor ausente, números não finitos e corpo inválido. Executam sem Azure, MongoDB, emulador ou credenciais; não verificam entrega real à fila.

Na preparação deste repositório, os cinco testes passaram em Node.js 24.15.0. A sintaxe JavaScript, os JSONs, a sintaxe Bash e a validação Terraform também passaram. A execução no runtime Node.js 22 da Azure ainda requer uma validação futura específica.

Para executar o host local futuramente, instale Azure Functions Core Tools v4 e configure `functions/local.settings.json` (ignorado pelo Git), com `FUNCTIONS_WORKER_RUNTIME=node` e `AzureWebJobsStorage` apontando para um emulador local configurado, como Azurite. Mantenha o emulador em execução e assegure que o host tenha suporte ao binding de Storage Queue. Execute `func start` em `functions/`. O host local normalmente não exige Function key. Não copie credenciais Azure para arquivos versionados.

Validação Terraform sem provisionamento:

```powershell
terraform -chdir=terraform fmt -check
terraform -chdir=terraform init -backend=false
terraform -chdir=terraform validate
```

A inicialização baixa providers e cria artefatos locais, sem reconstruir o estado operacional. Não execute comandos de gerenciamento de recursos nesta cópia. `terraform.tfvars.example` é uma referência sem segredos, não uma solicitação para recriar recursos.

## Deploy futuro

`scripts/deploy.sh` publica código em uma Function App existente. **Não foi executado nesta preparação.** Requer Bash, Azure CLI autenticada, Terraform, zip e autorização para publicação.

Em uma sessão futura no Cloud Shell, na raiz deste checkout e com acesso à pasta original que contém o estado existente:

```bash
export CEOS_TERRAFORM_DIR="/caminho/da/pasta-original-com-estado"
bash scripts/deploy.sh
```

O script lê `resource_group_name` e `function_app_name` com `terraform output` nessa pasta. Empacota `functions/host.json`, `functions/package.json` e `functions/src/`, e solicita remote build via Azure CLI. O ZIP fica na raiz, ignorado pelo Git. O caminho explícito evita depender de um estado local inexistente após a reorganização. Não execute o script durante a organização ou validação do repositório.

## Segurança e versionamento

Destino: repositório privado `RHU4N/ceos-mensageria`. Revise os arquivos antes de cada commit. Não versione Function keys, tokens, connection strings, `.env`, `local.settings.json`, estados, planos, variáveis reais, `.terraform/` ou `node_modules/`.

O `.gitignore` exclui esses arquivos, credenciais e temporários; ele não inspeciona conteúdo. Segredos inseridos em código ou documentação também precisam ser removidos antes do staging. O exemplo `terraform.tfvars.example` e locks revisados permanecem versionáveis. Não use JWT fixo de usuário no firmware nem publique chaves em sketches Wokwi.

## Concluído e próximas etapas

Concluído no código: endpoint HTTP, validação das quatro medições, normalização, output binding para Azure Queue e testes unitários. A infraestrutura já foi criada no Cloud Shell, conforme o contexto operacional; esta preparação não audita o ambiente Azure.

Pendente: consumidor da fila, integração autenticada com LoginAPICeos, autorização de dispositivos por usuário/projeto, persistência no MongoDB, idempotência entre reenvios, tratamento de falhas/retries e testes de integração. Está prevista a reutilização de `IoTUseCases` e da collection `iot-measurements`, a confirmar no contrato da LoginAPICeos. Nenhuma dessas funcionalidades foi implementada nesta etapa.
