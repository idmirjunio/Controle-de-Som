# Controle de Som

Mixer, equalizador e controles MIDI para a instalação Som31 no Kubuntu.
Abra `Controle de Som.code-workspace` para editar o projeto.

| Diretório | Conteúdo |
|---|---|
| `app/` | Arquivos da aplicação, painel Python em `controle/` e adaptações do NativMix. |
| `ferramentas/` | Instalador para desenvolvimento, depuração do serviço, unidades systemd de referência e fontes C em `nativo/`. O README dessa pasta registra a arquitetura e os caminhos da instalação original. |
| `tests/` | Testes do processamento de áudio, dos controles e da interface. |
| `docs/` | Guias dos controles adaptativos e das controladoras. |

## Desenvolver e testar

1. Edite o código em `app/` ou `ferramentas/nativo/`.
2. Em **Terminal → Executar tarefa**, escolha **Controle de Som: testar projeto**. A tarefa compila o motor e executa os dois testes de áudio com configurações temporárias.
3. Para experimentar no equipamento, execute **Controle de Som: instalar e reiniciar serviços**. Essa tarefa repete os testes, atualiza os arquivos em `~/.local/lib/som31` e reinicia os três serviços do usuário. Há uma breve interrupção do áudio. Os arquivos substituídos ficam em `~/.local/state/som31/backups/`.
4. Para depurar o serviço instalado, selecione **1. Depurar serviço real (anexar)** após instalar a revisão que deseja investigar. Os breakpoints apontam para a cópia do projeto.

Pelo terminal, execute `bash ferramentas/testar.sh` ou `/usr/bin/python3 ferramentas/instalar.py`.
O instalador atualiza uma instalação Som31 existente com as rotas e serviços já configurados.

## Dependências

A compilação usa GCC, cabeçalhos PipeWire, SPA e LADSPA e a biblioteca PipeWire 0.3. Em Kubuntu os pacotes de desenvolvimento são `libpipewire-0.3-dev`, `libspa-0.2-dev` e `ladspa-sdk`. O compilador procura os cabeçalhos em `.sdk/` quando presente ou em `/usr/include`. A variável `SOM31_INCLUDE` permite selecionar outro diretório.

Use o Python do sistema com NumPy e PyQt6. O painel também usa as bibliotecas MIDI, serial e PulseAudio (`python3-mido`, `python3-rtmidi`, `python3-serial`, `python3-pulsectl`). Esta cópia de desenvolvimento inclui as dependências Python da instalação e os cabeçalhos do SDK como arquivos locais ignorados pelo Git. Em um novo clone, instale os pacotes correspondentes.

A integração com o player usa também os módulos Python `dbus` e `websockets`. A integração Wheels usa o Flatpak e os recursos locais da instalação existente. As configurações de usuário em `~/.config/som31` são mantidas pelo aplicativo.
