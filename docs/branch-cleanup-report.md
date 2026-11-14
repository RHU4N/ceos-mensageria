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
