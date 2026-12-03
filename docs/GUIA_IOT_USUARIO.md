# Meu IoT: guia de uso

Este guia explica como ligar uma estação meteorológica ao CEOS e acompanhar as medições. Você não precisa
programar nem configurar servidores.

A estação mede **temperatura**, **umidade** e **pressão atmosférica**. Com temperatura e umidade, o CEOS calcula
também o **ponto de orvalho**.

## Do que você precisa

- Uma conta no CEOS (site ou app Android).
- **Uma** destas opções:
  - **Simulador:** só o navegador do computador. A estação roda no site Wokwi, sem equipamento.
  - **ESP32 físico:** uma placa ESP32 já preparada com o programa do CEOS e com acesso a uma rede Wi-Fi.

## Simulador (Wokwi)

1. Entre no CEOS e abra **Meu IoT → Adicionar dispositivo**.
2. Escolha **Usar o simulador** e clique em **Abra a estação meteorológica no Wokwi**. O projeto abre em outra
   aba, já montado.
3. No Wokwi, clique no botão **▶** verde. Em cerca de 30 segundos, aparece na parte de baixo da página:

   ```text
   ASSOCIAR ESTE DISPOSITIVO
   ...
           K7P4-QX9M
   ```

4. Volte ao CEOS, digite o código (o hífen entra sozinho) e clique em **Continuar**.
5. Confira o modelo e os sensores e clique em **Associar dispositivo**.
6. O CEOS abre o **Painel** do dispositivo. No Wokwi, clique no **botão verde do circuito** para enviar uma
   medição. Ela aparece no Painel em alguns segundos.

Para mudar os valores medidos, clique no sensor DHT22 ou no BMP180 dentro do Wokwi e ajuste os controles.

Mantenha a aba do Wokwi aberta enquanto quiser receber medições. Ao fechar a aba, a simulação para e o
dispositivo aparece como **Desconectado** depois de alguns minutos.

## ESP32 físico

1. Ligue o ESP32 (na tomada, com uma fonte USB, ou no computador).
2. Aguarde cerca de 30 segundos. O código de associação aparece no monitor serial (ou na tela do aparelho, se
   houver uma).
3. No CEOS, abra **Meu IoT → Adicionar dispositivo**, escolha **Tenho um dispositivo**, digite o código e
   confirme.

O ESP32 precisa ter sido preparado uma vez por quem montou o equipamento: gravação do programa do CEOS e
configuração da rede Wi-Fi. Esse passo técnico está em
[`firmware/wokwi-micropython/README.md`](../firmware/wokwi-micropython/README.md). Se você recebeu a placa
pronta, não precisa fazer nada disso.

## Depois de associar

O Painel mostra o nome do dispositivo, o estado, o horário do último contato e o último valor de cada sensor,
com um pequeno gráfico.

| Estado | O que significa | O que fazer |
|---|---|---|
| **Conectado** | O dispositivo se comunicou há pouco e já enviou medições. | Nada. |
| **Aguardando medições** | Está ligado e associado, mas ainda não enviou nenhuma medição. | No simulador, clique no botão verde do circuito. |
| **Aguardando o dispositivo concluir a conexão** | Você confirmou o código; o aparelho ainda está recebendo a autorização. | Mantenha-o ligado por alguns segundos. |
| **Desconectado** | Não há comunicação recente. Pode estar desligado, sem internet ou ter reiniciado. | Ligue-o. Se ele mostrar um código novo, veja "Depois de reiniciar". |
| **Desconectado pelo usuário** | Você usou **Desconectar**. | Para voltar, digite o novo código em Adicionar dispositivo. |

O estado depende da última comunicação real do aparelho. O fato de ele estar cadastrado não basta para aparecer
como **Conectado**.

Outras ações:

- **Solicitar leitura:** pede uma medição agora. O resultado chega em alguns segundos; o sino de notificações
  avisa quando estiver pronto, mesmo que você esteja em outra página.
- **Histórico:** todas as medições, com filtro por sensor e por período.
- **Editar:** muda o nome e a descrição do dispositivo.
- **Calcular o ponto de orvalho com estas medições:** abre a calculadora já com os valores do dispositivo.

## Depois de reiniciar

Por segurança, o dispositivo não guarda a autorização quando é desligado. Ao reiniciar (ou ao rodar o simulador de
novo), ele mostra um **novo código**.

Digite esse código em **Adicionar dispositivo**. O CEOS **reconhece o equipamento** e mostra "Dispositivo
reconhecido", com o nome que você já usava. Basta confirmar: o histórico continua o mesmo e nenhum dispositivo
duplicado é criado.

## Desconectar ou remover

- **Desconectar:** o aparelho para de enviar medições, mas continua na sua lista com todo o histórico. Para
  voltar, digite o novo código que ele mostrar.
- **Remover:** tira o aparelho da sua conta. As medições antigas continuam disponíveis no histórico.

Nos dois casos, a autorização antiga do aparelho deixa de valer na hora.

## Problemas comuns

| Problema | Solução |
|---|---|
| "Código de associação inválido ou expirado." | O código vale 10 minutos e só pode ser usado uma vez. Use o código mais recente: o dispositivo gera outro sozinho quando o anterior expira (até 3 vezes; depois, reinicie a simulação ou o aparelho). |
| O código não aparece no Wokwi. | Espere até 1 minuto depois de clicar em ▶. Se aparecer uma mensagem de falha de rede ou de Wi-Fi, pare e inicie a simulação de novo. |
| Associei, mas o Painel não mostra valores. | No simulador, clique no botão verde do circuito. No ESP32, aguarde a próxima medição ou use **Solicitar leitura**. |
| O dispositivo aparece Desconectado. | Confira se ele está ligado e com internet. Se ele mostrar um código novo, digite-o em Adicionar dispositivo. |
| "Solicitar leitura" está desativado. | Já existe um pedido em andamento, ou o dispositivo está desconectado. Aguarde ou reconecte. |

Ainda com dúvidas? Escreva para [ceoscalculadora.suporte@gmail.com](mailto:ceoscalculadora.suporte@gmail.com).

## Privacidade e segurança

- Você nunca copia senhas, tokens ou chaves do dispositivo. A autorização vai direto do CEOS para o aparelho.
- Cada dispositivo tem a sua própria autorização, que pode ser cancelada a qualquer momento (Desconectar ou
  Remover).
- Um dispositivo só aparece na conta de quem digitou o código dele.
- O código de associação vale 10 minutos e só pode ser usado uma vez.
