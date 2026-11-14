# Diagnóstico

| Sintoma | Verificação | Recuperação |
| --- | --- | --- |
| HTTP 400 no Publisher | JSON e quatro campos numéricos finitos | Corrigir o corpo Wokwi; não gerar medições ausentes |
| HTTP 401 no Azure | Function Key no header x-functions-key | Usar chave válida fora do código público do Wokwi |
| Falha no output binding | conexão, permissão e logs do host | A invocação falha; não interpretar 202 do handler isolado como gravação confirmada |
| Consumer não aparece | main em package.json, src, extension bundle | Revalidar pacote e inicialização Node v4 |
| Fila não é consumida | flag Disabled e saúde interna do Backend | Ativar somente após destino pronto |
| INVALID_EVENT com timestamp | representação ISO reduzida pelo binding | Usar validador compatível; não inventar horário de coleta |
| BACKEND_CONFIGURATION | URL HTTPS, chave >=32, timeout | Corrigir app settings sem registrar os valores |
| 401 no Backend | chave de serviço nos dois ambientes | Sincronizar o segredo; nunca usar JWT comum |
| HTTPS_REQUIRED | HTTPS externo e TRUST_PROXY_HOPS validado | Configurar o proxy correto; não confiar em X-Forwarded-Proto arbitrário |
| IOT_OWNER_UNAVAILABLE | e-mail/ObjectId cadastrado e usuário ativo | Corrigir mapa do dispositivo; não atribuir payload a outro usuário |
| IOT_INDEX_UNAVAILABLE | índice único e coleção comum | Resolver dados/índice sob revisão; não apagar coleção nem usar syncIndexes |
| 409 | mesma chave com conteúdo diferente | Investigar origem; não transformar em sucesso |
| 429/500/503/rede | logs pelo eventId, serviço e conexão MongoDB | Corrigir causa; o host aplica retry e depois poison |
| Leitura parcial no banco | filtro por metadata.eventId | Reentregar o mesmo evento; upsert completa o restante |
| Fila poison inexistente | nenhuma mensagem esgotou tentativas | Comportamento normal; não criar outra fila de processamento |
| Permission denied com auth-mode login | RBAC de dados é separado de acesso ARM | Usar conexão já autorizada da Function App, em memória; não alterar RBAC automaticamente |
| Azure token_expired | login interativo na assinatura correta | az login; confirmar o recurso antes de qualquer publicação |

Procurar eventos na coleção iot-measurements pelo filtro
`{"metadata.eventId":"UUID-do-evento"}` e contar quatro documentos com sensorId
distintos. Consultar também `GET /iot/measurements?deviceId=...` com JWT do proprietário.
Uma chave interna não substitui a autenticação de consulta dos usuários.

Nunca publicar logs brutos de configuração, screenshots de segredos, bodies de login,
connection strings ou histórico contendo credenciais. A auditoria deve mostrar
somente caminhos, tipos e status. Testes de falha destrutivos são exclusivos do
MongoDB e Azurite descartáveis.
