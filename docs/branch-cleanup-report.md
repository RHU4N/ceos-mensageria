# Relatório de limpeza de branches CEOS

Auditoria e execução em 14/11/2026. Inventário obtido diretamente no GitHub, com
fetch --all --prune, análise de histórico, patches, PRs, arquivos, conflitos,
proteções e dependências de deploy antes das exclusões. Nenhum force push,
reset --hard, reescrita de histórico, mudança Azure ou comando Terraform.

## Resultado remoto verificado

| Repositório | Principal | Branches antes | Branches depois | Iniciais excluídas | Preservadas |
| --- | --- | ---: | ---: | ---: | ---: |
| ceos-mensageria | main | 2 | 1 | 1 | 1 |
| LoginAPICeos | master | 17 | 1 | 16 | 1 |
| MathAPI | master | 9 | 1 | 8 | 1 |
| Ceos | main | 16 | 6 | 10 | 6 |
| CeosApp | main | 1 | 1 | 0 | 1 |
| CeosB | front | 1 | 1 | 0 | 1 |
| **Total** | — | **46** | **11** | **35** | **11** |

Foram confirmadas **37 exclusões remotas nesta execução**, incluindo
branches temporárias de consolidação. A diferença antes/depois considera somente
as branches iniciais. As operações e tags estão no inventário JSON complementar.
Uma exclusão do primeiro lote, interrompido ao identificar o preview devops, foi
reconciliada por novo inventário remoto; isso está explicitado no registro.

## Integrações e preservação do histórico

