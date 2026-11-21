# Publicação e rollback

## Destinos atuais e revisão Wokwi/pt-BR

O Backend atual é o App Service `loginapi-ceos` (branch master, Node 24), em
`https://loginapi-ceos.azurewebsites.net`; MathAPI também está no Azure.
O Web usa Vercel e o Mobile usa o fluxo Expo existente. O procedimento Render
abaixo é histórico, preservado como evidência da implantação inicial.

Nesta revisão somente firmware, apresentação Web/Mobile, testes e documentação
mudam. Não republicar a Function, mudar flags, desabilitar Consumer, limpar filas
ou executar Terraform para entregar essas alterações. Backend e contratos v1/v2
existentes são reutilizados. Consultar o [guia do projeto exato](wokwi-477515597045938177.md).

Publicar somente após revisão de diff, testes e CI: Preview Web antes de produção,
com origem HTTPS exata permitida já existente. Uma origem ausente não autoriza
relaxar CORS/CSRF nem introduzir wildcard. O Mobile deve passar lint, testes,
verificação de imports e export; QA no emulador usa API e MongoDB descartáveis.
Firmware privado precisa de validação própria antes de uso autenticado.

Rollback desta revisão: reverter os commits de apresentação e firmware por PR,
mantendo autenticação, banco, filas, histórico e recursos. Guardar a revisão e os
artefatos anteriores; nunca restaurar URLs antigas do Render como rollback.

## Procedimento histórico da implantação inicial

Usar somente os serviços existentes. Terraform não participa desta publicação.
Nunca executar apply, destroy, import ou reconstruir o state do Cloud Shell.

1. Executar testes unitários, sintáticos, contrato e integração isolada.
2. Auditar segredos com `node scripts/secret-scan.cjs` na raiz da mensageria e
   `node scripts/secret-scan.cjs --root=../LoginAPICeos`.
3. Publicar a PR da LoginAPICeos, base master, e verificar os checks.
4. Confirmar serviço Render `srv-d12shlruibrs73fiv2jg` no workspace confirmado
   `tea-csprf1q3esus73alabo0`. Guardar o commit/deploy anterior para rollback.
5. Configurar CEOS_SERVICE_KEY, CEOS_DEVICE_OWNERS e TRUST_PROXY_HOPS=1 no Backend.
   Preservar todas as outras variáveis. A associação deve apontar a conta cadastrada
   autorizada pelo usuário, nunca um ID pessoal fixo no código.
6. Aguardar deploy live e consultar /iot/internal/health com a chave.
7. Validar o destino Azure por ARM, não só pela saída resumida da CLI:
   `az resource show -g rg-ceos-iot-v0kc1f -n func-ceos-iot-v0kc1f --resource-type Microsoft.Web/sites`.
   Confirmar hostname, HTTPS e runtime Node 22.
8. Inspecionar metadados e formato das mensagens pendentes com peek, sem consumi-las.
9. Configurar segredo e Backend URL no Azure sem imprimi-los e definir
   `AzureWebJobs.processar_medicao_ceos.Disabled=true`.
10. Publicar código e verificar as funções registradas. Habilitar somente depois
    de Backend, índice, proprietário, segredo e integração estarem prontos.
11. Executar um evento controlado, comprovar quatro registros, consultar via JWT,
    repetir o mesmo evento e confirmar ausência de duplicatas.
12. Registrar evidências e atualizar a matriz; não concluir histórias sem essa validação.

O script com verificações está em scripts/deploy-code.ps1:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/deploy-code.ps1
# Somente após prontidão e análise das mensagens pendentes:
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/deploy-code.ps1 -EnableConsumer
```

O primeiro comando publica com Consumer desabilitado. O segundo repete as verificações
e publicação antes de habilitar. A opção PackagePath permite fornecer ZIP previamente
revisado, contendo host.json, package.json, package-lock.json e src na raiz.
A CLI usa config-zip sem build remoto no destino fixo, incluindo dependências
de produção JavaScript puro. Não incluir .env,
local.settings.json, state, tfvars, diretórios de testes ou caches.

No Windows PowerShell, gerar o pacote com
`powershell -NoProfile -ExecutionPolicy Bypass -File scripts/package-functions.ps1`.
O script inclui código, host, manifests e node_modules de produção, com separadores `/` nas entradas
ZIP. Não usar Compress-Archive para esse pacote Linux sem verificar os separadores:
na versão de PowerShell usada nesta execução ele produziu entradas com `\` e o
host não encontrou as funções. A publicação deve ser confirmada por function list
e pela resposta do endpoint, mesmo que a CLI informe sucesso.

O build remoto também incluiu ferramentas de desenvolvimento e produziu um pacote
de aproximadamente 649 MB, impróprio para a Function App de 512 MB. O empacotador
usa `npm ci --omit=dev --ignore-scripts` em uma pasta temporária ignorada e publica
o resultado pronto com `--build-remote false`. Não há módulos nativos entre essas
dependências de produção; não reutilizar este método para módulos nativos Windows
destinados a Linux sem compilar no ambiente correto.

O deploy deve usar Node.js 22 no Azure. A execução local registrada usa Node.js 24;
a CI usa Node.js 22 para validar a versão de destino. Um teste local não prova
que configuração, rede e credenciais de produção estejam corretas.

Rollback seguro: primeiro desabilitar processar_medicao_ceos no Azure; isso mantém
as mensagens para recuperação. No Backend, republicar o deploy anterior registrado
ou criar um revert por PR. Na Function App, republicar o pacote anterior guardado
antes da mudança ou construir a revisão anterior com os mesmos locks e publicar
no mesmo destino. Não apagar medições, índices, filas ou recursos. Revalidar o
Publisher e a disponibilidade do Backend antes de reativar. Rollback de código
não desfaz dados gravados e não deve tentar fazê-lo.

Uma cópia do pacote que estava publicado no Azure foi guardada localmente em
`.secrets/rollback-live-original.zip` (ignorado pelo Git). O comando de recuperação é:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/rollback-code.ps1 -PackagePath .secrets/rollback-live-original.zip
```

Esse pacote foi obtido do container de deploy existente e inclui as dependências
da versão anterior. O rollback foi preparado e validado estaticamente, sem ser
executado contra Azure durante a entrega.

Credenciais MongoDB apareceram no histórico antigo da LoginAPICeos. Rotacioná-las
e atualizar o segredo de ambiente; a remoção do arquivo atual não elimina a exposição.
