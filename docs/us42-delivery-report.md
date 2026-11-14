# Entrega SCRUM-81 / US42

Código implementado nos quatro repositórios: cadastro/pairing seguro por usuário, dashboard e histórico Web/Mobile, sensores variáveis, READ_ONCE assíncrono, caixa durável de comandos, leases, correlação, notificações persistentes globais e compatibilidade v1. O [guia completo](us42-platform.md) contém a matriz das dez subtarefas, contratos, limites, migração e rollback. Cadastro/comandos/notificações são extensões explícitas além da história original.

## Código e publicação

| Projeto | PR / versão | Verificação |
|---|---|---|
| Backend | [LoginAPICeos#12](https://github.com/RHU4N/LoginAPICeos/pull/12) e [#13](https://github.com/RHU4N/LoginAPICeos/pull/13), versão final `0dd73a4d9e41bf9256410c7f39e47e1c16957f91` | Render `dep-dbs9sfe417fc73f9p0j0` live; readiness autenticado e endpoints reais verificados |
| Mensageria | [ceos-mensageria#2](https://github.com/RHU4N/ceos-mensageria/pull/2), merge `45106de41158d54c41187aece28e227be6eaf1ad` | Azure deployment `26fcf79e-7e6c-4fcc-9a96-9172cc05a9be`; quatro funções registradas, Consumer habilitado |
| Web | [Ceos#9](https://github.com/RHU4N/Ceos/pull/9) e [#10](https://github.com/RHU4N/Ceos/pull/10), versão final `e72bc69c6fa181f33bcdb64bfc476e98dcd15ad2` | Vercel Production; [Meu IoT](https://ceos-puce.vercel.app/iot) HTTP200, bundle com API correta e módulos IoT/notificações |
| Mobile | [CeosApp#1](https://github.com/RHU4N/CeosApp/pull/1), merge `f2cfb929398681d25f79d369cff696b55e4f961a` | CI, bundle Android/Hermes, export Web e interação em emulador Android; evidências no próprio repositório |

Não houve criação de serviços, filas ou Storage Accounts, nem Terraform apply/destroy. A caixa durável de comandos reside no MongoDB; a fila Azure existente permanece exclusiva para medições. CEOS_IOT_COMMANDS_ENABLED=true no Backend e Azure após validar o dispositivo de teste, ingresso e persistência. Migração legada permanece desabilitada.

O pacote Azure anterior foi baixado antes da implantação e guardado apenas no arquivo local ignorado `rollback-us42-live.zip`, SHA256 `6adc1413e0e23f6435c6f401d93fcd01f79e2367d174127b4f773195fd0490a8`. Nenhuma credencial está neste relatório ou nos exemplos. Rollback exige desabilitar novos comandos e drenar/revisar v2 antes de voltar a um Consumer v1.

## Testes e evidências

* Backend: 61 testes unitários e 14 integrações com MongoDB descartável, incluindo ownership, IDs, leases, falha parcial, duplicação, revogação, expiração, notificações, cinco slots simultâneos, migração sem reatribuição e histórico preservado após desvinculação. CI, Newman e auditorias passaram.
* Mensageria: 40 testes e dez cenários reais isolados com Functions Host, Azurite, Express e MongoDB. [Evidência local](../functions/test/integration/us42-runtime-evidence.json). Ambos os contratos e poison/replay foram preservados; CI passou.
* Web: 27 testes/8 suites e build CI sem erros. O teste do Provider navega para uma calculadora e recebe a notificação global; outro confirma o acesso ao histórico de dispositivo desvinculado com controles de leitura desabilitados. Vercel e os checks de segurança passaram. Verificação HTTP do bundle publicado não substitui revisão visual no navegador.
* Mobile: dez testes, lint, verificação de parsing/imports JS por TypeScript, export Web e bundle Android/Hermes. Teste HTTP real verifica refresh concorrente, erro temporário e refresh inválido. QA no Pixel_5/Android17/Expo Go57.0.9 confirmou cadastro, pareamento, navegação, toast fora da área IoT, resultado, contador e persistência após reinício. [Evidência Android](https://github.com/RHU4N/CeosApp/blob/feat/SCRUM-81-iot-multiusuario/docs/evidence/us42-android-qa.json).
* Regressão MathAPI: 88 testes/10 suites aprovados, sem alteração de código no repositório.
* Firmware: exemplo ESP32 compilado com CLI1.6.0, core3.3.12, ArduinoJson7.4.3 e configuração de placeholders. [Evidência](us42-firmware-compile.json): 1.069.600 bytes de programa e 50.464 bytes de RAM estática. Não equivale a teste no hardware/Wokwi.
* Scanner de segredos: zero achados nos quatro repositórios.

[Evidência de execução nos serviços publicados](us42-production-evidence.json): cadastro/pareamento, push v2 com dois sensores, READ_ONCE completo com notificação única, expiração natural offline com notificação persistida e preservação do histórico após desvinculação. As chamadas percorreram Azure/Render/Atlas reais; o emissor era um dispositivo HTTP virtual de teste, identificado na conta técnica autorizada e desvinculado ao terminar. Isso não comprova leitura de hardware físico ou execução do projeto Wokwi. Dados do teste Android também não são prova de persistência de produção. [As filas principal e poison estavam vazias](us42-queue-health.json) após os testes.

## Situação do Jira

[SCRUM-81](https://ceoscalculadora.atlassian.net/browse/SCRUM-81) e [SCRUM-402](https://ceoscalculadora.atlassian.net/browse/SCRUM-402) permanecem em análise para revisão visual Web. SCRUM-394, 395, 396, 397, 398, 399, 400, 401 e 403 têm implementação e validação registradas para conclusão. Nenhuma outra história é encerrada por esta entrega. A matriz das dez subtarefas permanece no guia de arquitetura.

## Pendências reais

* Revisão visual Web em navegador: a conexão Browser desta sessão retornou lista vazia. SCRUM-402 e a US42 devem permanecer em análise até essa validação.
* Execução do firmware em ESP32/Wokwi com certificados e credencial privada provisionados. Não foram alteradas credenciais nem o projeto Wokwi público existente.
* iOS, build EAS assinado e distribuição em lojas não foram executados. As funcionalidades foram validadas no Android dentro do Expo Go.
* Web Push/push com app fechado e protocolos como MQTT estão fora dos adaptadores implementados; a interface informa apenas notificações persistentes e avisos durante uso/retorno à aplicação.
