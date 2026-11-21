# Firmware ESP32 CEOS

Adaptação Arduino do circuito real do projeto público
[477515597045938177](https://wokwi.com/projects/477515597045938177).
O projeto original usa MicroPython; nenhum arquivo remoto foi salvo ou sobrescrito.

| Componente confirmado | Ligação |
|---|---|
| ESP32 DevKit C v4 | Alimentação 3V3/GND |
| DHT22 | Dados GPIO 15 |
| BMP180, I2C 0x77 | SDA 21, SCL 22 |
| Botão verde | GPIO 5/GND, pull-up interno |

São quatro medições de dois sensores. Não há DS18B20 no diagrama.
`diagram.json` preserva os bytes do original. Bibliotecas estão em `libraries.txt`.

Copie `config.h.example` para `config.h` local ignorado. O padrão é demonstração:
CEOS_DEMO_MODE=true e CEOS_PRIVATE_TRANSPORT=false, sem token ou chave. Lê os
sensores a cada cinco segundos ou ao apertar o botão e imprime valores em pt-BR.
Nesse modo não carrega nem altera credenciais/eventos anteriores da NVS.
Falha de sensor interrompe a coleta; não substitui por zero ou amostra inventada.

O guia de demonstração, compilação, limitações e configuração privada fica em
[docs/wokwi-477515597045938177.md](../../docs/wokwi-477515597045938177.md).
`wokwi.toml` aponta para os artefatos locais ignorados; é preciso compilar antes.
Enviar um binário ao site público exige autorização específica nesta sessão.

No modo privado, TLS verifica certificado/hostname com a raiz pública incluída.
O sketch bloqueia autenticação pelo gateway público Wokwi conhecido e exige
habilitação explícita do transporte privado. Não trocar por setInsecure.
READ_ONCE usa cache de valores/eventId, ACK e lease; um evento pendente não é
sobrescrito. O corpo HTTP é limitado a 16 KiB inclusive em respostas chunked.

Após até seis tentativas, o envio pausa e preserva o evento. `estado` informa
apenas a existência de pendência; `tentar` permite nova série manual com o mesmo
corpo. 401/403 exigem corrigir o pareamento privado; o comando não contorna a
revogação. HTTP 202 não é recibo de persistência: confirme COMPLETED no painel.

NVS/Preferences não habilita criptografia de flash por si só. Nunca publicar
configuração privada, imagem de flash, dumps NVS ou binários com tokens. Um token
de pareamento deve ser de uso único e retirado da configuração após uso. Mudança
de deviceId com identidade já gravada bloqueia transporte e preserva memória;
não há apagamento automático ou troca de dono.

O legado v1 continua opcional e desativado por padrão. Seu novo POST recebe UUID
no servidor; não promete a mesma deduplicação de retry HTTP do v2. Reprovisionar,
revogar, recuperar evento com lease expirado ou descartar pendência requer
procedimento privado revisado; o firmware não apaga dados para destravar o fluxo.
