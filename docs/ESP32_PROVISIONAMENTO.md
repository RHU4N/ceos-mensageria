# ESP32 físico: Wi-Fi, associação e credencial após reiniciar (registro de decisão)

Data: 03/12/2026. Escopo: firmware MicroPython v2.2 (`firmware/wokwi-micropython`) e adaptação Arduino
(`firmware/esp32-ceos`). O guia para quem usa o CEOS está em [GUIA_IOT_USUARIO.md](GUIA_IOT_USUARIO.md).

## Situação atual

| Etapa | MicroPython v2.2 (Wokwi e placa) | Arduino (`esp32-ceos`) |
|---|---|---|
| Wi-Fi | `Wokwi-GUEST` no simulador; na placa, `WIFI_SSID`/`WIFI_SENHA` em `config_ceos.py`, gravado com Thonny ou `mpremote` | `config.h` compilado no binário |
| Associação | Código `XXXX-XXXX` + confirmação no CEOS (`/iot/device/claim`) | **Legado:** `deviceId` + token de pareamento copiado para `config.h` |
| Credencial (`deviceToken`) | Só na RAM; reiniciar exige novo código | NVS (`Preferences`), sem criptografia de flash |
| Reconexão após reiniciar | Novo código; desde 03/12 o CEOS **reconhece** o aparelho pelo `hardwareId` e já marca "Reconectar" (LoginAPICeos #31, Ceos #26, CeosApp #11) | Mantém a credencial; se revogada, exige novo token manual |

A tela "Configuração manual" (cadastro com JSON e token de pareamento) saiu da Web e do app em 03/12. As rotas
`POST /iot/devices`, `/rotate` e `/iot/device/pair` continuam na API para desenvolvimento. **Pendência:** migrar o
sketch Arduino para a associação por código, como no MicroPython; até lá, ele só funciona em configuração de
desenvolvimento.

## 1. Configurar o Wi-Fi sem programar

| Opção | Simplicidade para o usuário | Segurança | MicroPython | Arduino | Custo |
|---|---|---|---|---|---|
| Arquivo `config_ceos.py` / `config.h` (atual) | Baixa: exige ferramenta de programação | Senha do Wi-Fi em texto na flash | Sim | Sim | Zero |
| **Portal de configuração (SoftAP)**: a placa cria a rede `CEOS-XXXX`; o celular conecta e abre uma página para escolher a rede e digitar a senha | **Alta:** só um celular, sem app | Senha do Wi-Fi na flash da própria placa (prática comum); rede de configuração aberta só enquanto não há Wi-Fi salvo, com senha impressa na etiqueta ou WPA2 com código exibido no Serial | Sim (`network.AP_IF` + servidor HTTP pequeno; atenção ao limite de memória) | Sim (biblioteca WiFiManager) | Zero |
| Provisionamento Wi-Fi da Espressif (SoftAP/BLE + app "ESP SoftAP/BLE Prov") | Média: exige instalar o app da Espressif | Boa (sessão com PoP) | Não suportado | Sim (`WiFiProv`) | Zero |
| BLE com o app CEOS | Alta, depois de pronto | Boa | Possível, mas sem biblioteca pronta | Sim | **Alto:** módulo nativo BLE no Expo (development build), novas permissões Android e protocolo próprio |
| Improv Wi-Fi pela USB + ESP Web Tools (página que grava o firmware e configura o Wi-Fi pelo Chrome) | Alta para quem **prepara** a placa | Boa (cabo local) | Exige firmware MicroPython customizado | Sim | Baixo |

**Recomendação:** portal de configuração (SoftAP). É a opção mais simples para o usuário final, funciona nas duas
linguagens, não depende de app de terceiros nem de navegador específico e não custa nada. Para **preparar** a placa
(gravar o firmware uma vez), a recomendação é uma página com ESP Web Tools e um binário Arduino pronto.

Não implementado nesta rodada:

- o firmware MicroPython v2.2 foi validado no Wokwi real e na produção para a apresentação de 05/12/2026, e o portal
  precisa de memória que o carregador em blocos ainda não provou ter;
- nenhuma placa física foi usada nesta revisão, e um portal de configuração não deve ser declarado pronto sem teste
  em hardware real.

No Wokwi, o Wi-Fi já é automático (`Wokwi-GUEST`), então o simulador não precisa desse passo.

## 2. Credencial depois de reiniciar

Requisitos: não pedir nova associação a cada reinício, não colocar segredo fixo no firmware público, não gravar
credencial em texto simples sem proteção e não perder a revogação.

| Opção | Reinício sem ação do usuário | Proteção da credencial | Revogação | Observações |
|---|---|---|---|---|
| **A. Só RAM + reconhecimento (atual)** | Não: um novo código e um toque em "Confirmar" | Máxima: nada fica gravado | Sim | Implementado. Também é o comportamento correto no Wokwi, que não guarda arquivos entre execuções |
| B. Gravar o `deviceToken` na flash sem criptografia | Sim | **Fraca:** quem tiver a placa e um cabo USB lê o token (`esptool read_flash`) | Sim (Desconectar/Remover) | Rejeitada: viola "não gravar credencial em texto simples" |
| C. Criptografia de flash + NVS criptografada (ESP-IDF/Arduino) | Sim | Boa: a chave fica em eFuse, dentro do chip | Sim | Exige gravar eFuses (**irreversível** por placa) e firmware Arduino/ESP-IDF; o MicroPython oficial não habilita isso |
| D. Chave privada gerada na placa + desafio assinado | Sim | Igual a C (a chave privada precisa da mesma proteção) | Sim | Na ESP32 clássica (DevKit), sem periférico HMAC/DS, não protege mais que C |
| E. API aprovar a reconexão só porque o `hardwareId` coincide | Sim | **Nenhuma:** o `hardwareId` é declarado pelo próprio aparelho e pode ser falsificado | — | Rejeitada |

**Decisão:** manter A, que já elimina a parte confusa (escolher "Reconectar" e entender o código), e adotar C
**somente** quando houver um firmware Arduino de produção, com a criptografia de flash ativada por quem prepara a
placa.

Com C, o fluxo continua seguro:

- o token só é gravado depois da associação por código;
- **Desconectar**, **Remover** e a reconexão com novo código invalidam a credencial na API (`credentialHash`), e o
  aparelho volta a pedir um código ao receber `401` ou `403`;
- nenhum segredo fica no repositório nem no binário publicado.

## 3. Recuperação automática que já existe no firmware v2.2

- **Wi-Fi:** 3 tentativas no início; durante o uso, cada chamada reconecta se a rede caiu.
- **Código expirado:** a placa gera outro sozinha (até 3 por inicialização) e repete o pedido se a rede falhar.
- **Envio de medição:** até 6 tentativas com o mesmo `eventId`, então não há duplicação (a API e a Function
  deduplicam por idempotência). Depois disso, o envio pausa e o evento é preservado até o próximo toque no botão.
- **Credencial revogada:** ao receber `401` ou `403` na consulta de comandos, a placa volta a pedir um código.
- **TLS:** o certificado e o nome do servidor são sempre verificados; não existe modo sem verificação.

## Pendências

1. Migrar o sketch Arduino para a associação por código (`/iot/device/claim` + `/claim/poll`).
2. Portal de configuração de Wi-Fi (SoftAP), primeiro no Arduino e depois no MicroPython, se houver memória.
3. Firmware Arduino de produção com criptografia de flash (opção C) e página ESP Web Tools para gravação.
4. Teste em ESP32 físico. Nenhum hardware real foi usado nesta revisão.
