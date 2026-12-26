# Destino Vercel (Hobby + Vercel Queues)

Segundo destino de publicação da mesma base `functions/`. O destino Azure não muda.
Vercel Queues está em beta.

## Arquitetura e paridade

| Azure | Vercel |
| --- | --- |
| `POST /api/iot/measurements` (token do dispositivo) | mesmo caminho e respostas |
| `POST /api/registrar-leitura` (function key) | mesmo caminho; `CEOS_FUNCTION_KEY` em `x-functions-key` ou `?code=` |
| Storage Queue `ceos-iot-medicoes` | tópico `ceos-iot-medicoes`, retenção de 7 dias; duplicatas absorvidas pela persistência idempotente (`idempotencyKey`), como no Azure |
| `maxDequeueCount` 5, visibilidade 30 s | reentrega a cada 30 s; na 5ª falha registra o dead-letter |
| poison queue | `POST /iot/internal/dead-letters` na LoginAPI; só confirma após `success: true` |
| timer de 15 s (`/iot/internal/dispatch`) | não existe: a LoginAPI despacha no próprio processo |

Núcleo compartilhado em `functions/src`; o adaptador fica em `src/vercel` e as rotas em `api/`.
Se o dead-letter não for aceito, a mensagem continua na fila (a cada 5 min a partir da 6ª
entrega). Cada nova entrega tenta antes persistir a leitura; a persistência é idempotente.

A fila usa `QueueClient` do SDK: mensagens pendentes são entregues ao deployment que as publicou
(a classe `Queue`, que segue o deployment atual, foi recusada com `ForbiddenError` neste plano).
Antes de um rollback ou de apagar um deployment, confirme que não há mensagens pendentes nele.

## Projeto na Vercel

Criar um projeto **próprio**, separado do frontend:

- Root Directory: `functions`
- Framework Preset: Other (`framework: null` no `vercel.json`)
- Build Command: vazio; Install e Output vêm do `vercel.json`
  (`npm ci --omit=dev ...`, `public/`). Não remover `outputDirectory`: sem ele os fontes
  poderiam ser servidos como arquivos estáticos.
- Node.js 22 ou superior; Fluid Compute habilitado (padrão).
- OIDC habilitado (padrão): o SDK autentica na fila sem segredo próprio.
- Região de função: escolher a mais próxima da LoginAPI. Não trocar com mensagens pendentes,
  pois cada mensagem fica na região em que foi publicada.

O hostname de produção é o que os dispositivos devem usar; URLs de preview ficam atrás da
Deployment Protection.

## Variáveis de ambiente (Production)

| Nome | Obrigatória | Uso |
| --- | --- | --- |
| `CEOS_BACKEND_URL` | sim | origem HTTPS da LoginAPI |
| `CEOS_SERVICE_KEY` | sim | mesma chave da LoginAPI (32+ caracteres) |
| `CEOS_FUNCTION_KEY` | para `/api/registrar-leitura` | 32+ caracteres; sem ela a rota responde 401 |
| `CEOS_BACKEND_TIMEOUT_MS` | não | padrão 10000 (máximo 60000) |
| `CEOS_DEVICE_ID` | não | dispositivo padrão da rota legada |

Marcar as chaves como *Sensitive*. Não definir `CEOS_ALLOW_LOCAL_HTTP`. Não apontar Preview
para o backend de produção. Alterar variável exige novo deploy.

## Publicação e verificação

1. Publicar antes a LoginAPI com `/iot/internal/dead-letters`.
2. Importar o repositório (ou `vercel link` + `vercel deploy --prod` na raiz do repositório,
   com o Root Directory configurado).
3. Sem alterar dados: `POST /api/iot/measurements` e `/api/registrar-leitura` sem credencial
   devem responder 401; `GET /src/consumer.js` e `/host.json` devem responder 404.
4. Confirmar no dashboard que `api/queues/processar-medicao` aparece como consumidor.
5. Um evento controlado somente com autorização; conferir os quatro registros.
6. Só depois trocar a URL do firmware. Manter o Azure até o fim da fila antiga: as mensagens
   da Storage Queue **não** migram sozinhas.

## Inspeção e recuperação

- Dashboard: Observability → Queues → `ceos-iot-medicoes` (publicadas, recebidas,
  confirmadas, reentregas, *retry depth*, idade). Não mostra payload nem permite purgar.
- Logs das funções (retenção curta no Hobby): filtrar `"etapa":"dead-letter"` e
  `"resultado":"falha"`. Os logs não contêm payload nem chaves.
- O payload das falhas definitivas fica na LoginAPI (coleção `iot-dead-letters`, expira em
  30 dias, sem campos sensíveis). Corrigir a
  causa e reenviar o mesmo payload a `/iot/internal/measurements` com a chave de serviço,
  preservando `eventId` e `idempotencyKey`. Os scripts `poison:*` valem só para o Azure.
- Backend fora do ar: nada a fazer em até 7 dias; restaurar e a fila reentrega.
  Depois de 7 dias a mensagem expira **sem** dead-letter, portanto acompanhar a idade.
- Não renomear `api/queues/processar-medicao.mjs` nem o tópico com mensagens pendentes: o
  nome do grupo consumidor deriva do arquivo.
- Parar o consumo em emergência: remover o gatilho ou pausar o projeto (a pausa também
  interrompe o recebimento de leituras).

## Limites frente ao Azure

- Hobby: 1 milhão de operações de fila por mês inclusas (cada envio, entrega e confirmação conta como operação). É um plano de uso não comercial.
- Retenção máxima de 7 dias; sem poison queue nativa nem peek/replay pelo painel.
- Entrega ao menos uma vez, sem ordem garantida.

Referências: [SDK](https://vercel.com/docs/queues/sdk),
[conceitos](https://vercel.com/docs/queues/concepts),
[limites](https://vercel.com/docs/queues/pricing).
