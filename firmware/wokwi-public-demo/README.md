# Demonstração MicroPython sem envio

Alternativa preparada para o projeto público
[477515597045938177](https://wokwi.com/projects/477515597045938177).
O diagrama e `bmp180.py` foram obtidos desse projeto e preservados sem alterações;
o driver continua atribuído ao código original, sem nova autoria declarada.
`main.py` é uma demonstração nova, com os mesmos pinos e quatro leituras.

Não há HTTP, token, pareamento ou persistência CEOS. Wi-Fi usa Wokwi-GUEST sem
senha; leitura ocorre pelo botão e a cada cinco segundos. Valores inválidos são
rejeitados. O marcador técnico CEOS_DEMO_MEDICAO mantém os campos e números do
JSON; as mensagens para pessoas usam pt-BR.

A tentativa anterior de edição não salva no navegador não gerou medições válidas.
Esta alternativa não foi executada com sucesso no simulador e não deve ser
apresentada como evidência de sensores ou ponta a ponta. O envio de código/binário
ao Wokwi permanece sujeito à autorização específica pendente; não usar esta pasta
como meio indireto de contornar o bloqueio. O original remoto permanece intacto.
