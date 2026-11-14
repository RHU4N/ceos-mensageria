# Arquitetura da mensageria CEOS

```mermaid
flowchart TD
  A[ESP32 / Wokwi: DHT22 e BMP180] -->|HTTPS + Function Key| B[registrar_leitura_ceos]
  B -->|Output Binding| C[Azure Queue: ceos-iot-medicoes]
  C -->|Queue Trigger| D[processar_medicao_ceos]
  D -->|HTTPS + chave de servi?o| E[LoginAPICeos: endpoint interno]
  E --> F[IoTUseCases]
  F --> G[Repository: upsert + ?ndice ?nico]
  G --> H[(MongoDB Atlas)]
  H --> I[REST: JWT + isolamento por usu?rio]
  C -->|Cinco falhas| J[ceos-iot-medicoes-poison]
  J -->|Revis?o + hash + evento selecionado| C
```

A tecnologia escolhida ? Azure Queue Storage. Nenhum RabbitMQ ou recurso Azure
alternativo ? necess?rio. A Function App existente usa Node.js 22, modelo v4 e
Flex Consumption FC1, em East US 2. O Express permanece no servi?o Render existente.

O Publisher mant?m o corpo Wokwi original e a Function Key. O Consumer valida o
evento e aguarda quatro recibos do Backend; somente o sucesso da invoca??o permite
que o host exclua a mensagem. A persist?ncia e a autoriza??o pertencem ao Backend.
As rotas JWT existentes continuam sendo a interface de consulta dos usu?rios.

Recursos existentes: `rg-ceos-iot-v0kc1f`, `func-ceos-iot-v0kc1f`,
`stceosiotv0kc1f` e `ceos-iot-medicoes`. O state Terraform operacional continua no
Cloud Shell. Esta entrega n?o executa apply, destroy, import ou reconstru??o de state.

O primeiro teste do Wokwi foi relatado pelo usu?rio; esta execu??o usa o mesmo
payload em testes HTTP controlados. N?o representa uma nova execu??o f?sica do ESP32.
