# Controle de Som 3.1 para o KDE Plasma 6

Abra **Configurações do Sistema → Entrada e saída → Som 2.0 → Controle de Som 3.1**. O subgrupo também reúne **Virtualização de Som** quando esse módulo está instalado. Se houver apenas um módulo, o KDE o abre diretamente. O menu de aplicativos mantém os atalhos para cada aba. As alterações são aplicadas ao vivo.

| Aba | Tecla | O que você pode ajustar |
| --- | --- | --- |
| Mixer | Ctrl+1 | Aplicativos, dispositivos, volumes, mudo, ordem dos canais, perfis e crossfader |
| Equalizador | Ctrl+2 | Saída padrão do KDE, bandas, filtros, ganhos, atrasos e tons |
| Controles MIDI | Ctrl+3 | Controladoras, bancos, aprendizado, LEDs e entrada serial do Arduino |
| Wheels | Ctrl+4 | Toque, giro, sensibilidade e resposta dos discos |
| YouTube Music | Ctrl+5 | Conexão, ações do player e indicadores MIDI |

Em janelas estreitas, selecione a página na lista superior. Durante o aprendizado MIDI, Esc cancela a associação. O menu **Sessão** permite pausar os controles e escolher quando iniciá-los. O equalizador e a detecção multicanal continuam disponíveis durante a pausa.

## Funcionamento

- O KDE carrega o plugin C++ e QML `kcm_som31` na janela das Configurações do Sistema. O plugin usa o socket privado `$XDG_RUNTIME_DIR/som31/controle.sock`.
- `som31-controle.service` inicia com a sessão gráfica do KDE e executa um único controlador C++/Qt, `som31-ctrl --serve`. Ele aguarda o PipeWire Pulse e a saída padrão, controla MIDI via ALSA, porta serial e player, e detecta fontes multicanal. Em **Sessão**, a opção **Ativar controles ao entrar no KDE** define se o mixer e as controladoras começam ativos ou em pausa. O serviço mantém a detecção de saídas e o equalizador nos dois casos.
- O Master e o equalizador acompanham a saída padrão do KDE, física ou virtual. A lista em **Equalizador → Saída do KDE** mostra as saídas existentes. Escolher outra saída nessa lista também muda o padrão do sistema. O Som31 respeita o perfil da placa e os canais anunciados pelo dispositivo.
- `som31-init` prepara a memória dos filtros. O controlador liga `som31-filtro` à saída selecionada pelo número de série do PipeWire. O filtro aceita de 1 a 32 posições distintas anunciadas pelo PulseAudio, incluindo mono, AUX, quadrifônico, 2.1, 5.1 e 7.1. O equalizador só aparece conectado depois que cada porta está ligada à posição correspondente no destino. Se faltarem posições, houver duplicatas ou a ligação falhar, o áudio segue direto e o mixer continua disponível.
- Para que o Chrome e outros clientes Pulse consigam iniciar a reprodução, o filtro recebe áudio como uma saída virtual de baixa prioridade. Ele pode aparecer no `pactl` ou em outros mixers como **Equalizador Som31** (`som31.eq`). Mantenha a saída desejada como padrão do KDE. O KCM exclui o próprio filtro e a saída temporária `auto_null` da lista de destinos.
- O canal associado à antiga placa passa a controlar o Master. O EQ usa os ajustes de estéreo antes chamados de verde e os de 3.1 nos respectivos mapas. Os outros ajustes permanecem no arquivo de perfis para compatibilidade.
- Os ajustes e mapeamentos permanecem em `~/.config/som31`. O Python 3 é usado nos testes e na atualização da extensão Wheels durante a instalação. O serviço e a interface são nativos.

## Equalização por canal

Para dar um nome ao canal, selecione-o na aba **Equalizador**, clique em **Renomear canal…** ou pressione **F2** e salve. Deixe o campo em branco e salve para voltar ao nome original. Os nomes ficam associados à saída e ao mapa de canais, aparecem também nos controles de faixa e acompanham a exportação dos perfis. Renomear um canal preserva o roteamento e os ajustes de áudio.

Em mapas novos, cada posição tem 11 bandas, ganho, atraso, polaridade, mudo, solo, teste e medidor próprios. A aba Equalizador mostra os canais na ordem anunciada. Em uma placa com AUX0 a AUX3, o estéreo usa o primeiro par. Os demais canais podem receber sinais independentes. AUX3 não indica um subwoofer. A identificação do subwoofer vem da posição LFE.

O controlador guarda os novos perfis em `perfis.json` por nome da saída e mapa ordenado. Salvar, restaurar e copiar bandas atuam no perfil selecionado. A exportação inclui todos os mapas e a importação mantém os mapas ausentes no arquivo. O estéreo e o par AUX0/AUX1 continuam usando o perfil verde. A combinação FL, FR, FC e LFE mantém o processamento 3.1 especializado.

O campo `mapa` do comando `som31-ctrl estado` lista as posições do equalizador. Para conferir as ligações, execute `pw-link -l` e procure as saídas de `som31.dsp`.

## YouTube Music e Wheels

O atalho do player usa o lançador `~/.local/lib/som31/iniciar-youtube`. No login, `som31-yt-login` preserva a configuração existente de volume inicial em 30% e passa os argumentos ao mesmo lançador. A atualização só adapta a entrada de início automático já gerenciada pelo Som31.

