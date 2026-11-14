# Situação da entrega — 14/11/2026

## Resultado verificado

Implementação funcional nos repositórios ceos-mensageria e LoginAPICeos. MathAPI,
Ceos e CeosApp foram auditados e preservados. Nenhuma branch foi excluída.
As cinco principais estavam sincronizadas após git fetch. A branch US20 possui
três commits exclusivos; as partes úteis já constam da principal por squash e
alterações posteriores. O relatório completo registra commits e diferenças.

Arquitetura: Wokwi/ESP32 → Function HTTP → Azure Queue Storage → Queue Trigger →
LoginAPICeos → Repository/MongoDB → REST com JWT. Sem RabbitMQ, US42 ou Terraform apply.

Backend: [PR #9](https://github.com/RHU4N/LoginAPICeos/pull/9), integrada preservando
os commits 9dcfc79 (integração), 61dda4d (testes/CI) e 6e32ee6 (documentação).
Merge c4642faf7b3e2532564455ef8b07addf502b12d8. Deploy Render
dep-dbs3nc5bedkc73bnp8m0 confirmado live em 14/11/2026.
O deploy anterior para referência de rollback é dep-dbec8he7bikc73b391d0,
commit d9707024152269643b7249648b561ddf83c31fbd.

## Testes executados

| Camada | Resultado | Evidência |
| --- | --- | --- |
| Backend antes da mudança | 55 testes / 16 suítes aprovados | Jest local |
| Backend atualizado | 61 testes / 17 suítes aprovados | Jest local e CI Node 22 |
| MongoDB isolado | 7 cenários aprovados | tests/integration/iot.integration.cjs |
| Mensageria | 40 testes esperados após regressão de fração ISO; atualizar com execução final | functions/test/*.test.js |
| Ponta a ponta local | 7 cenários aprovados | local-e2e-evidence.json |
| REST legado | Build, duas suítes Newman e segurança aprovados na PR #9 | GitHub Actions da LoginAPICeos |
| Análise sintática | Aprovada nos dois repositórios | npm run lint (node --check) |
| Segredos atuais | Nenhum achado nos arquivos versionáveis | scripts/secret-scan.cjs |
| Histórico Backend | URIs MongoDB autenticadas encontradas | Rotação necessária; valores omitidos |

Os cenários ponta a ponta executam o Functions host 4.16.1, Azurite 3.37.0,
Backend Express real e MongoDB real descartável. Comprovam HTTP/binding/Queue Trigger,
quatro gravações, consulta JWT, duplicatas, falha HTTP 503, cinco tentativas,
criação de poison, recuperação revisada e compatibilidade Base64 legada.
Não são testes contra o Azure ou MongoDB Atlas de produção.

Foi descoberta e corrigida uma diferença real do output binding: remoção de zeros
finais da fração de segundos. O teste inicial falhou, a implementação foi corrigida
e o teste completo passou. Evidências de falha não são apresentadas como sucesso.

## Situação publicada

Azure validado na assinatura selecionada após renovação de login: destino correto,
Node.js 22, FC1, East US 2, HTTPS obrigatório. A fila principal contém duas mensagens
legadas válidas, com IDs de evento b85396f6-75d3-477b-82da-4975f2d95041 e
e1324f06-89fa-4f33-ba10-48266e12d7fd, inspecionadas via peek sem remoção.
A poison queue não existia na inspeção real; sua criação foi demonstrada localmente.

O endpoint HTTPS interno do Backend está acessível e reconhece a chave de serviço.
O health retorna 503 IOT_OWNER_UNAVAILABLE: a conta informada pelo usuário não foi
encontrada ou está inativa no banco do serviço publicado. O mapa usa o e-mail
fornecido somente em configuração protegida, sem ID pessoal fixo no código.

O Consumer está explicitamente desabilitado até a prontidão do proprietário.
Não foi enviado evento destrutivo para produção. Não há, ainda, nova evidência de
persistência Atlas ou consulta JWT publicada do fluxo Azure nesta execução.
O teste Wokwi anterior é evidência relatada pelo usuário, não uma repetição física.

## Pendências para conclusão

Ativar/cadastrar a conta autorizada, verificar health interno, publicar/verificar o
código Functions no destino existente e habilitar o Consumer. Depois, executar um
evento controlado, consultar via JWT do proprietário, repetir o mesmo evento,
confirmar quatro registros lógicos e ausência da mensagem principal. Verificar
poison no Azure sem descartar evidências. Rotacionar os segredos MongoDB históricos.

Nenhuma das três histórias deve ser marcada concluída enquanto essa validação
publicada estiver pendente. A matriz contém o status individual das 36 subtarefas.

## Publica??o GitHub da mensageria

[PR #1](https://github.com/RHU4N/ceos-mensageria/pull/1), com commits a2da353
(Queue Trigger), c611cec (poison), 6ce34d0 (testes) e afaeb4c (documenta??o).
A CI Node.js 22 passou em testes unit?rios, contrato, segredos e fluxo completo
com runtime real: [execu??o](https://github.com/RHU4N/ceos-mensageria/actions/runs/43587306642).
As verifica??es HTTPS do Backend est?o em live-backend-evidence.json.

A primeira publica??o Functions foi aceita pela CLI, mas o endpoint retornou 404.
A inspe??o identificou entradas ZIP com separadores Windows. Foi acrescentado
um empacotador com caminhos POSIX; a corre??o est? sendo republicada e s? ser?
considerada conclu?da ap?s verificar o endpoint e os triggers.

## Corre??o do pacote de produ??o

O build remoto incluiu ferramentas de teste e gerou aproximadamente 649 MB.
O pacote com apenas depend?ncias de produ??o tem 5.685.020 bytes, foi publicado
sem build remoto (deploy d96ee401-d654-4c40-972b-ade44cad2ade) e as duas fun??es
voltaram a aparecer no Azure. O Publisher respondeu 401 sem chave e 400 com
chave para corpo inv?lido. O pacote remoto anterior foi preservado para rollback.

O usu?rio autorizou criar uma conta t?cnica CEOS IoT, pois o e-mail inicialmente
informado era do simulador. A conta foi cadastrada via API (201), com senha gerada
e guardada somente em .secrets/technical-owner.json. O dispositivo est? sendo
associado a essa conta na configura??o protegida do Backend.
