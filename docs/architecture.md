# Arquitetura da mensageria CEOS

```mermaid
flowchart TD
  A[ESP32 privado: DHT22 e BMP180] -->|HTTPS + credencial do dispositivo| V2[HTTP v2: iot/measurements]
  A -->|Compatibilidade v1 + Function Key| B[registrar_leitura_ceos]
  V2 -->|Validação e recibo canônico| E[LoginAPICeos Azure]
  V2 -->|Output Binding| C[Azure Queue: ceos-iot-medicoes]
  B -->|Output Binding| C
  C -->|Queue Trigger| D[processar_medicao_ceos]
  D -->|HTTPS + chave de serviço| E
  E --> F[IoTUseCases]
  F --> G[Repository: upsert + índice único]
  G --> H[(MongoDB Atlas)]
  H --> I[REST: JWT + isolamento por usuário]
  I --> W[Web Vercel e Mobile Expo]
  E -->|Outbox durável de READ_ONCE| H
  A -->|Consulta e ACK com lease| E
  C -->|Cinco falhas| J[ceos-iot-medicoes-poison]
  J -->|Revisão + hash + evento selecionado| C
```

A tecnologia escolhida é Azure Queue Storage. Nenhum RabbitMQ ou recurso Azure
alternativo é necessário. A Function App existente usa Node.js 22, modelo v4 e
Flex Consumption FC1, em East US 2. O Express atual está no App Service
`https://loginapi-ceos.azurewebsites.net`. Referências Render nos relatórios antigos
descrevem a infraestrutura anterior e não são o destino das integrações atuais.

O adaptador v1 mantém o corpo Wokwi original e a Function Key. O ingresso v2 usa
credencial exclusiva do dispositivo, recebe um eventId estável e solicita ao
Backend a validação de vínculo, sensores e correlação. O dono é imutável e nunca
vem de um userId informado pelo firmware. Credenciais e leaseToken não entram na fila.
O Consumer valida o evento e aguarda os recibos do Backend; somente o sucesso da invocação permite
que o host exclua a mensagem. A persistência e a autorização pertencem ao Backend.
As rotas JWT existentes continuam sendo a interface de consulta dos usuários.
No Web a sessão usa cookies HttpOnly pelo proxy `/api/login`; o Mobile mantém
o fluxo de sessão e SecureStore existentes. Notificações persistem no Backend;
o Mobile consulta enquanto ativo, sem alegar push com o aplicativo fechado.

O Timer despacha solicitações sem aguardar o dispositivo. A caixa de comandos
e a outbox são o próprio documento MongoDB; não há fila de comandos nova.
O dispositivo consulta READ_ONCE, confirma o lease e entrega o resultado pelo
ingresso v2. HTTP 202 significa recebimento para processamento; somente o estado
COMPLETED e a consulta do resultado comprovam persistência para o usuário.

Recursos existentes: `rg-ceos-iot-v0kc1f`, `func-ceos-iot-v0kc1f`,
`stceosiotv0kc1f` e `ceos-iot-medicoes`. O state Terraform operacional continua no
Cloud Shell. Esta entrega não executa apply, destroy, import ou reconstrução de state.

O projeto público inspecionado é `477515597045938177`, com DHT22, BMP180 e botão.
Não existe DS18B20 no diagrama. A demonstração pública preparada não autentica
nem envia medições; seu carregamento permanece pendente de autorização específica.
Compilação e testes isolados não representam execução do ESP32 ou Wokwi autenticado.

A decisão Azure Queue Storage foi reutilizada porque a infraestrutura e o Publisher
já funcionavam e o Queue Trigger integra-se ao runtime existente. Não houve nova
comparação de brokers ou estudo das US22/US23 nesta entrega.
