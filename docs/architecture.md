# Arquitetura do CEOS Mensageria

## Fluxo implementado

1. ESP32/Wokwi envia JSON por POST para `/api/registrar-leitura`.
2. A Function `registrar_leitura_ceos`, com `authLevel: function`, lê o corpo e chama `normalizeWeatherReading`.
3. A normalização exige quatro números finitos e cria um evento com quatro medições, UUID e timestamp UTC.
4. O handler configura o output binding com o evento serializado e retorna `202`. O runtime efetiva a saída na fila `ceos-iot-medicoes` usando `AzureWebJobsStorage`.

Um `202` não representa persistência no MongoDB. JSON inválido ou falha de validação retorna `400`. Não há consumidor registrado no código atual. O diagrama está no [README](../README.md#arquitetura).

## Componentes

`functions/src/functions/registrarLeitura.js` registra endpoint e binding. `functions/src/normalizeWeatherReading.js` contém a transformação testada. `host.json` declara a versão 2 do arquivo do host; `package.json` usa o modelo Node.js v4 e carrega `src/functions/*.js`.

O evento contém `eventId`, `schemaVersion`, `deviceId`, `timestamp` e `measurements`. Cada medição informa `deviceId`, `sensorId`, `sensorTipo`, `valor`, `unidade`, `timestamp` e `idempotencyKey`. As unidades são `C`, `%`, `C` e `hPa`. Reenvios HTTP geram novos eventos; as chaves atuais não deduplicam esses reenvios.

O Terraform descreve os recursos Azure existentes e seus vínculos entre Storage, fila, container de deployment, plano Flex Consumption e Function App Node.js 22. Monitoramento opcional usa Application Insights e Log Analytics. Os nomes usam o sufixo de `random_string.suffix`: repetir o provisionamento sem o estado original pode tentar criar outros recursos.

`CEOS_QUEUE_NAME` está configurado no Terraform, enquanto o binding usa o nome literal da fila. A organização preserva esse comportamento, as propriedades e os identificadores dos recursos.

## Limites operacionais

O estado permanece no Cloud Shell e não está neste repositório. Nenhum backend remoto é declarado. `init -backend=false` instala providers sem reconstruir o estado operacional. Não execute comandos de alteração de infraestrutura nesta cópia.

O script `scripts/deploy.sh` resolve a raiz pelo próprio caminho e lê outputs da pasta indicada em `CEOS_TERRAFORM_DIR`. A publicação futura requer revisão e autorização operacional. Esta preparação não executa o script.

Os testes atuais cobrem a normalização, sem verificar host HTTP, autenticação Azure ou entrega real à fila. A organização local não verifica disponibilidade nem configuração dos recursos implantados.

## Integração prevista

O consumidor deverá encaminhar eventos à LoginAPICeos por um contrato autenticado, com autorização dos dispositivos. A reutilização de `IoTUseCases` e da collection MongoDB `iot-measurements` é uma intenção a confirmar no serviço de destino.

Ainda precisam ser definidos contrato, credenciais de serviço, idempotência, retries, tratamento de mensagens com falha e observabilidade. A integração com LoginAPICeos e MongoDB permanece pendente; outros repositórios CEOS não foram alterados.
