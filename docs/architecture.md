# Arquitetura da mensageria CEOS

```mermaid
flowchart TD
  A[ESP32 / Wokwi: DHT22 e BMP180] -->|HTTPS + Function Key| B[registrar_leitura_ceos]
  B -->|Output Binding| C[Azure Queue: ceos-iot-medicoes]
  C -->|Queue Trigger| D[processar_medicao_ceos]
  D -->|HTTPS + chave de serviço| E[LoginAPICeos: endpoint interno]
  E --> F[IoTUseCases]
  F --> G[Repository: upsert + índice único]
  G --> H[(MongoDB Atlas)]
  H --> I[REST: JWT + isolamento por usuário]
  C -->|Cinco falhas| J[ceos-iot-medicoes-poison]
  J -->|Revisão + hash + evento selecionado| C
```

A tecnologia escolhida é Azure Queue Storage. Nenhum RabbitMQ ou recurso Azure
alternativo é necessário. A Function App existente usa Node.js 22, modelo v4 e
Flex Consumption FC1, em East US 2. O Express permanece no serviço Render existente.

O Publisher mantém o corpo Wokwi original e a Function Key. O Consumer valida o
evento e aguarda quatro recibos do Backend; somente o sucesso da invocação permite
que o host exclua a mensagem. A persistência e a autorização pertencem ao Backend.
As rotas JWT existentes continuam sendo a interface de consulta dos usuários.

Recursos existentes: `rg-ceos-iot-v0kc1f`, `func-ceos-iot-v0kc1f`,
`stceosiotv0kc1f` e `ceos-iot-medicoes`. O state Terraform operacional continua no
Cloud Shell. Esta entrega não executa apply, destroy, import ou reconstrução de state.

O primeiro teste do Wokwi foi relatado pelo usuário; esta execução usa o mesmo
payload em testes HTTP controlados. Não representa uma nova execução física do ESP32.

A decisão Azure Queue Storage foi reutilizada porque a infraestrutura e o Publisher
já funcionavam e o Queue Trigger integra-se ao runtime existente. Não houve nova
comparação de brokers ou estudo das US22/US23 nesta entrega.
