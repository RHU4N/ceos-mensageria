# Mensageria CEOS

Implementa??o das US24 (SCRUM-63), US29 (SCRUM-68) e US36 (SCRUM-75), usando os
servi?os existentes de Azure Queue Storage e LoginAPICeos.

`ESP32/Wokwi ? HTTP Function ? Queue Storage ? Queue Trigger ? LoginAPICeos ? MongoDB ? REST`

O Publisher mant?m o corpo Wokwi original e exige Function Key. O Consumer valida
quatro medi??es de dois sensores f?sicos, autentica o servi?o e s? conclui ap?s
quatro recibos de persist?ncia. O Backend resolve o propriet?rio por configura??o e
usa ?ndice ?nico/upsert para reentregas e falhas parciais. H? retry limitado,
poison queue e recupera??o manual por evento revisado.

## Recursos existentes

- Resource Group: `rg-ceos-iot-v0kc1f`.
- Function App: `func-ceos-iot-v0kc1f`, Node.js 22/v4/Flex FC1, East US 2.
- Storage: `stceosiotv0kc1f`; fila: `ceos-iot-medicoes`.
- Ingest?o: `POST https://func-ceos-iot-v0kc1f.azurewebsites.net/api/registrar-leitura`.
- Backend: `https://loginapiceos.onrender.com`; consultas JWT em `/iot/measurements`.

A infraestrutura j? existe. N?o executar Terraform apply/destroy/import, criar
recursos duplicados, reconstruir state ou publicar arquivos sens?veis.
O Consumer fica desabilitado at? a prontid?o do Backend e a associa??o do propriet?rio.

## Execu??o e testes

```powershell
cd functions
npm ci
npm run lint
npm test
# Backend em ../LoginAPICeos, com npm ci executado:
npm run test:integration
```

O teste de integra??o inicia Azure Functions host, Azurite, Express e MongoDB
descart?vel. Cobre entrega real por Queue Trigger, consulta REST, duplicatas,
retry 503, cria??o de poison e replay seguro. A CI executa Node.js 22.
O teste local registrado usa Node.js 24; n?o equivale a validar servi?os publicados.
A fixture representa o mesmo payload Wokwi informado pelo usu?rio.

Copiar `functions/local.settings.example.json` para um arquivo local ignorado,
configurar segredo e Backend, e manter a flag Disabled at? o destino estar pronto.
No Backend, usar `.env.example` e o mapa de propriet?rios documentado.
Nunca colocar chave real no projeto p?blico do Wokwi.

## Documenta??o e evid?ncias

- [Arquitetura](docs/architecture.md) e [contrato](docs/event-contract.md).
- [Integra??o Backend](docs/backend-integration.md).
- [Retry, poison e idempot?ncia](docs/reliability.md).
- [Publica??o e rollback](docs/deployment.md).
- [Diagn?stico](docs/troubleshooting.md).
- [Matriz Jira completa](docs/jira-acceptance-matrix.md).
- [Auditoria de branches e diferen?as](docs/repository-audit.txt).
- [Evid?ncia local ponta a ponta](docs/local-e2e-evidence.json).
- [Situa??o da entrega e evid?ncias publicadas](docs/delivery-report.md).

A branch `us20-funcoes-personalizadas` foi preservada: possui tr?s commits exclusivos,
embora a PR #8 tenha sido integrada por squash. O c?digo ?til de valida??o de
f?rmulas e contratos j? existe na principal; n?o reaplicar commits cegamente.
Demais branches fora deste escopo permanecem preservadas.