- [LoginAPICeos #11](https://github.com/RHU4N/LoginAPICeos/pull/11), merge `0e564c8`: incorpora Mongoose e atualizações aplicáveis das branches antigas. Axios/body-parser foram adaptados para correções atuais, sem downgrade. O commit original da [PR #10](https://github.com/RHU4N/LoginAPICeos/pull/10) foi mantido como ancestral; essa PR foi marcada mesclada indiretamente.
- [MathAPI #14](https://github.com/RHU4N/MathAPI/pull/14), merge `40d8723`: incorpora matrix-js 1.8.0 e nodemon 3.1.11 sem reverter Express 5.2.1 ou body-parser 2.2.1.
- O relatório é entregue por commit documental na main não protegida do ceos-mensageria, sem alterar código da Function App nem criar outra branch temporária. A quantidade de merges de código remotos é **2**; o merge local que preserva o commit da PR #10 não é contado como outra integração funcional.

Branches com commits não ancestrais foram preservadas antes da exclusão por
tags remotas `archive/branch-cleanup-2026-11-14/<branch>`, verificadas pelo SHA.
Não foram criadas cópias para branches totalmente ancestrais. As tags não
alteram o código atual e permitem recuperar o histórico original. Exemplo:

```powershell
git fetch origin --tags
git switch -c recuperar-us20 refs/tags/archive/branch-cleanup-2026-11-14/us20-funcoes-personalizadas
```

## Branches restantes e justificativas

- **ceos-mensageria / `main`**: principal original preservada.
- **LoginAPICeos / `master`**: principal original preservada.
- **MathAPI / `master`**: principal original preservada.
- **Ceos / `devops`**: Preview Vercel READY dpl_GTPiyFpHw4xBTDsY5MjNN66JCX5q e alias ceos-git-devops-rhu4ns-projects.vercel.app; preservada por instrucao expressa.
- **Ceos / `main`**: principal original preservada.
- **Ceos / `snyk-upgrade-5faf3c5493f42202e7fe6f5b78e9f47b`**: Atualizacao opcional de React/ReactDOM/testing-library ainda ausente, PR antiga encerrada. Preservada: merges/push no Ceos disparam deploy Vercel (inclusive workflow por hook), proibido nesta tarefa; o build CI atual tambem tem avisos ESLint preexistentes. Nao apagar proposta nao integrada.
- **Ceos / `snyk-upgrade-46e41c4e70618f3c7651d25e84e1e222`**: Atualizacao opcional de React/ReactDOM/testing-library ainda ausente, PR antiga encerrada. Preservada: merges/push no Ceos disparam deploy Vercel (inclusive workflow por hook), proibido nesta tarefa; o build CI atual tambem tem avisos ESLint preexistentes. Nao apagar proposta nao integrada.
- **Ceos / `snyk-upgrade-3399b48fd1180f922c825a04f4110ca8`**: Atualizacao opcional de React/ReactDOM/testing-library ainda ausente, PR antiga encerrada. Preservada: merges/push no Ceos disparam deploy Vercel (inclusive workflow por hook), proibido nesta tarefa; o build CI atual tambem tem avisos ESLint preexistentes. Nao apagar proposta nao integrada.
- **Ceos / `snyk-upgrade-eebb5bd5f59df1078b872759d318d2a8`**: Atualizacao opcional de React/ReactDOM/testing-library ainda ausente, PR antiga encerrada. Preservada: merges/push no Ceos disparam deploy Vercel (inclusive workflow por hook), proibido nesta tarefa; o build CI atual tambem tem avisos ESLint preexistentes. Nao apagar proposta nao integrada.
- **CeosApp / `main`**: principal original preservada.
- **CeosB / `front`**: principal original preservada.

No Ceos, `devops` tem preview Vercel READY com alias ativo, e quatro propostas
de React/ReactDOM/testing-library ainda não integradas foram mantidas. O workflow
da principal chama um hook de deploy Vercel em pushes, além da integração Git.
Não foi desligado o deploy nem alterada essa configuração para forçar merges.
A restrição de não fazer deploy e os avisos preexistentes de build justificam
as exceções ao objetivo de manter somente a principal. Não há PR aberta nessas
branches; os PRs históricos foram encerrados, mas isso não torna suas propostas
automaticamente integradas. No CeosB, a padrão real é `front`, que foi mantida.

## Análise individual das branches iniciais

Classes: A integrada; B obsoleta; C pendente de merge; D ativa/protegida/principal;
E automatizada. Combinações indicam a origem automática e o resultado da revisão.

### ceos-mensageria — principal `main`

Teste/validação: 40 testes unitários/contrato e análise sintática aprovados; 7 cenários com Functions host, Azurite, Express e MongoDB isolados contra o Backend consolidado aprovados. Nenhuma chamada ou mudança Azure.

Principal inicial: [b81f9ff](https://github.com/RHU4N/ceos-mensageria/commit/b81f9ff42052b4fc1b5f66bf8e073aaa78661f37); final: [b81f9ff](https://github.com/RHU4N/ceos-mensageria/commit/b81f9ff42052b4fc1b5f66bf8e073aaa78661f37).

| Branch | Exclusivos no início | PR / estado final | Classe e resultado | Justificativa / integração / recuperação |
| --- | ---: | --- | --- | --- |
| [feat/SCRUM-63-68-75-mensageria](https://github.com/RHU4N/ceos-mensageria/commit/282cdae697b4928fc9840c361744056996972c8e) | 0 | [#1](https://github.com/RHU4N/ceos-mensageria/pull/1) MERGED | A - INTEGRADA: **excluída** | Todos os commits sao ancestrais da principal; sem PR aberta, protecao ou deploy associado. |
| [main](https://github.com/RHU4N/ceos-mensageria/commit/b81f9ff42052b4fc1b5f66bf8e073aaa78661f37) | 0 | Sem PR | D — PRINCIPAL: **preservar** | Branch padrão mantida; nunca é alvo de exclusão. |

### LoginAPICeos — principal `master`

Teste/validação: 61 testes Jest, 7 integrações MongoDB reais isoladas, análise sintática, Newman e Snyk externo aprovados na PR #11. Auditoria npm: zero moderadas/altas/críticas e seis baixas na cadeia de desenvolvimento do Jest; não foi feito downgrade/force para removê-las.

Principal inicial: [c4642fa](https://github.com/RHU4N/LoginAPICeos/commit/c4642faf7b3e2532564455ef8b07addf502b12d8); final: [0e564c8](https://github.com/RHU4N/LoginAPICeos/commit/0e564c88d33efd444694fac1c4616d2ae6de99f5).

| Branch | Exclusivos no início | PR / estado final | Classe e resultado | Justificativa / integração / recuperação |
| --- | ---: | --- | --- | --- |
| [Scrum-50-padronizar-respostas-e-tratamento-de-erros-das-apis](https://github.com/RHU4N/LoginAPICeos/commit/73bfbe3af9f2797251d0893a2f0c1c7d132863f7) | 0 | [#7](https://github.com/RHU4N/LoginAPICeos/pull/7) MERGED | A - INTEGRADA: **excluída** | Todos os commits sao ancestrais da principal; sem PR aberta, protecao ou deploy associado. |
| [deleteHistorico](https://github.com/RHU4N/LoginAPICeos/commit/62daf802cb1012b8b730094ea930979f534fe71b) | 1 | Sem PR | B - OBSOLETA: **excluída** | Implementacao antiga usa historico embutido em users e arquivo db legado. A principal tem clearHistorico/deleteHistoricoItem na colecao historicos, rotas autenticadas e isolamento por dono; nao reintroduzir a arquitetura antiga. Tag: `archive/branch-cleanup-2026-11-14/deleteHistorico`. |
| [devops](https://github.com/RHU4N/LoginAPICeos/commit/3d135ad58aa036d6ce1ca842dffc96ee1b764c1e) | 0 | Sem PR | A - INTEGRADA: **excluída** | Todos os commits sao ancestrais da principal; sem PR aberta, protecao ou deploy associado. |
| [feat/SCRUM-75-iot-ingestion](https://github.com/RHU4N/LoginAPICeos/commit/6e32ee6c875701d5779cf7148cc29ccfcbbdfcc2) | 0 | [#9](https://github.com/RHU4N/LoginAPICeos/pull/9) MERGED | A - INTEGRADA: **excluída** | Todos os commits sao ancestrais da principal; sem PR aberta, protecao ou deploy associado. |
| [logoff](https://github.com/RHU4N/LoginAPICeos/commit/c276e8199f81e8e04926dd5b7e8c5555675aea2b) | 1 | Sem PR | B - OBSOLETA: **excluída** | Armazenamento de JWTs/blacklist em novas colecoes foi substituido por tokenVersion, cookies seguros, refresh e logout autenticados. AuthSecurity/ControllersResponses/CI validam a implementacao atual. Tag: `archive/branch-cleanup-2026-11-14/logoff`. |
| [logout](https://github.com/RHU4N/LoginAPICeos/commit/88a41fea4c061e59fb081662abd592df13c4a34a) | 1 | Sem PR | B - OBSOLETA: **excluída** | Blacklist baseada em jwt.decode e exportacao da colecao embutida usam contratos removidos. A principal usa tokenVersion e historicos por usuario; o Web exporta JSON/CSV localmente. O formato TXT e a versao antiga ficam integralmente recuperaveis na tag, sem reaplicar endpoints legados ou tratamento de erros que ignora falhas. Tag: `archive/branch-cleanup-2026-11-14/logout`. |
| [master](https://github.com/RHU4N/LoginAPICeos/commit/c4642faf7b3e2532564455ef8b07addf502b12d8) | 0 | Sem PR | D — PRINCIPAL: **preservar** | Branch padrão mantida; nunca é alvo de exclusão. |
| [newArch](https://github.com/RHU4N/LoginAPICeos/commit/b0ea0dfb403c9465ef1986f08ef6224435a3581f) | 0 | Sem PR | A - INTEGRADA: **excluída** | Todos os commits sao ancestrais da principal; sem PR aberta, protecao ou deploy associado. |
| [snyk-fix-3ecafa86673ae530e578d30305432a23](https://github.com/RHU4N/LoginAPICeos/commit/74256f3e409c4fc659368b74754f4bbe75fb6b2e) | 1 | [#6](https://github.com/RHU4N/LoginAPICeos/pull/6) CLOSED | A/B/E - INTEGRADA OU SUPERADA: **excluída** | Proposta revisada e consolidada pela PR #11. Mongoose 8.24.7 preservado pelo commit original da PR #10; axios/body-parser substituidos por patches atuais sem reduzir versoes; mongodb/nodemon incorporados. CI, Newman, Snyk, 61 testes e 7 integracoes MongoDB aprovados. Arquivar SHA original quando nao for ancestral. Tag: `archive/branch-cleanup-2026-11-14/snyk-fix-3ecafa86673ae530e578d30305432a23`. |
| [snyk-fix-8ce37f352e29ecd47744413ef48da5ec](https://github.com/RHU4N/LoginAPICeos/commit/8f11a79cb708ef6430af80526c3e26054b404a47) | 1 | [#1](https://github.com/RHU4N/LoginAPICeos/pull/1) CLOSED | A/B/E - INTEGRADA OU SUPERADA: **excluída** | Proposta revisada e consolidada pela PR #11. Mongoose 8.24.7 preservado pelo commit original da PR #10; axios/body-parser substituidos por patches atuais sem reduzir versoes; mongodb/nodemon incorporados. CI, Newman, Snyk, 61 testes e 7 integracoes MongoDB aprovados. Arquivar SHA original quando nao for ancestral. Tag: `archive/branch-cleanup-2026-11-14/snyk-fix-8ce37f352e29ecd47744413ef48da5ec`. |
| [snyk-fix-1648231b4d687d32e5e06430068e4729](https://github.com/RHU4N/LoginAPICeos/commit/ce6cdb606d11580ce2364d4ddb90c0fdd8e713b7) | 1 | [#10](https://github.com/RHU4N/LoginAPICeos/pull/10) MERGED | A/B/E - INTEGRADA OU SUPERADA: **excluída** | Proposta revisada e consolidada pela PR #11. Mongoose 8.24.7 preservado pelo commit original da PR #10; axios/body-parser substituidos por patches atuais sem reduzir versoes; mongodb/nodemon incorporados. CI, Newman, Snyk, 61 testes e 7 integracoes MongoDB aprovados. Arquivar SHA original quando nao for ancestral. |
| [snyk-upgrade-4a9a5a382ef8ba29064bd367d48cfa27](https://github.com/RHU4N/LoginAPICeos/commit/df7225beaf551781caa395d5240511a7d1525402) | 1 | [#5](https://github.com/RHU4N/LoginAPICeos/pull/5) CLOSED | A/B/E - INTEGRADA OU SUPERADA: **excluída** | Proposta revisada e consolidada pela PR #11. Mongoose 8.24.7 preservado pelo commit original da PR #10; axios/body-parser substituidos por patches atuais sem reduzir versoes; mongodb/nodemon incorporados. CI, Newman, Snyk, 61 testes e 7 integracoes MongoDB aprovados. Arquivar SHA original quando nao for ancestral. Tag: `archive/branch-cleanup-2026-11-14/snyk-upgrade-4a9a5a382ef8ba29064bd367d48cfa27`. |
| [snyk-upgrade-69416a55ec78d9db53038c6ce1fd9c29](https://github.com/RHU4N/LoginAPICeos/commit/ac8847546f7edac02f05b7db1558759f63d8cbe4) | 1 | [#4](https://github.com/RHU4N/LoginAPICeos/pull/4) CLOSED | A/B/E - INTEGRADA OU SUPERADA: **excluída** | Proposta revisada e consolidada pela PR #11. Mongoose 8.24.7 preservado pelo commit original da PR #10; axios/body-parser substituidos por patches atuais sem reduzir versoes; mongodb/nodemon incorporados. CI, Newman, Snyk, 61 testes e 7 integracoes MongoDB aprovados. Arquivar SHA original quando nao for ancestral. Tag: `archive/branch-cleanup-2026-11-14/snyk-upgrade-69416a55ec78d9db53038c6ce1fd9c29`. |
| [snyk-upgrade-abaac84096abf4a8735f93cdc410accd](https://github.com/RHU4N/LoginAPICeos/commit/7678ccf2e225a26e8bc94916f0b9fe877991a1ed) | 1 | [#2](https://github.com/RHU4N/LoginAPICeos/pull/2) CLOSED | A/B/E - INTEGRADA OU SUPERADA: **excluída** | Proposta revisada e consolidada pela PR #11. Mongoose 8.24.7 preservado pelo commit original da PR #10; axios/body-parser substituidos por patches atuais sem reduzir versoes; mongodb/nodemon incorporados. CI, Newman, Snyk, 61 testes e 7 integracoes MongoDB aprovados. Arquivar SHA original quando nao for ancestral. Tag: `archive/branch-cleanup-2026-11-14/snyk-upgrade-abaac84096abf4a8735f93cdc410accd`. |
| [snyk-upgrade-c5c6a4d6a3cbb2cc0fd0de61b8307e29](https://github.com/RHU4N/LoginAPICeos/commit/b1d0f45047ebfd901b5baa74f3965ed52f753ead) | 1 | [#3](https://github.com/RHU4N/LoginAPICeos/pull/3) CLOSED | A/B/E - INTEGRADA OU SUPERADA: **excluída** | Proposta revisada e consolidada pela PR #11. Mongoose 8.24.7 preservado pelo commit original da PR #10; axios/body-parser substituidos por patches atuais sem reduzir versoes; mongodb/nodemon incorporados. CI, Newman, Snyk, 61 testes e 7 integracoes MongoDB aprovados. Arquivar SHA original quando nao for ancestral. Tag: `archive/branch-cleanup-2026-11-14/snyk-upgrade-c5c6a4d6a3cbb2cc0fd0de61b8307e29`. |
| [swagger](https://github.com/RHU4N/LoginAPICeos/commit/be776b92335edcfd3a83ecacf475d013aa72c405) | 0 | Sem PR | A - INTEGRADA: **excluída** | Todos os commits sao ancestrais da principal; sem PR aberta, protecao ou deploy associado. |
| [us20-funcoes-personalizadas](https://github.com/RHU4N/LoginAPICeos/commit/7f8dec9ee8881f487a402258e57303c23dcee4c6) | 3 | [#8](https://github.com/RHU4N/LoginAPICeos/pull/8) MERGED | A - INTEGRADA POR SQUASH: **excluída** | PR #8 integrada; FormulaValidator.js, CustomFunctionUseCases.js, DTOs, HistoricoController.js e FormulaValidator.test.js identicos entre a branch e a principal. Os contratos mobile/historico estao na principal e cobertos por testes. Preservar os 3 commits originais, inclusive a contribuicao de Vitor, por tag. Tag: `archive/branch-cleanup-2026-11-14/us20-funcoes-personalizadas`. |

### MathAPI — principal `master`

Teste/validação: 88 testes em 10 suítes aprovados; CI, Newman, smoke e Snyk da PR #14 aprovados. Todas as calculadoras e contratos preservados.

Principal inicial: [8aa1963](https://github.com/RHU4N/MathAPI/commit/8aa1963618e67013c64cd3d10c43e43dd55b2b3e); final: [40d8723](https://github.com/RHU4N/MathAPI/commit/40d8723b98588d2fd85f90a01d1a71715912c715).

| Branch | Exclusivos no início | PR / estado final | Classe e resultado | Justificativa / integração / recuperação |
| --- | ---: | --- | --- | --- |
| [Scrum-50-padronizar-respostas-e-tratamento-de-erros-das-apis](https://github.com/RHU4N/MathAPI/commit/79ae6b6eb853c011fe91e5a98a2ab27eaef30bc2) | 0 | [#12](https://github.com/RHU4N/MathAPI/pull/12) MERGED | A - INTEGRADA: **excluída** | Todos os commits sao ancestrais da principal; sem PR aberta, protecao ou deploy associado. |
| [devops](https://github.com/RHU4N/MathAPI/commit/52ed598d7d1b226d16b39bf64bfa82105aa1f119) | 0 | Sem PR | A - INTEGRADA: **excluída** | Todos os commits sao ancestrais da principal; sem PR aberta, protecao ou deploy associado. |
| [fix/math-empty-test-suite](https://github.com/RHU4N/MathAPI/commit/641e8fccbe59a8f49115c8c1a86b0e4ee5438e59) | 0 | [#13](https://github.com/RHU4N/MathAPI/pull/13) MERGED | A - INTEGRADA: **excluída** | Todos os commits sao ancestrais da principal; sem PR aberta, protecao ou deploy associado. |
| [master+fisica](https://github.com/RHU4N/MathAPI/commit/718fc48e94da665b05632cd885f4ffd7f7b2a608) | 0 | Sem PR | A - INTEGRADA: **excluída** | Todos os commits sao ancestrais da principal; sem PR aberta, protecao ou deploy associado. |
| [master](https://github.com/RHU4N/MathAPI/commit/8aa1963618e67013c64cd3d10c43e43dd55b2b3e) | 0 | Sem PR | D — PRINCIPAL: **preservar** | Branch padrão mantida; nunca é alvo de exclusão. |
| [snyk-upgrade-72e25e1e80a57a9a591f24edcfb7caee](https://github.com/RHU4N/MathAPI/commit/32fec6a5d079bcdc9ff0a406e47d8e3e3415927c) | 1 | [#10](https://github.com/RHU4N/MathAPI/pull/10) MERGED | A/E - INTEGRADA: **excluída** | Propostas de body-parser/Express ja integradas pelas PRs #10/#11; matrix-js/nodemon integrados na PR #14, merge 40d8723. Foram preservadas as versoes atuais e passaram 88 testes, Newman e smoke. O SHA original e arquivado para preservar squash/adaptacao. Tag: `archive/branch-cleanup-2026-11-14/snyk-upgrade-72e25e1e80a57a9a591f24edcfb7caee`. |
| [snyk-upgrade-833aba9f42ad480ffea65c61b5a32e69](https://github.com/RHU4N/MathAPI/commit/edf3ff3549c6da07ae7f2e144ef056f6535ac3c3) | 1 | [#8](https://github.com/RHU4N/MathAPI/pull/8) CLOSED | A/E - INTEGRADA: **excluída** | Propostas de body-parser/Express ja integradas pelas PRs #10/#11; matrix-js/nodemon integrados na PR #14, merge 40d8723. Foram preservadas as versoes atuais e passaram 88 testes, Newman e smoke. O SHA original e arquivado para preservar squash/adaptacao. Tag: `archive/branch-cleanup-2026-11-14/snyk-upgrade-833aba9f42ad480ffea65c61b5a32e69`. |
| [snyk-upgrade-94790ca57e781753a3e5354af5371e1e](https://github.com/RHU4N/MathAPI/commit/91039f80cd21e2f26d96f960c6d97d2c485e6de1) | 1 | [#11](https://github.com/RHU4N/MathAPI/pull/11) MERGED | A/E - INTEGRADA: **excluída** | Propostas de body-parser/Express ja integradas pelas PRs #10/#11; matrix-js/nodemon integrados na PR #14, merge 40d8723. Foram preservadas as versoes atuais e passaram 88 testes, Newman e smoke. O SHA original e arquivado para preservar squash/adaptacao. Tag: `archive/branch-cleanup-2026-11-14/snyk-upgrade-94790ca57e781753a3e5354af5371e1e`. |
| [snyk-upgrade-ead55b97469c15f3184f942d35ba663d](https://github.com/RHU4N/MathAPI/commit/a92ad7ac741694f21d4a9e82cdbe51906222f5d7) | 1 | [#9](https://github.com/RHU4N/MathAPI/pull/9) CLOSED | A/E - INTEGRADA: **excluída** | Propostas de body-parser/Express ja integradas pelas PRs #10/#11; matrix-js/nodemon integrados na PR #14, merge 40d8723. Foram preservadas as versoes atuais e passaram 88 testes, Newman e smoke. O SHA original e arquivado para preservar squash/adaptacao. Tag: `archive/branch-cleanup-2026-11-14/snyk-upgrade-ead55b97469c15f3184f942d35ba663d`. |

### Ceos — principal `main`

Teste/validação: 23 testes em 7 suítes aprovados, sem mudança de código. Build em CI=true falha por avisos ESLint preexistentes: variáveis repo não usadas em Cinetica/Dinamica/Energia e atribuição a const em Estequiometria. Não foram corrigidos nesta limpeza nem encobertos.

Principal inicial: [04e50e6](https://github.com/RHU4N/Ceos/commit/04e50e65c4f3a709ff42384d644f6d5693e598a5); final: [04e50e6](https://github.com/RHU4N/Ceos/commit/04e50e65c4f3a709ff42384d644f6d5693e598a5).

| Branch | Exclusivos no início | PR / estado final | Classe e resultado | Justificativa / integração / recuperação |
| --- | ---: | --- | --- | --- |
| [backup/main-before-delete-58fa116](https://github.com/RHU4N/Ceos/commit/58fa116a1666a39328527110ed4519c9d3063361) | 0 | Sem PR | A - INTEGRADA: **excluída** | Todos os commits sao ancestrais da principal; sem PR aberta, protecao ou deploy associado. |
| [backup/main-before-delete-20251124-022738](https://github.com/RHU4N/Ceos/commit/58fa116a1666a39328527110ed4519c9d3063361) | 0 | Sem PR | A - INTEGRADA: **excluída** | Todos os commits sao ancestrais da principal; sem PR aberta, protecao ou deploy associado. |
| [copilot/add-ci-config-for-vercel](https://github.com/RHU4N/Ceos/commit/8b03ac4aa9999c557e91a18a49cc449ab35944f6) | 3 | [#1](https://github.com/RHU4N/Ceos/pull/1) CLOSED | B/E - OBSOLETA: **excluída** | PR #1 encerrada; a principal ja tem CI de testes/build e vercel.json. O workflow antigo duplicaria deploys e usa configuracao antiga de Node/Vercel. Conflitos em .gitignore e vercel.json nao devem reverter o proxy atual. Tag: `archive/branch-cleanup-2026-11-14/copilot/add-ci-config-for-vercel`. |
| [devops](https://github.com/RHU4N/Ceos/commit/5b011efac7551b57f815f0c93a80ed32d618c7a0) | 0 | Sem PR | D - ATIVA: **preservada** | Preview Vercel READY dpl_GTPiyFpHw4xBTDsY5MjNN66JCX5q e alias ceos-git-devops-rhu4ns-projects.vercel.app; preservada por instrucao expressa. |
| [front](https://github.com/RHU4N/Ceos/commit/8d2b1a1eb2ff411285b120c2b17ae01cf6f1359d) | 0 | Sem PR | A - INTEGRADA: **excluída** | Todos os commits sao ancestrais da principal; sem PR aberta, protecao ou deploy associado. |
| [logoff](https://github.com/RHU4N/Ceos/commit/1a1ca84724264003e04f3c2e0d6ef6315a4ef187) | 1 | Sem PR | B - OBSOLETA: **excluída** | Logout antigo usa token em localStorage e URL localhost fixa. AuthContext atual usa cookie/session, apiClient configurado, logout server-side e limpeza local; 23 testes de contratos aprovados. Tag: `archive/branch-cleanup-2026-11-14/logoff`. |
| [logout](https://github.com/RHU4N/Ceos/commit/0dc45f1c446071b68df37510e82cf006ecfb4dea) | 1 | Sem PR | B - OBSOLETA: **excluída** | A principal ja tem logout no AuthContext e exportacao JSON/CSV em Historico.js. O helper antigo depende de /historico/export, incompatível com /historicos atual. Recuperavel por tag. Tag: `archive/branch-cleanup-2026-11-14/logout`. |
| [main](https://github.com/RHU4N/Ceos/commit/04e50e65c4f3a709ff42384d644f6d5693e598a5) | 0 | Sem PR | D — PRINCIPAL: **preservar** | Branch padrão mantida; nunca é alvo de exclusão. |
| [snyk-fix-59ba33016261166bf26c5a8eda99da0f](https://github.com/RHU4N/Ceos/commit/80732e60ec0e91e7c2fae643aa750463c23e4866) | 1 | [#8](https://github.com/RHU4N/Ceos/pull/8) MERGED | A/E - INTEGRADA: **excluída** | PR #8 integrada por squash; git cherry marca patch equivalente (-) e axios ^1.13.5 ja esta na principal. Tag preserva o SHA original do bot. Tag: `archive/branch-cleanup-2026-11-14/snyk-fix-59ba33016261166bf26c5a8eda99da0f`. |
| [snyk-fix-e2c6a701657ba3451312c10e2e5d2230](https://github.com/RHU4N/Ceos/commit/c21510ef168fb7a2b80c1f36b46b11f3cfd243de) | 0 | [#7](https://github.com/RHU4N/Ceos/pull/7) MERGED | A - INTEGRADA: **excluída** | Todos os commits sao ancestrais da principal; sem PR aberta, protecao ou deploy associado. |
| [snyk-upgrade-5faf3c5493f42202e7fe6f5b78e9f47b](https://github.com/RHU4N/Ceos/commit/6204714e16d6cb3748d763ad816107aef321f3ef) | 1 | [#2](https://github.com/RHU4N/Ceos/pull/2) CLOSED | C/E - PENDENTE DE MERGE: **preservada** | Atualizacao opcional de React/ReactDOM/testing-library ainda ausente, PR antiga encerrada. Preservada: merges/push no Ceos disparam deploy Vercel (inclusive workflow por hook), proibido nesta tarefa; o build CI atual tambem tem avisos ESLint preexistentes. Nao apagar proposta nao integrada. |
| [snyk-upgrade-46e41c4e70618f3c7651d25e84e1e222](https://github.com/RHU4N/Ceos/commit/78bf7f231af9eba863a19383688e08c1ca694062) | 1 | [#3](https://github.com/RHU4N/Ceos/pull/3) CLOSED | C/E - PENDENTE DE MERGE: **preservada** | Atualizacao opcional de React/ReactDOM/testing-library ainda ausente, PR antiga encerrada. Preservada: merges/push no Ceos disparam deploy Vercel (inclusive workflow por hook), proibido nesta tarefa; o build CI atual tambem tem avisos ESLint preexistentes. Nao apagar proposta nao integrada. |
| [snyk-upgrade-3399b48fd1180f922c825a04f4110ca8](https://github.com/RHU4N/Ceos/commit/df41fdbfe532c1f68c84e129aa5264478612a8ed) | 1 | [#5](https://github.com/RHU4N/Ceos/pull/5) CLOSED | C/E - PENDENTE DE MERGE: **preservada** | Atualizacao opcional de React/ReactDOM/testing-library ainda ausente, PR antiga encerrada. Preservada: merges/push no Ceos disparam deploy Vercel (inclusive workflow por hook), proibido nesta tarefa; o build CI atual tambem tem avisos ESLint preexistentes. Nao apagar proposta nao integrada. |
| [snyk-upgrade-aa6d794d5e7a470da6ce309c2daf007c](https://github.com/RHU4N/Ceos/commit/5f3d07d933f7fea075d0c71aff399f7c7d7baa85) | 1 | [#4](https://github.com/RHU4N/Ceos/pull/4) CLOSED | B/E - OBSOLETA: **excluída** | Proposta react-router-dom 7.9.6 foi superada por 7.12.0 na principal via PR #7. Nao aplicar downgrade nem lock antigo. Tag: `archive/branch-cleanup-2026-11-14/snyk-upgrade-aa6d794d5e7a470da6ce309c2daf007c`. |
| [snyk-upgrade-eebb5bd5f59df1078b872759d318d2a8](https://github.com/RHU4N/Ceos/commit/39f9ac5a8482c25b9647552bfcf88c5b869881b8) | 1 | [#6](https://github.com/RHU4N/Ceos/pull/6) CLOSED | C/E - PENDENTE DE MERGE: **preservada** | Atualizacao opcional de React/ReactDOM/testing-library ainda ausente, PR antiga encerrada. Preservada: merges/push no Ceos disparam deploy Vercel (inclusive workflow por hook), proibido nesta tarefa; o build CI atual tambem tem avisos ESLint preexistentes. Nao apagar proposta nao integrada. |
| [tts](https://github.com/RHU4N/Ceos/commit/af400227ec131ea1051e47b9d9fbdb57405a950c) | 0 | Sem PR | A - INTEGRADA: **excluída** | Todos os commits sao ancestrais da principal; sem PR aberta, protecao ou deploy associado. |

### CeosApp — principal `main`

Teste/validação: 7 testes aprovados. Lint preexistente falha em tests/ttsAccessibility.test.cjs:7, __dirname não definido. Projeto sem arquivos TypeScript/tsconfig: typecheck TypeScript não aplicável. Sem alterações de aplicação ou dependências.

Principal inicial: [11b6457](https://github.com/RHU4N/CeosApp/commit/11b6457f2536c8d817da64e6cd7a2c30f6bfca09); final: [11b6457](https://github.com/RHU4N/CeosApp/commit/11b6457f2536c8d817da64e6cd7a2c30f6bfca09).

| Branch | Exclusivos no início | PR / estado final | Classe e resultado | Justificativa / integração / recuperação |
| --- | ---: | --- | --- | --- |
| [main](https://github.com/RHU4N/CeosApp/commit/11b6457f2536c8d817da64e6cd7a2c30f6bfca09) | 0 | Sem PR | D — PRINCIPAL: **preservar** | Branch padrão mantida; nunca é alvo de exclusão. |

### CeosB — principal `front`

Teste/validação: Somente leitura/auditoria; sem merge ou alteração de código. Front preservada no SHA original. Nenhuma instalação/build/deploy desnecessário foi executado.

Principal inicial: [6d88893](https://github.com/RHU4N/CeosB/commit/6d88893a015e12e40b73d8d72bba49457420781e); final: [6d88893](https://github.com/RHU4N/CeosB/commit/6d88893a015e12e40b73d8d72bba49457420781e).

| Branch | Exclusivos no início | PR / estado final | Classe e resultado | Justificativa / integração / recuperação |
| --- | ---: | --- | --- | --- |
| [front](https://github.com/RHU4N/CeosB/commit/6d88893a015e12e40b73d8d72bba49457420781e) | 0 | Sem PR | D — PRINCIPAL: **preservar** | Branch padrão mantida; nunca é alvo de exclusão. |

## Validação de produção e segurança

Os merges de Backend e MathAPI usam a mensagem `[skip render]`, mecanismo
[documentado pelo Render](https://render.com/docs/deploys#skipping-an-auto-deploy).
Os IDs de deploy ativos permaneceram `dep-dbs4186k1f9s73877ong` (LoginAPICeos) e
`dep-dbe92g2jnfac73di54c0` (MathAPI). Os projetos Vercel Ceos/CeosB e suas branches
de deploy não foram alterados. A limpeza da mensageria muda apenas documentação;
nenhum publish, ajuste de configuração, mensagem ou operação Azure foi executado.

Arquivos de ambiente, credenciais e conteúdo antigo sensível não foram publicados
no relatório. A auditoria de arquivos versionáveis não encontrou segredos novos.
O histórico antigo pode conter credenciais anteriormente expostas; não foi
reescrito nem reproduzido aqui. As tags preservam referências que já existiam.

## Inventário complementar e limites

[branch-cleanup-inventory.json](branch-cleanup-inventory.json) contém SHAs, commits
exclusivos, equivalência de patches, arquivos de contribuição, simulações de
conflito, PRs, tags, operações, principais e branches finais. Uma simulação com
conflitos não foi aplicada cegamente: preservou-se a implementação atual ou
adaptaram-se apenas atualizações úteis. O trabalho de Vitor na US20 foi conferido
por igualdade dos arquivos de validação, UseCases, DTOs e testes na principal,
além da tag que conserva os três commits originais.

Falhas preexistentes de lint/build no Web/Mobile e os seis avisos baixos de
desenvolvimento não foram declarados aprovados. Nenhum merge desta execução
alterou esses projetos. As principais, configurações de deploy e funcionalidades
existentes foram preservadas, e as exclusões remotas foram verificadas no GitHub.

<!-- audit-2026-11-16:start -->
## Consolidação e limpeza segura — 16/11/2026

Esta seção atualiza a auditoria anterior; números, bloqueios e legenda de 14/11 acima são históricos. A classificação desta execução é **A integrada; B pendente útil; C obsoleta comprovada; D ativa/protegida; E incerta**. Nenhum recurso ou configuração Azure foi alterado; CeosB/ceos-b, AGENTS, skills, backups, dados e arquivos locais ignorados foram preservados.

### Contagens dos branches de trabalho

| Repositório | Principal | Remotos antes → depois | Locais antes → depois | Remotos iniciais removidos |
|---|---|---:|---:|---:|
| Ceos | main | 13 → 10 | 8 → 9 | 4 |
| LoginAPICeos | master | 6 → 1 | 6 → 1 | 5 |
| MathAPI | master | 3 → 1 | 3 → 1 | 2 |
| ceos-mensageria | main | 4 → 1 | 4 → 1 | 3 |
| CeosApp | main | 4 → 1 | 4 → 1 | 3 |

**Total: 30 → 14 remotos; 25 → 13 locais.** Foram removidos individualmente 17 branches remotos iniciais e 13 locais. Um novo branch frontend de consolidação foi criado e mantido por possuir Preview ativo. O branch temporário que publica apenas este relatório não entra nesses totais; será removido depois de seu PR documental, mantendo o commit recuperável na main.

### Integrações e contribuições recuperadas

- **ceos-mensageria #4**, merge `07e7a1a0ee6cd84633d3b29607b5af6ba79dd238`: fixture MongoDB com prazo de inicialização de 90 s e registro histórico de auditoria. Simulação limpa; 40 testes unitários e 10 cenários reais isolados com o backend atual; CI pós-merge `43834157074` aprovado. Nenhum arquivo de runtime, dependência, fila ou recurso foi alterado. **Nenhuma republicação da Function.**
- **Ceos #16**, merge `54144f9beaa0d6982587664efefb01eeda0b4c1d`: quatro propostas Snyk consolidadas seletivamente em um commit `c8cfeb365e02d8cdf308a0fc92df6d90f34412a9`. React/ReactDOM 19.2.9 em conjunto, scheduler 0.27.0, jest-dom 6.9.1 e DOM Testing Library 10.4.2. Diff final limitado a package.json e package-lock.json; overrides de segurança intactos. Todos os upgrades diretos e transitivos dos quatro lockfiles antigos foram comparados: versões iguais ou superiores no resultado. A versão jest-dom 6.10.0 foi rejeitada pelo aviso de incompatibilidade do mantenedor.
- Os quatro commits Snyk originais foram preservados em tags remotas verificadas; sua intenção foi incorporada seletivamente, sem afirmar equivalência byte a byte de patches. O commit exclusivo da mensageria foi integrado por merge. Os dois commits exclusivos Docker permanecem no branch e no PR #14. Assim, os sete commits exclusivos identificados têm destino explícito: um integrado, quatro arquivados com contribuição consolidada e dois preservados em revisão.

### Matriz final por repositório e branch

As linhas correspondem aos branches remotos iniciais, com variantes locais no inventário JSON. Os heads locais IoT de Ceos, LoginAPICeos e mensageria diferiam dos remotos, mas também eram ancestrais das principais; nenhuma variante local exclusiva foi encontrada. O inventário registra os SHAs completos, commits exclusivos, patches equivalentes, PRs de todos os estados, arquivos de contribuição, proteções, workflows e simulações.

#### Ceos

| Repositório | Branch | Classe | Ação | Evidência | Resultado |
|---|---|---|---|---|---|
| Ceos | chore/azure-api-migration | D | Manter | HEAD 82dce4fa; exclusivos iniciais: 0; #12; Preview READY dpl_2YSMJALGu9GB4QsK8UNHL9zqA6bj | Preservado |
| Ceos | devops | D | Manter | HEAD 5b011efa; exclusivos iniciais: 0; sem PR; Preview READY dpl_2SrYfs3zyb7V5TcPJmMK4bPyTkRb | Preservado |
| Ceos | feat/SCRUM-81-iot-multiusuario | D | Manter | HEAD e138a8bd; exclusivos iniciais: 0; #9; Preview READY dpl_2nvKyA79pSuh9vhFmqk3hipaRojW | Preservado |
| Ceos | feat/a02-private-blob | D | Manter | HEAD 16e633aa; exclusivos iniciais: 0; #15; Preview READY dpl_5MqCgMQzAyehsYQQKJYpMTcWDicc | Preservado |
| Ceos | fix/SCRUM-81-refresh-outage | D | Manter | HEAD feeab71b; exclusivos iniciais: 0; #11; Preview READY dpl_JDNhrymQzcAFCmHG5yJ1Cnn5v3NM | Preservado |
| Ceos | fix/SCRUM-81-unlinked-history | D | Manter | HEAD 204fc570; exclusivos iniciais: 0; #10; Preview READY dpl_E4gkQvzs3SYxX22V8bCiDGpAuv6V | Preservado |
| Ceos | fix/a02-nginx-runtime | D | Manter | HEAD 0e334c77; exclusivos iniciais: 2; #14; Preview READY dpl_6Wh6y3JQJKoBnyHRhiPusxEGP9wv; PR aberto, 2 altos/5 moderados/10 baixos; simulação compatível com a main consolidada, imagem requer nova validação | Preservado |
| Ceos | fix/ceos-env-audit | D | Manter | HEAD 5910e48f; exclusivos iniciais: 0; #13; Preview READY dpl_A4K3rmtXA4hpKRMqcuTbgphVVxKi | Preservado |
| Ceos | main | D | Manter | HEAD 5607875b; exclusivos iniciais: 0; sem PR; principal real e publicação vigente | Preservado |
| Ceos | snyk-upgrade-3399b48fd1180f922c825a04f4110ca8 | C | Arquivar e excluir | HEAD df41fdbf; exclusivos iniciais: 1; #5; tag archive/branch-cleanup-2026-11-16/snyk-upgrade-3399b48fd1180f922c825a04f4110ca8; B → C após consolidação no #16; sem deployment ativo | Exclusão confirmada; recuperação verificada |
| Ceos | snyk-upgrade-46e41c4e70618f3c7651d25e84e1e222 | C | Arquivar e excluir | HEAD 78bf7f23; exclusivos iniciais: 1; #3; tag archive/branch-cleanup-2026-11-16/snyk-upgrade-46e41c4e70618f3c7651d25e84e1e222; B → C após consolidação no #16; sem deployment ativo | Exclusão confirmada; recuperação verificada |
| Ceos | snyk-upgrade-5faf3c5493f42202e7fe6f5b78e9f47b | C | Arquivar e excluir | HEAD 6204714e; exclusivos iniciais: 1; #2; tag archive/branch-cleanup-2026-11-16/snyk-upgrade-5faf3c5493f42202e7fe6f5b78e9f47b; B → C após consolidação no #16; sem deployment ativo | Exclusão confirmada; recuperação verificada |
| Ceos | snyk-upgrade-eebb5bd5f59df1078b872759d318d2a8 | C | Arquivar e excluir | HEAD 39f9ac5a; exclusivos iniciais: 1; #6; tag archive/branch-cleanup-2026-11-16/snyk-upgrade-eebb5bd5f59df1078b872759d318d2a8; B → C após consolidação no #16; sem deployment ativo | Exclusão confirmada; recuperação verificada |
| Ceos | chore/consolidate-reviewed-dependencies | D | Manter | PR #16 integrado; HEAD c8cfeb36; Preview READY dpl_HvyU1TGe4Lnzc6VaG8APtiNtGb8L e alias ativo | Novo branch preservado |

#### LoginAPICeos

| Repositório | Branch | Classe | Ação | Evidência | Resultado |
|---|---|---|---|---|---|
| LoginAPICeos | feat/SCRUM-81-iot-multiusuario | A | Excluir remoto/local | HEAD caed82ab; exclusivos iniciais: 0; #12; ancestral da principal, simulação sem mudança de árvore, sem revert posterior | Exclusão confirmada; recuperação verificada |
| LoginAPICeos | feat/a02-private-blob | A | Excluir remoto/local | HEAD 87518a30; exclusivos iniciais: 0; #16; ancestral da principal, simulação sem mudança de árvore, sem revert posterior | Exclusão confirmada; recuperação verificada |
| LoginAPICeos | fix/SCRUM-81-final-audit | A | Excluir remoto/local | HEAD d0b93c3b; exclusivos iniciais: 0; #14; ancestral da principal, simulação sem mudança de árvore, sem revert posterior | Exclusão confirmada; recuperação verificada |
| LoginAPICeos | fix/SCRUM-81-unlinked-history | A | Excluir remoto/local | HEAD aa86c460; exclusivos iniciais: 0; #13; ancestral da principal, simulação sem mudança de árvore, sem revert posterior | Exclusão confirmada; recuperação verificada |
| LoginAPICeos | fix/ceos-env-audit | A | Excluir remoto/local | HEAD d8ba5767; exclusivos iniciais: 0; #15; ancestral da principal, simulação sem mudança de árvore, sem revert posterior | Exclusão confirmada; recuperação verificada |
| LoginAPICeos | master | D | Manter | HEAD eca822eb; exclusivos iniciais: 0; sem PR; principal real e publicação vigente | Preservado |

#### MathAPI

| Repositório | Branch | Classe | Ação | Evidência | Resultado |
|---|---|---|---|---|---|
| MathAPI | fix/azure-deploy-validation | A | Excluir remoto/local | HEAD 273efbb4; exclusivos iniciais: 0; #15; ancestral da principal, simulação sem mudança de árvore, sem revert posterior | Exclusão confirmada; recuperação verificada |
| MathAPI | fix/ceos-env-audit | A | Excluir remoto/local | HEAD 68b69c0a; exclusivos iniciais: 0; #16; ancestral da principal, simulação sem mudança de árvore, sem revert posterior | Exclusão confirmada; recuperação verificada |
| MathAPI | master | D | Manter | HEAD ed2bdc2f; exclusivos iniciais: 0; sem PR; principal real e publicação vigente | Preservado |

#### ceos-mensageria

| Repositório | Branch | Classe | Ação | Evidência | Resultado |
|---|---|---|---|---|---|
| ceos-mensageria | docs/SCRUM-81-delivery-evidence | A | Excluir remoto/local | HEAD 4e104e1e; exclusivos iniciais: 0; #3; ancestral da principal, simulação sem mudança de árvore, sem revert posterior | Exclusão confirmada; recuperação verificada |
| ceos-mensageria | feat/SCRUM-81-iot-multiusuario | A | Excluir remoto/local | HEAD 8c409dad; exclusivos iniciais: 0; #2; ancestral da principal, simulação sem mudança de árvore, sem revert posterior | Exclusão confirmada; recuperação verificada |
| ceos-mensageria | fix/SCRUM-81-integration-startup | A | Excluir remoto/local | HEAD bca4cae5; exclusivos iniciais: 1; #4; ancestral da principal, simulação sem mudança de árvore, sem revert posterior; B → A após #4, 40 + 10 testes e CI | Exclusão confirmada; recuperação verificada |
| ceos-mensageria | main | D | Manter | HEAD 90b3ecce; exclusivos iniciais: 0; sem PR; principal real e publicação vigente | Preservado |

#### CeosApp

| Repositório | Branch | Classe | Ação | Evidência | Resultado |
|---|---|---|---|---|---|
| CeosApp | chore/azure-api-migration | A | Excluir remoto/local | HEAD 1894fa5a; exclusivos iniciais: 0; #3; ancestral da principal, simulação sem mudança de árvore, sem revert posterior | Exclusão confirmada; recuperação verificada |
| CeosApp | feat/SCRUM-81-iot-multiusuario | A | Excluir remoto/local | HEAD 37f37d46; exclusivos iniciais: 0; #1; ancestral da principal, simulação sem mudança de árvore, sem revert posterior | Exclusão confirmada; recuperação verificada |
| CeosApp | fix/SCRUM-81-session-isolation | A | Excluir remoto/local | HEAD ca41c7d6; exclusivos iniciais: 0; #2; ancestral da principal, simulação sem mudança de árvore, sem revert posterior | Exclusão confirmada; recuperação verificada |
| CeosApp | main | D | Manter | HEAD 1b5a624d; exclusivos iniciais: 0; sem PR; principal real e publicação vigente | Preservado |

### Recuperação e gates de exclusão

Antes de cada exclusão foram reconferidos: HEAD imutável, principal real, proteções/rulesets, PR aberto, vínculo de deployment, equivalência ou ancestralidade, simulação de árvore e destino recuperável. As exclusões ocorreram uma por vez. Não houve force push, rebase, reset destrutivo, limpeza de arquivos, exclusão de tags anteriores ou de branches D/E. Os branches A continuam alcançáveis pelos SHAs na principal.

Os quatro branches C têm tags no namespace `archive/branch-cleanup-2026-11-16/`, cada uma apontando exatamente para seu HEAD original:

| Branch | SHA original / tag verificada |
|---|---|
| snyk-upgrade-3399b48fd1180f922c825a04f4110ca8 | df41fdbfe532c1f68c84e129aa5264478612a8ed; archive/branch-cleanup-2026-11-16/snyk-upgrade-3399b48fd1180f922c825a04f4110ca8 |
| snyk-upgrade-46e41c4e70618f3c7651d25e84e1e222 | 78bf7f231af9eba863a19383688e08c1ca694062; archive/branch-cleanup-2026-11-16/snyk-upgrade-46e41c4e70618f3c7651d25e84e1e222 |
| snyk-upgrade-5faf3c5493f42202e7fe6f5b78e9f47b | 6204714e16d6cb3748d763ad816107aef321f3ef; archive/branch-cleanup-2026-11-16/snyk-upgrade-5faf3c5493f42202e7fe6f5b78e9f47b |
| snyk-upgrade-eebb5bd5f59df1078b872759d318d2a8 | 39f9ac5a8482c25b9647552bfcf88c5b869881b8; archive/branch-cleanup-2026-11-16/snyk-upgrade-eebb5bd5f59df1078b872759d318d2a8 |

Recuperar localmente: `git fetch origin --tags` e `git switch -c recovered/NOME SHA_REGISTRADO` (ou a tag correspondente). Publicar uma recuperação exige conferir antes o nome e o SHA pretendidos. O journal em `audits[id=2026-11-16].operations` registra os gates anteriores e a confirmação posterior a cada operação.

### Evidências de validação

| Área | Resultado |
|---|---|
| Frontend local / Node 22.23.5 | npm ci, 52 testes Jest/13 suites; contratos loaders, proxy/SockJS e dev server; build aprovado |
| UI com MongoDB e APIs isolados | 99/99 checks, 18 capturas; cadastro, login inválido/válido, sessão, histórico, IoT e logout nos três viewports |
| Preview do #16 | 48/48 navegação/cálculos/responsividade; 26/26 Blob. HTTP 17/20: novo hostname não permitido no CSRF exato, descrito abaixo |
| Produção após #16 | 20/20 HTTP; 10/10 sessão UI; 48/48 navegação/cálculos/responsividade; 26/26 Blob, sem gravações de domínio |
| Mensageria | 40/40 unidades e 10/10 cenários Functions Host + Azurite + MongoDB isolado + backend atual; retry/poison, idempotência, READ_ONCE, notificações e isolamento |
| Mobile inalterado | lint, 23/23 testes e verificação TypeScript de imports JS do CI aprovados; CI main 43755091110 aprovado, incluindo export Web |
| CI após merges | Mensageria 43834157074; Ceos 43838833672 / 43838833138 / 43838833173 / 43838833275, todos aprovados |
| APIs sem mudança de principal | Login e Math com SHA idêntico ao inventário inicial; evidências recentes A02 reutilizadas (Login 72 unidades + 17 integrações, Math 98 unidades), além do smoke publicado atual |

A produção ativa é `dpl_9ef786PYEgEKNbrgh7RHE2FLEkbr`, SHA `54144f9beaa0d6982587664efefb01eeda0b4c1d`. Todos os aliases Preview anteriores foram conservados, inclusive devops, Blob e Docker. Foi acrescentado somente o alias do novo branch de consolidação. As três aliases de produção acompanharam o merge normal da main. Os sete registros de variáveis Vercel foram conferidos por metadados, sem override de branch; não foram alterados. LoginAPI/MathAPI permanecem Running e vinculadas a master; a Function permanece Running e sem source-control por branch.

### Pendências e limites

- **Ceos #14 permanece aberto (classe D).** A base Nginx candidata ainda tinha 2 riscos altos, 5 moderados e 10 baixos. A simulação com a main consolidada não conflita, mas isso não substitui nova construção/scan da imagem. A produção Vercel não usa essa imagem.
- O novo Preview tem refresh/logout bloqueados com `CSRF_ORIGIN_DENIED` pela lista exata de origens da LoginAPI. HTTP passou 17/20; não foi declarado aprovado. A origem de produção e o ambiente isolado passaram integralmente. Não foi aberto wildcard, removida proteção ou modificada configuração Azure para liberar o Preview.
- Há aliases antigos Snyk que apontam para deployments inexistentes (404); a listagem por cada branch retornou vazia. Os aliases foram mantidos intactos; a existência de aliases pendentes não foi usada para declarar deployments ativos.
- CodeQL e workflows de performance já estavam desabilitados por inatividade nos inventários; sua configuração foi preservada. Advisories baixos de toolchain e riscos Docker já documentados na A02 não foram declarados resolvidos por esta limpeza.
- Os testes não escrevem em MongoDB de produção, histórico, filas ou medições IoT. Operações publicadas limitaram-se a leitura, cálculo sem estado e sessões normais. O teste de hardware e novas mensagens IoT não fazem parte desta execução.
- Favoritos e funções personalizadas continuam sem página própria no Web; seus contratos e a evidência anterior foram preservados. Não se afirma QA visual de uma superfície inexistente.
- As árvores de runtime das APIs e do Mobile permaneceram idênticas. No frontend, somente dependências mudaram; na mensageria, somente fixture/documentação. As referências removidas têm recuperação comprovada por ancestralidade ou tag. Essa evidência delimita a preservação verificada; não se faz afirmação absoluta sobre funcionalidades não exercitadas.

Referências das versões consultadas: [React 19.2.9](https://github.com/react/react/releases/tag/v19.2.9), [jest-dom 6.9.1](https://github.com/testing-library/jest-dom/releases/tag/v6.9.1), [DOM Testing Library 10.4.2](https://github.com/testing-library/dom-testing-library/releases/tag/v10.4.2). Evidência estruturada desta execução em `audits` do [inventário existente](branch-cleanup-inventory.json).

<!-- consolidation-final-2026-11-16:start -->
### Consolidação incremental final — 16/11/2026

Este fechamento continua o bloco audit-2026-11-16 e substitui sua situação anterior do PR Docker. Os merges #16, #4 e #5 não foram repetidos. O fetch com prune confirmou as principais reais e os checkouts limpos. As APIs permanecem em master, sem proposta de renomeação.

**Resultado:** todos os branches remotos existentes têm zero commits exclusivos em relação à sua principal. O PR **Ceos #14 foi integrado em `4950c8b0fa2706bd13f8b742b447518f38953ae3`**, após atualizar o branch por merge da main, preservar os dois commits originais, revisar o diff e concluir os gates. As contribuições úteis Docker agora estão na principal. Nenhum branch de trabalho adicional foi removido nesta etapa: os nove branches extras do frontend têm vínculos Preview. Oito Previews históricos continuam READY; seu uso por integrantes não foi confirmado pelo proprietário, portanto foram preservados. O Preview Docker validado também permanece disponível. Isso é uma preservação deliberada de vínculos, não um merge/exclusão forçado.

| Repositório | Principal | HEAD da validação de runtime | Remotos | Locais |
|---|---|---|---:|---:|
| Ceos | main | 4950c8b0fa2706bd13f8b742b447518f38953ae3 | 10 | 9 |
| LoginAPICeos | master | eca822eb5c2e160fdde6d50c25acaa16f6d21efb | 1 | 1 |
| MathAPI | master | ed2bdc2f97d396c8fee81b76d6ca8a4c292a20fe | 1 | 1 |
| ceos-mensageria | main | a096cc6034da71fb22b675e195e046d7dc33b8a5 | 1 | 1 |
| CeosApp | main | 1b5a624dc48280183215cdb3697a1a1bd2663e2c | 1 | 1 |

São **14 branches remotos e 13 locais**, iguais ao fechamento anterior. A publicação deste relatório usa somente um branch documental temporário; ele será removido após merge e CI e não compõe as contagens dos branches de trabalho. O HEAD da mensageria na tabela é o da validação anterior ao commit deste próprio documento; o inventário final no workspace registra o SHA posterior à publicação documental.

#### Matriz de preservação e ação

| Repositório | Branch | Exclusivos | Conteúdo preservado | Ação | Evidência |
|---|---|---|---|---|
| Ceos | chore/azure-api-migration | 0 | Ancestralidade e simulação sem mudança da árvore principal | Preservar por vínculo Preview e ausência de confirmação de desuso | READY; ceos-git-chore-azure-api-migration-rhu4ns-projects.vercel.app; HEAD 82dce4faf7efb12a4e7a092f6f97a88062c58ced |
| Ceos | chore/consolidate-reviewed-dependencies | 0 | Ancestralidade e simulação sem mudança da árvore principal | Preservar por vínculo Preview e ausência de confirmação de desuso | READY; ceos-git-chore-consolidate-reviewed-depe-cd1f4e-rhu4ns-projects.vercel.app; HEAD c8cfeb365e02d8cdf308a0fc92df6d90f34412a9 |
| Ceos | devops | 0 | Ancestralidade e simulação sem mudança da árvore principal | Preservar por vínculo Preview e ausência de confirmação de desuso | READY; ceos-git-devops-rhu4ns-projects.vercel.app; HEAD 5b011efac7551b57f815f0c93a80ed32d618c7a0; CI também menciona devops explicitamente |
| Ceos | feat/SCRUM-81-iot-multiusuario | 0 | Ancestralidade e simulação sem mudança da árvore principal | Preservar por vínculo Preview e ausência de confirmação de desuso | READY; ceos-git-feat-scrum-81-iot-multiusuario-rhu4ns-projects.vercel.app; HEAD e138a8bd8c251c2b78f55fbf8928bfa2c27f0183 |
| Ceos | feat/a02-private-blob | 0 | Ancestralidade e simulação sem mudança da árvore principal | Preservar por vínculo Preview e ausência de confirmação de desuso | READY; ceos-git-feat-a02-private-blob-rhu4ns-projects.vercel.app; HEAD 16e633aa612c5de29aa00befb5d56ddf97b1f11e |
| Ceos | fix/SCRUM-81-refresh-outage | 0 | Ancestralidade e simulação sem mudança da árvore principal | Preservar por vínculo Preview e ausência de confirmação de desuso | READY; ceos-git-fix-scrum-81-refresh-outage-rhu4ns-projects.vercel.app; HEAD feeab71b5825b3513404757bd07dc31a5abd9ed5 |
| Ceos | fix/SCRUM-81-unlinked-history | 0 | Ancestralidade e simulação sem mudança da árvore principal | Preservar por vínculo Preview e ausência de confirmação de desuso | READY; ceos-git-fix-scrum-81-unlinked-history-rhu4ns-projects.vercel.app; HEAD 204fc570a70c97ff6b74a211c02b3f0e9d5dee7a |
| Ceos | fix/a02-nginx-runtime | 0 | Dois commits originais e melhorias slim/Blob integrados pelo PR #14 | Preservar por vínculo Preview e ausência de confirmação de desuso | PR #14 integrado; Preview READY dpl_6L29HDCiRUZmu3EZZ9APpRqybuf5; HEAD ab28de7b9464a373e0bd8936083dfc1974d678f4 |
| Ceos | fix/ceos-env-audit | 0 | Ancestralidade e simulação sem mudança da árvore principal | Preservar por vínculo Preview e ausência de confirmação de desuso | READY; ceos-git-fix-ceos-env-audit-rhu4ns-projects.vercel.app; HEAD 5910e48fd1600e735fe75300f3b276f9218df3ce |
| Ceos | main | 0 | Código e configuração validados; branch padrão preservada | Manter principal | HEAD 4950c8b0fa2706bd13f8b742b447518f38953ae3; principal real main |
| LoginAPICeos | master | 0 | Código e configuração validados; branch padrão preservada | Manter principal | HEAD eca822eb5c2e160fdde6d50c25acaa16f6d21efb; principal real master |
| MathAPI | master | 0 | Código e configuração validados; branch padrão preservada | Manter principal | HEAD ed2bdc2f97d396c8fee81b76d6ca8a4c292a20fe; principal real master |
| ceos-mensageria | main | 0 | Código e configuração validados; branch padrão preservada | Manter principal | HEAD a096cc6034da71fb22b675e195e046d7dc33b8a5; principal real main |
| CeosApp | main | 0 | Código e configuração validados; branch padrão preservada | Manter principal | HEAD 1b5a624dc48280183215cdb3697a1a1bd2663e2c; principal real main |

#### PR Docker #14: construção, scan e aplicabilidade

- Head validado `ab28de7b9464a373e0bd8936083dfc1974d678f4`; commits originais `f667b66` e `0e334c7` permanecem ancestrais da principal. Não houve rebase, force push ou resolução cega de conflitos.
- Base oficial estável Nginx 1.30.6 Alpine slim fixada pelo digest `sha256:e2355aa95529a7999dad94ddcb45a8768abf6fb0b204c93b1a3ffce477d7b893`. nginx.conf, código da aplicação, package/lock, Blob, AGENTS e configuração Vercel permaneceram idênticos à main anterior. O argumento público opcional de assets foi acrescentado ao Docker sem mudar seu default local.
- Docker smoke local e CI: build Node 22, rotas SPA, source maps ausentes e sentinelas sensíveis excluídas. Imagem Docker com Blob: **26/26** checks. Preview: **48/48** navegação/cálculos/responsividade e **26/26** Blob.
- Imagens finais local, smoke exportado e artefato CI exato concordam: **6 regras brutas (0 críticas, 1 alta, 0 moderadas, 5 baixas)**. Os SARIFs foram mantidos integrais; nenhum scanner foi desativado nem achado suprimido.
- A alta `CVE-2026-107891` tem correção oficial por backport no **musl 1.2.6-r3** instalado na imagem. O Scout sugere r6; o secdb e a receita Alpine 3.24 registram r3. A receita imutável e o checksum SHA-512 do patch foram conferidos, assim como versão e SHA-256 da libc no artefato CI. Portanto a análise não tratou esse alerta de versão como alta sem mitigação. Não se afirma que o scanner tenha retornado zero altos.
- XML/XSLT não estão instalados na variante slim, eliminando o conjunto anterior de CVEs desses pacotes sem remover funcionalidade usada pelo servidor estático. Permanecem cinco avisos baixos OpenSSL documentados. Avisos do estágio de build/ferramentas avaliados anteriormente não foram apagados nem declarados corrigidos por este scan de runtime.
- Run CI **43845033409**, artifact **14213524559**. Tar SHA-256 `5fcd0c926070be161c981f29264dcadbd61993c8a6bb55691321d17185c974a3`; image ID `sha256:59de4f1946742c43a185ef3b0450b8b95fe7b0eadf8ec7a71ac95a49c9a576e6`. O merge só ocorreu depois do scan desse artefato e dos demais checks aprovados.

Fontes primárias da triagem: [receita Alpine imutável com o backport](https://github.com/alpinelinux/aports/blob/8f79d39391b46d6dbf1800fb68b8212a21d5ee2e/main/musl/APKBUILD), [secdb Alpine 3.24](https://secdb.alpinelinux.org/v3.24/main.json), [aviso do mantenedor musl](https://www.openwall.com/lists/musl/2026/10/21/1), [Dockerfile oficial da base slim](https://github.com/nginx/docker-nginx/blob/4b9f658be76820b24e4ef4605413a5c08707a512/stable/alpine-slim/Dockerfile).

#### Produção, CI e limites de validação

Os quatro workflows pós-merge passaram: `43846307680`, `43846307755`, `43846307712`, `43846307718`. O deploy Vercel READY é **dpl_FLLeXrP9KVBRPZmYjkuq5S2YUSuy**, SHA **4950c8b0fa2706bd13f8b742b447518f38953ae3**. O smoke posterior passou em **20/20 HTTP e sessão** e **26/26 Blob/layout**. A produção continua em Vercel; integrar o Dockerfile não implantou a imagem Nginx. Não houve republicação de APIs Azure ou Function.

Login/cadastro, histórico, calculadoras, Meu IoT, dashboard, notificações, sessão Mobile, contratos de favoritos/funções personalizadas e pipeline Functions/filas mantêm as evidências funcionais anteriores; os hashes de aplicação/dependências não mudaram nesta consolidação. Não se repetiu toda a auditoria nem se gravaram medições, histórico, favoritos, funções ou comandos IoT reais. Os testes novos cobrem os arquivos e o impacto efetivamente alterados. Não há nova alegação de QA visual de telas que não existem no Web.

#### Previews e CSRF: decisão pendente do proprietário

O Preview do #16 mantém a evidência **17/20 HTTP**, sem ser classificado como sucesso integral. A consulta às configurações públicas confirmou a origem de produção permitida e a origem Preview ausente; não houve alteração em Azure, CORS, CSRF, cookies ou proteção Vercel.

Foi preparada, mas **não aplicada**, a inclusão de uma única origem estável exata em CORS_ORIGINS: `https://ceos-git-chore-consolidate-reviewed-depe-cd1f4e-rhu4ns-projects.vercel.app`. Não há wildcard, remoção de proteção ou mudança da origem de produção. A proposta preserva o valor anterior para rollback e registra que alterar App Settings pode reiniciar o App Service. Sua aplicação depende de confirmar que o Preview é necessário e autorizar essa alteração; depois devem passar login, refresh e logout na origem exata e o smoke de produção, mantendo a origem não confiável em 403.

Se os oito Previews não forem mais necessários, o plano é: obter confirmação do proprietário sobre o desuso por integrantes; preservar metadados e evidências dos deployments; revisar cada alias, regra Git/CI, env específica, proteção, PR e SHA; retirar somente o alias de branch correspondente após confirmar que não atende produção; manter os deployments imutáveis protegidos como evidência; reconferir recuperação pela principal e excluir somente aquele branch, uma operação por vez. devops requer atenção adicional ao trigger nominal do CI. Não excluir aliases antigos em lote nem tratar ausência de commits exclusivos como prova de desuso.

As variáveis Vercel continuam com os sete registros conhecidos e sem overrides de branch. A produção está vinculada a main. Nesta execução somente os aliases normais de produção e o alias do próprio PR Docker acompanharam seus novos deployments; os oito aliases históricos permaneceram intactos. O campo Git consultado não substitui confirmação humana de uso dos Previews.

#### Recuperação e pendências finais

Todas as tags de recuperação existentes foram comparadas por nome e SHA com o fechamento anterior e permanecem intactas, incluindo as quatro Snyk. Nenhuma nova tag de trabalho foi necessária: os dois commits Docker antes exclusivos agora estão alcançáveis pela main. Para recuperar contribuição arquivada, continuam válidos `git fetch origin --tags` e `git switch -c recovered/NOME SHA_OU_TAG_REGISTRADO`.

Pendências reais: confirmar o uso dos Previews antes de qualquer desativação; decidir se autoriza a origem Preview exata; acompanhar os cinco avisos baixos e a divergência do Scout sem ocultá-los. Não existe mais PR Docker aberto nesta fase. A matriz e o inventário estruturado delimitam a preservação comprovada por SHA, ancestralidade, tags e testes; não se faz uma afirmação absoluta de ausência de regressões fora desses cenários.

Evidências locais incrementais: `branch-cleanup-20261116/incremental/consolidation-evidence.json`, `current-inventory.json`, `docker-review.json`, SARIFs completos e `csrf-plan.json`. A atualização foi acrescentada à análise anterior e aos mesmos arquivos de relatório/inventário.

<!-- consolidation-final-2026-11-16:end -->

<!-- audit-2026-11-16:end -->

<!-- branch-mission-recheck-20261116:start -->
## Revalidação da missão de branches em 16/11/2026

Esta seção complementa as auditorias acima. Não reexecuta integrações já concluídas e não altera as evidências históricas. O inventário foi atualizado com fetch sem prune, refs remotas, todos os PRs disponíveis (menos de 100 por repositório), proteções, rulesets, workflows, CI dos HEADs principais, tags e deployments/aliases Vercel.

### Contagens desta revalidação

| Repositório | Principal | Remotas antes/depois | Locais antes/depois |
|---|---|---:|---:|
| Ceos | main | 10/10 | 10/10 |
| LoginAPICeos | master | 1/1 | 2/2 |
| MathAPI | master | 1/1 | 1/1 |
| ceos-mensageria | main | 1/1 | 2/2 |
| CeosApp | main | 1/1 | 2/2 |

Total: **14/14 remotas e 17/17 locais**. As quatro branches locais `feat/iot-wokwi-ptbr`, criadas após o fechamento anterior de 13 locais, explicam a diferença. O branch documental temporário desta atualização é contabilizado separadamente e pode ser removido somente após merge e CI; nenhum branch de trabalho é excluído.

### Matriz por repositório e branch

| Repositório | Branch (escopo) | Classe | Exclusivos | Alterações úteis / justificativa | PR | Deploy | Ação / resultado |
|---|---|---|---:|---|---|---|---|
| Ceos | chore/azure-api-migration (local/remote) | D | 0 | Conteúdo integrado, porém Preview existente; não há comprovação de desuso | #12 integrado | dpl_2YSMJALGu9GB4QsK8UNHL9zqA6bj | Preservado |
| Ceos | chore/consolidate-reviewed-dependencies (local/remote) | D | 0 | Conteúdo integrado, porém Preview existente; não há comprovação de desuso | #16 integrado | dpl_HvyU1TGe4Lnzc6VaG8APtiNtGb8L | Preservado |
| Ceos | feat/SCRUM-81-iot-multiusuario (local/remote) | D | 0 | Conteúdo integrado, porém Preview existente; não há comprovação de desuso | #9 integrado | dpl_2nvKyA79pSuh9vhFmqk3hipaRojW | Preservado |
| Ceos | feat/a02-private-blob (local/remote) | D | 0 | Conteúdo integrado, porém Preview existente; não há comprovação de desuso | #15 integrado | dpl_5MqCgMQzAyehsYQQKJYpMTcWDicc | Preservado |
| Ceos | feat/iot-wokwi-ptbr (local) | D | 0 | Trabalho IoT/pt-BR em andamento; commits exclusivos não representam alterações não commitadas; 7 arquivos não commitados | — | — | Preservado |
| Ceos | fix/SCRUM-81-refresh-outage (local/remote) | D | 0 | Conteúdo integrado, porém Preview existente; não há comprovação de desuso | #11 integrado | dpl_JDNhrymQzcAFCmHG5yJ1Cnn5v3NM | Preservado |
| Ceos | fix/SCRUM-81-unlinked-history (local/remote) | D | 0 | Conteúdo integrado, porém Preview existente; não há comprovação de desuso | #10 integrado | dpl_E4gkQvzs3SYxX22V8bCiDGpAuv6V | Preservado |
| Ceos | fix/a02-nginx-runtime (local/remote) | D | 0 | Conteúdo integrado, porém Preview existente; não há comprovação de desuso | #14 integrado | dpl_6L29HDCiRUZmu3EZZ9APpRqybuf5 | Preservado |
| Ceos | fix/ceos-env-audit (local/remote) | D | 0 | Conteúdo integrado, porém Preview existente; não há comprovação de desuso | #13 integrado | dpl_A4K3rmtXA4hpKRMqcuTbgphVVxKi | Preservado |
| Ceos | main (local/remote) | D | 0 | Branch principal real; publicação e código atual preservados | — | main | Preservado |
| Ceos | devops (remote) | D | 0 | Conteúdo integrado, porém Preview existente; não há comprovação de desuso | — | dpl_2SrYfs3zyb7V5TcPJmMK4bPyTkRb | Preservado |
| LoginAPICeos | feat/iot-wokwi-ptbr (local) | D | 0 | Trabalho IoT/pt-BR em andamento; commits exclusivos não representam alterações não commitadas | — | — | Preservado |
| LoginAPICeos | master (local/remote) | D | 0 | Branch principal real; publicação e código atual preservados | — | master | Preservado |
| MathAPI | master (local/remote) | D | 0 | Branch principal real; publicação e código atual preservados | — | master | Preservado |
| ceos-mensageria | feat/iot-wokwi-ptbr (local) | D | 0 | Trabalho IoT/pt-BR em andamento; commits exclusivos não representam alterações não commitadas; 13 arquivos não commitados | — | — | Preservado |
| ceos-mensageria | main (local/remote) | D | 0 | Branch principal real; publicação e código atual preservados | — | main | Preservado |
| CeosApp | feat/iot-wokwi-ptbr (local) | D | 0 | Trabalho IoT/pt-BR em andamento; commits exclusivos não representam alterações não commitadas; 5 arquivos não commitados | — | — | Preservado |
| CeosApp | main (local/remote) | D | 0 | Branch principal real; publicação e código atual preservados | — | main | Preservado |

Classe D indica uso operacional/desenvolvimento, não afirma proteção técnica de branch no GitHub. Nenhuma proteção técnica ou ruleset foi retornada pela consulta atual. Nas nove branches antigas do Web o conteúdo está integrado (condição A), mas o vínculo Preview determina preservação operacional D. `devops` também continua mencionado pelo CI. Não há branches B/C comprovadas pendentes nesta fotografia.

### Evidência de preservação e integrações

Todas as refs commitadas apresentam **zero commits exclusivos**, `git cherry` vazio e `git merge-tree --write-tree` igual à árvore principal. Essa combinação confirma integração do conteúdo commitado, inclusive merges/squashes, sem usar apenas ahead/behind. Os cinco HEADs principais permaneciam iguais ao fechamento anterior antes desta publicação documental. Todas as 23 tags de arquivamento existentes mantêm nome e SHA.

Os PRs citados como abertos na missão já estão integrados: [Ceos #14](https://github.com/RHU4N/Ceos/pull/14), merge `4950c8b`, e [Mensageria #4](https://github.com/RHU4N/ceos-mensageria/pull/4), merge `07e7a1a`. A consolidação de dependências Web #16 e os PRs documentais de Mensageria #5/#6 também permanecem integrados. Não há PR aberto no inventário atual e não foi necessário novo merge de runtime nem recuperar commit exclusivo.

Há trabalho não commitado preservado: Web 7 arquivos, firmware/Mensageria 13 e Mobile 5. A branch local de mesmo nome na LoginAPI está limpa. Os caminhos e SHA-256 desses **25 arquivos** constam na evidência local `branch-cleanup-20261116/recheck/inventory.json`; configurações ignoradas, credenciais e backups não foram abertos, movidos ou apagados. Zero commits exclusivos não significa ausência desse trabalho. A implementação em andamento não foi integrada, testada ou declarada concluída por esta missão de branches.

### Validação proporcional e estado publicado

O smoke atual de produção passou em **20/20** verificações: página, proxy/sessão, cookies, renovação, logout, rejeição de origem não confiável, leituras IoT e cálculo MathAPI. Somente operações normais de sessão usaram escrita; não foram criados usuários, histórico, medições ou comandos IoT. A Vercel continua READY no SHA `4950c8b`, deployment `dpl_FLLeXrP9KVBRPZmYjkuq5S2YUSuy`.

Azure consultado somente para leitura: LoginAPI e MathAPI Running, origem `master`; Function Running sem integração Git direta configurada. Nenhuma alteração Azure, Vercel, Terraform ou nova publicação da Function. Os workflows dos cinco HEADs principais retornaram sucesso. Os testes anteriores de Jest/build, navegação/cálculos/responsividade, Blob, sessão Mobile, contratos e Functions/Azurite continuam referenciados nas seções anteriores, pois os HEADs de aplicação não mudaram; não foram repetidos apenas para atualizar documentação. Isso não equivale a um novo teste nativo Mobile ou uma nova medição física ponta a ponta.

### Riscos e limites mantidos

Preservam-se os nove branches Web com Preview/alias até haver comprovação de desuso. A limitação histórica do Preview em 17/20 por origem CSRF não foi corrigida por alteração de ambiente nesta tarefa. O Docker #14 mantém a triagem já documentada: cinco avisos baixos e um alerta alto bruto do Scout com backport oficial verificado; não foi realizado novo scan nem declarado scanner sem altos.

Nenhuma exclusão de trabalho ou nova tag foi necessária nesta revalidação. Recuperação histórica continua disponível pelos SHAs/tags já registrados. O resultado é limitado às árvores, refs, arquivos preservados e cenários efetivamente verificados; não se declara ausência absoluta de perda ou regressões. Documentação acadêmica e projeto legado CeosB/ceos-b permaneceram intocados.

Evidências desta etapa: `branch-cleanup-20261116/recheck/{inventory,classification,vercel,azure}.json` e `production-smoke/production-smoke.json`. A publicação e CI deste adendo são registrados no fechamento local, para não gerar commits documentais recursivos.
<!-- branch-mission-recheck-20261116:end -->