Uma instância já aberta continua reproduzindo normalmente. Para carregar a extensão, encerre o player completamente quando for conveniente e abra-o pelo menu ou pelo login. Se a versão do Flatpak mudar, o lançador usa o aplicativo padrão por compatibilidade. Nesse caso, os recursos avançados de scratch dependem de uma extensão compatível. A extensão local e as credenciais do player ficam fora deste pacote de fontes. O lançador de referência fica em `packaging/iniciar-youtube`. O atalho oculto `net.knoellix.NativMix.desktop` preserva o identificador antigo para favoritos do KDE e encaminha a abertura ao KCM.

## Compilação e instalação

Esta atualização requer o KCM e o controlador nativo do Som31 já instalados no Kubuntu. A compilação inclui os [filtros do PipeWire](../ferramentas/README.md). O processamento requer o suporte a filtros inteligentes do WirePlumber. Execute os comandos a partir da pasta deste arquivo, como usuário da sessão KDE. Para depurar pelo VS Code, siga o [guia da workspace](../README.md#depurar-no-vs-code).

A compilação requer C++20, CMake 3.22+, Ninja, ECM e KF6 KCMUtils 6.16+, Qt 6.8+ com Quick, DBus, Network e WebSockets, ALSA, GLib e libpulse. Em Kubuntu, os pacotes incluem `build-essential`, `cmake`, `ninja-build`, `pkg-config`, `extra-cmake-modules`, `libkf6kcmutils-dev`, `qt6-base-dev`, `qt6-declarative-dev`, `qt6-websockets-dev`, `libasound2-dev`, `libglib2.0-dev` e `libpulse-dev`. O CMake também procura os cabeçalhos do PulseAudio e o Qt WebSockets em `sdk/usr`. Use versões da mesma distribuição e do mesmo Qt. A instalação usa `qtpaths6`, `pkexec`, `jq`, `pactl` e `desktop-file-validate`.

```bash
bash build.sh
bash build.sh test
bash build.sh install
```

O primeiro comando só compila e prepara `build/stage`. O segundo roda testes do equalizador, MIDI, serial simulado, login e da interface em uma sessão isolada com PipeWire, WirePlumber e D-Bus próprios. A comparação das páginas de áudio usa Python 3 e dados de referência em `tests/eq_reference.bin.gz`. A bancada usa o motor de `../ferramentas/nativo/build` ou da instalação local. Para indicar outro caminho, defina `SOM31_ENGINE_DIR`. As imagens de cada aba ficam em `build/shots`.

A bancada inicia o controlador antes de disponibilizar o áudio e verifica o fim da reprodução pelo Pulse em estéreo e 3.1. Com Google Chrome ou Chromium e FFmpeg instalados, também reproduz um vídeo WebM local em um perfil temporário do navegador. O teste exige que o vídeo termine e que o equalizador processe o áudio. Para repetir os testes de áudio após compilar, execute `bash tests/bench.sh audio`. O teste `bash tests/service.sh` verifica a habilitação para o login e a reversão em uma pasta temporária.

O terceiro comando atualiza o plugin, o controlador e os auxiliares do KCM. Com autorização administrativa, o componente `Som31Kcm` instala o plugin na pasta de módulos do KDE e registra o subgrupo `som20` em `/usr/share/systemsettings/categories/settings-som20.desktop`. O teste `bash tests/category.sh` usa `qtplugininfo6` para conferir se o plugin compilado aponta para o subgrupo em uma instalação temporária. Feche e reabra as Configurações do Sistema se a versão anterior já estiver carregada.

O instalador faz backup, habilita o serviço para os próximos logins, inicia o controlador atualizado e confere a mixagem e a saída padrão. A preferência de pausa dos controles é preservada. Quando encontra a extensão local do Som31, o instalador guarda uma cópia do arquivo original e atualiza o limite do pitch para 200%. Reabra o YouTube Music para carregar a versão atualizada.

## Diagnóstico e reversão

```bash
systemsettings kcm_som31 --args mixer
~/.local/lib/som31/nativo/som31-ctrl estado
systemctl --user status som31-controle.service
systemctl --user is-enabled som31-controle.service
pactl get-default-sink
journalctl --user -u som31-controle.service -b -n 50
```

Para abrir outra aba, troque `mixer` por `eq`, `midi`, `wheels` ou `youtube`. O comando de estado informa a conexão do áudio, filtro, MIDI, USB e player. Um Arduino desconectado resulta em `usb=false`.

Os backups ficam em `~/.local/state/som31/backups/`. Para reverter os serviços e o menu, execute `bash rollback.sh` na pasta `kcm-…` da atualização escolhida. Use um backup de uma versão nativa compatível. Os backups anteriores à migração dependem dos arquivos do painel antigo, removidos da instalação. Os perfis atuais são preservados. O arquivo `ajustes.tar.gz` guarda uma cópia anterior dos ajustes sem as credenciais do YouTube Music. A entrada anterior de login está na pasta `login-…` e pode ser copiada de volta para `~/.config/autostart/`. A reversão do usuário mantém o plugin compartilhado instalado.
