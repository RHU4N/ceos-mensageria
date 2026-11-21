# Mensageria CEOS

Implementação das US24 (SCRUM-63), US29 (SCRUM-68) e US36 (SCRUM-75) nos serviços existentes.

A US42 (SCRUM-81) acrescenta dispositivos por conta, pareamento seguro, contrato v2, leituras assíncronas e notificações Web/Mobile. Consulte o [guia da plataforma](docs/us42-platform.md) e o [relatório com PRs, testes, publicações e pendências](docs/us42-delivery-report.md).

`ESP32/Wokwi → HTTP Function → Queue Storage → Queue Trigger → LoginAPICeos → MongoDB Atlas → REST`

As evidências anteriores registram ingestão, consumo, persistência, consulta,
duplicatas, poison e replay. O estado das filas naquela coleta não representa
uma consulta atual. A revisão Wokwi/pt-BR não altera Consumer, filas ou infraestrutura.

O circuito e os limites da demonstração pública estão no
[guia Wokwi 477515597045938177](docs/wokwi-477515597045938177.md).

## Recursos existentes

- Resource Group: `rg-ceos-iot-v0kc1f`.
- Function App: `func-ceos-iot-v0kc1f`, Node.js 22/v4/Flex FC1, East US 2.
- Storage: `stceosiotv0kc1f`; fila principal: `ceos-iot-medicoes`.
- Poison: `ceos-iot-medicoes-poison`, criada automaticamente pelo host.
- Ingestão: `POST https://func-ceos-iot-v0kc1f.azurewebsites.net/api/registrar-leitura`.
- Ingestão v2: `POST https://func-ceos-iot-v0kc1f.azurewebsites.net/api/iot/measurements`, com credencial própria do dispositivo.
- Backend atual: `https://loginapi-ceos.azurewebsites.net`; consultas autenticadas em `/iot/measurements`.
- Web: `https://ceos-puce.vercel.app`; Mobile preserva Expo Router e a sessão existente.

A infraestrutura já existe. Não executar Terraform apply/destroy/import, criar recursos
duplicados, reconstruir state ou publicar arquivos sensíveis.

## Implementação e testes

O Publisher legado preserva o corpo Wokwi e exige Function Key. O evento contém quatro medições
de dois sensores físicos, UUID e horário de recebimento. O Consumer só conclui após
quatro recibos de gravação. O Backend resolve o proprietário por configuração e usa
índice único/upsert. O host aplica retry e poison; replay exige evento, hash e revisão.

```powershell
cd functions
npm ci
npm run lint
npm test
# Backend em ../LoginAPICeos com npm ci:
npm run test:integration
```

São 40 testes da mensageria, 61 Jest e 7 integrações MongoDB no Backend. O fluxo local
usa Functions host, Azurite, Express e MongoDB reais descartáveis. A CI usa Node.js 22.
A validação publicada foi executada separadamente no Azure e Atlas.

Usar functions/local.settings.example.json como modelo local, mantendo o Consumer
desabilitado até Backend, segredo, índice e proprietário estarem prontos.
Publicar com scripts/package-functions.ps1 e scripts/deploy-code.ps1: pacote POSIX
com dependências de produção, sem build remoto. Rollback: scripts/rollback-code.ps1.

A conta técnica foi criada com autorização explícita do usuário. Suas credenciais
ficam nas configurações protegidas e em .secrets, ignorado pelo Git.

## Documentação e evidências

- [Arquitetura](docs/architecture.md), [contrato](docs/event-contract.md) e [Backend](docs/backend-integration.md).
- [Retry, poison e idempotência](docs/reliability.md).
- [Publicação e rollback](docs/deployment.md) e [diagnóstico](docs/troubleshooting.md).
- [Matriz Jira: 36 subtarefas](docs/jira-acceptance-matrix.md).
- [Auditoria de branches](docs/repository-audit.txt) e [PRs](docs/github-pr-audit.json).
- [Integração local](docs/local-e2e-evidence.json) e [fluxo publicado](docs/live-e2e-evidence.json).
- [Atlas](docs/atlas-evidence.json), [consulta REST](docs/rest-evidence.json) e [relatório final](docs/delivery-report.md).

A branch us20-funcoes-personalizadas e as demais branches fora do escopo foram preservadas.
Nenhum force push foi utilizado. Credenciais MongoDB antigas no histórico precisam ser rotacionadas.
