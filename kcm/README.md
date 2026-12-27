# Controle de Som 3.1 para o KDE Plasma 6

Abra **Controle de Som 3.1** pelo menu de aplicativos ou pesquise o nome nas **Configurações do Sistema**. As alterações são aplicadas ao vivo. O menu oferece atalhos para cada aba. O ícone de bandeja foi removido.

| Aba | Tecla | O que você pode ajustar |
| --- | --- | --- |
| Mixer | Ctrl+1 | Aplicativos, dispositivos, volumes, mudo, ordem dos canais, perfis e crossfader |
| Equalizador | Ctrl+2 | Saídas 3.1 e estéreo, bandas, filtros, ganhos, atrasos, tons e perfis |
| Controles MIDI | Ctrl+3 | Controladoras, bancos, aprendizado, LEDs e entrada serial do Arduino |
| Wheels | Ctrl+4 | Toque, giro, sensibilidade e resposta dos discos |
| YouTube Music | Ctrl+5 | Conexão, ações do player e indicadores MIDI |

Em janelas estreitas, selecione a página na lista superior. Durante o aprendizado MIDI, Esc cancela a associação. O menu **Sessão** permite pausar os controles e escolher quando iniciá-los. O equalizador e a detecção multicanal continuam disponíveis durante a pausa.

## Funcionamento

- O KDE carrega o plugin C++ e QML `kcm_som31` na janela das Configurações do Sistema. O plugin usa o socket privado `$XDG_RUNTIME_DIR/som31/controle.sock`.
- `som31-controle.service` executa um único controlador C++/Qt, `som31-ctrl --serve`. Ele escuta eventos de áudio pelo PipeWire Pulse, controla MIDI via ALSA, porta serial e player, e detecta fontes multicanal. Com isso, os controles físicos funcionam mesmo com o KCM fechado.
- `som31.service` continua executando o motor C existente, `som31-perfis`. O inicializador nativo `som31-init` prepara as páginas de memória dos filtros ao iniciar o motor.
- Os ajustes e mapeamentos permanecem em `~/.config/som31`. O Python é usado em testes de desenvolvimento. O serviço e a interface são nativos.

## YouTube Music e Wheels

O atalho do player usa o lançador `~/.local/lib/som31/iniciar-youtube`. No login, `som31-yt-login` preserva a configuração existente de volume inicial em 30% e passa os argumentos ao mesmo lançador. A atualização só adapta a entrada de início automático já gerenciada pelo Som31.

Uma instância já aberta continua reproduzindo normalmente. Para carregar a extensão, encerre o player completamente quando for conveniente e abra-o pelo menu ou pelo login. Se a versão do Flatpak mudar, o lançador usa o aplicativo padrão por compatibilidade. Nesse caso, os recursos avançados de scratch dependem de uma extensão compatível. A extensão local e as credenciais do player ficam fora deste pacote de fontes. O lançador de referência fica em `packaging/iniciar-youtube`. O atalho oculto `net.knoellix.NativMix.desktop` preserva o identificador antigo para favoritos do KDE e encaminha a abertura ao KCM.

## Compilação e instalação

Esta atualização requer o KCM e os serviços nativos do Som31 já instalados no Kubuntu. O motor C, os filtros LADSPA, as rotas PipeWire e a integração local do player vêm da instalação original. Execute os comandos a partir da pasta deste arquivo, como usuário da sessão KDE. Para depurar pelo VS Code, siga o [guia da workspace](../README.md#depurar-no-vs-code).

A compilação requer C++20, CMake 3.22+, Ninja, ECM e KF6 KCMUtils 6.16+, Qt 6.8+ com Quick, DBus, Network e WebSockets, ALSA, GLib e libpulse. Em Kubuntu, os pacotes incluem `build-essential`, `cmake`, `ninja-build`, `pkg-config`, `extra-cmake-modules`, `libkf6kcmutils-dev`, `qt6-base-dev`, `qt6-declarative-dev`, `qt6-websockets-dev`, `libasound2-dev`, `libglib2.0-dev` e `libpulse-dev`. O CMake também procura os cabeçalhos do PulseAudio e o Qt WebSockets em `sdk/usr`. Use versões da mesma distribuição e do mesmo Qt. A instalação usa `qtpaths6`, `pkexec`, `jq`, `pactl` e `desktop-file-validate`.

```bash
bash build.sh
bash build.sh test
bash build.sh install
```

O primeiro comando só compila e prepara `build/stage`. O segundo roda testes do equalizador, MIDI, serial simulado, login e da interface em uma sessão isolada com PipeWire, WirePlumber e D-Bus próprios. A comparação das páginas de áudio usa Python 3 e dados de referência em `tests/eq_reference.bin.gz`. A bancada usa o motor de `../ferramentas/nativo/build` ou da instalação local. Para indicar outro caminho, defina `SOM31_ENGINE_DIR`. As imagens de cada aba ficam em `build/shots`.

O terceiro comando atualiza o plugin, o controlador e os auxiliares do KCM. O motor C e os filtros instalados permanecem ativos e inalterados. Apenas a cópia do plugin para a pasta de módulos do KDE requer autorização administrativa. O instalador atualiza o controlador na sessão do usuário e confere o PID do motor, o perfil, a mixagem e a saída padrão. O motor deve estar ativo. Feche e reabra as Configurações do Sistema se a versão anterior do plugin já estiver carregada.

## Diagnóstico e reversão

```bash
systemsettings kcm_som31 --args mixer
~/.local/lib/som31/nativo/som31-ctrl estado
systemctl --user status som31.service som31-controle.service
journalctl --user -u som31-controle.service -b -n 50
```

Para abrir outra aba, troque `mixer` por `eq`, `midi`, `wheels` ou `youtube`. O comando de estado informa a conexão do áudio, filtro, MIDI, USB e player. Um Arduino desconectado resulta em `usb=false`.

Os backups ficam em `~/.local/state/som31/backups/`. Para reverter os serviços e o menu, execute `bash rollback.sh` na pasta `kcm-…` da atualização escolhida. Use um backup de uma versão nativa compatível. Os backups anteriores à migração dependem dos arquivos do painel antigo, removidos da instalação. Os perfis atuais são preservados. O arquivo `ajustes.tar.gz` guarda uma cópia anterior dos ajustes sem as credenciais do YouTube Music. A entrada anterior de login está na pasta `login-…` e pode ser copiada de volta para `~/.config/autostart/`. A reversão do usuário mantém o plugin compartilhado instalado.
