# Controle de Som — desenvolvimento, execução e depuração

> Registro da instalação original. Consulte o [README atual](../README.md) para compilar, testar, instalar e depurar a partir do repositório.

Documentação local de 26/12/2026. Este workspace do VS Code usa a instalação real do Controle de Som no Kubuntu e inclui o código do motor de áudio e do plugin API Server do YouTube Music.

Consulte também o [guia de controladoras, luzes, playlists e Wheels](../Controladoras/Guia.md).

## 1. Começar

Abra **Controle de Som.code-workspace** na área de trabalho (ou a cópia nesta pasta).

1. Abra **Executar e Depurar** (Ctrl+Shift+D).
2. Selecione **1. Depurar serviço real (anexar)**.
3. Coloque um breakpoint em `controle/janela.py`, `controle/interface.py` ou `controle/motor.py`, pressione F5 e use o aplicativo normalmente.
4. Encerre a depuração com Shift+F5. O serviço volta ao modo normal automaticamente.

A configuração usa o Python do sistema (`/usr/bin/python3`, 3.14.4), PyQt6, NumPy e o depurador debugpy já instalado pela extensão Python Debugger. O diretório de trabalho e os breakpoints correspondem aos arquivos que o sistema realmente executa.

| Configuração do VS Code | Para que serve |
|---|---|
| **1. Depurar serviço real (anexar)** | Reinicia apenas a interface em modo debug e conecta quando ela está funcionando na sessão KDE real. Melhor para testar controles MIDI, ajustes e integração. |
| **2. Depurar desde a inicialização** | Interrompe o serviço da interface e executa a mesma entrada pelo VS Code. Permite breakpoints em `main()` e nos construtores. |
| **3. Anexar ao serviço já preparado** | Conecta a uma instância previamente preparada em modo debug pela tarefa correspondente. Útil para iniciar o serviço e anexar depois. |

A primeira configuração foi verificada no serviço real. O depurador conectado via protocolo DAP conseguiu listar as threads do processo. A interface confirmou áudio, MIDI, perfil de saída e conexão YouTube. A porta 5678 esteve disponível somente em 127.0.0.1 e foi fechada ao restaurar o serviço.

Se o VS Code for fechado inesperadamente, execute **Terminal → Executar Tarefa → Controle de Som: restaurar serviço normal**. Em caso de necessidade, o equivalente no terminal do workspace é:

```bash
python3 -B "/home/idmir/Documents/Codex/2026-12-21/situa-o-desde-que-instalei-meu-2/outputs/Desenvolvimento/gerenciar-debug.py" normal
```

O procedimento evita executar dois painéis concorrentes e mantém o motor PipeWire ativo. O Linux está com `kernel.yama.ptrace_scope=1`, por isso anexar a uma instância comum criada pelo systemd depende de permissões de rastreamento adicionais. O modo preparado usa debugpy em uma porta local e dispensa alterações nessa configuração de segurança. A sobreposição do serviço fica temporariamente no diretório de runtime do usuário.

**Durante um breakpoint:** os ajustes no painel e os eventos MIDI do processo Python ficam pausados, então não deixe a sessão parada se precisar usar a controladora. A última configuração do filtro continua ativa no motor de áudio.

## 2. Onde estão os arquivos

| Pasta no Explorer | Uso |
|---|---|
| **Sistema instalado — Controle de Som** | `/home/idmir/.local/lib/som31`. Código Python em `controle/`, serviço de áudio e bibliotecas realmente instalados. |
| **Ferramentas e documentação** | Esta pasta. Scripts de debug, cópias dos serviços, fontes nativas em `nativo/`, cópia do módulo JavaScript do Flatpak em `plugin-instalado/`. |
| **YouTube Music — código 3.12.0** | Clone oficial de Pear Desktop no tag `v3.12.0`, commit `3f599b42724be827db51cd4689996dc3e48a9561`. O código do plugin está em `src/plugins/api-server/`. |
| **Detented adaptativo — fonte** | Fonte e testes da versão instalada dos controles de graves, médios e agudos fixos/adaptativos, em `work/dinamico/`. Para depuração direta, use os arquivos reais em Sistema instalado. |

As mudanças em arquivos Python da instalação passam a valer quando a interface é reiniciada. Faça alterações em `Sistema instalado — Controle de Som/controle/` quando quiser depurar diretamente o sistema. Os arquivos de configuração real são carregados na execução. Preserve uma cópia antes de mudanças estruturais.

O código-fonte do motor em C corresponde à versão atual. Os filtros som31 e som31st incluem o processamento Detented por faixa presente em `nativo/tone.h`. A função de compilação gera novos arquivos com símbolos de depuração em `nativo/build/`.

## 3. Arquitetura atual

```mermaid
flowchart TD
  A[Aplicativos de áudio] --> P[PipeWire / WirePlumber]
  P --> S[Caixa de som · som31.caixas]
  S --> C[Motor som31-perfis · LADSPA]
  C --> R[Realtek ALC662 · portas traseiras]
  P --> H[Fone frontal independente]
  M[DJControl Starlight / USB] --> UI[Controle de Som · PyQt6]
  UI --> P
  UI --> MM[Memória compartilhada]
  MM --> C
  UI <--> Y[API Server · YouTube Music]
```

### Interface, mixer e MIDI

| Arquivo na instalação real | Responsabilidade |
|---|---|
| `controle/controle.py` | Entrada principal, adiciona bibliotecas locais e chama a janela. |
| `controle/janela.py` | Janela, bandeja, atalhos, ciclo de vida e encaminhamento de eventos. `Som.apply_gain()` recebe os ganhos. |
| `controle/interface.py` | Mixer, Controles MIDI, Wheels, cartões dos canais, menus e botões. |
| `controle/controladoras.py` | Leitura simultânea de portas e bancos Bass / Filter. |
| `controle/dispositivos.py` | Descoberta e controle de dispositivos, perfis e canais. |
| `controle/ajustes_midi.py` | Diálogos das controladoras, das luzes e das playlists. |
| `controle/wheels.py` | Interpretação dos giros, toque e transporte assíncrono. |
| `controle/painel.py` | Equalizador, filtros, crossover, gráfico, importação/exportação e troca de saída. |
| `controle/knob.py` | Configuração Detented e mostrador central de ganho. |
| `controle/bandas.py` | Resolução das frequências por canal e conversão de posição física em dB. |
| `controle/arrastar.py` | Reordenação dos cartões por arrastar e soltar. |
| `controle/motor.py` | Integração dos controles de áudio, MIDI, USB, mixagens e plugin. |
| `controle/youtube.py` | Cliente autenticado HTTP/WebSocket e fallback MPRIS exclusivo do YouTube Music. |
| `controle/lib/nativmix/audio/manager.py` | Volume/mudo dos aplicativos, roteamento e acompanhamento dos fluxos. |
| `controle/lib/nativmix/hardware/midi.py` | Entrada MIDI, CC/notas, associação, retorno de volume/mudo e conexão. |
| `controle/lib/nativmix/hardware/arduino.py` | Entrada USB serial, inversão e posição dos controles. |
| `controle/lib/nativmix/utils/config_manager.py` | Dados e validação dos canais e mapeamentos. |
| `controle/lib/nativmix/utils/profile_manager.py` | Cadastro, salvamento e troca de mixagens. |

As bibliotecas incorporadas ao aplicativo estão em `controle/lib/`. As versões locais de mido, pulsectl, RtMidi e pyserial são usadas pelo ponto de entrada. PyQt6, NumPy, dbus e websockets vêm do ambiente Python do sistema. Consulte os avisos e licenças em `controle/licencas/`.

### Processamento do áudio

| Arquivo | Responsabilidade |
|---|---|
| `~/.local/lib/som31/som31-perfis` | Registra a placa virtual e disponibiliza os quatro perfis de reprodução no PipeWire. |
| `nativo/perfis.c` | Fonte correspondente ao executável. |
| `nativo/rotas.h` | Descreve os grafos dos quatro perfis. |
| `nativo/som31.c` | Processador 3.1. Recebe FL, FR, FC, LFE, RL e RR, mistura os graves e envia quatro saídas físicas. |
| `nativo/estereo.c` | Filtro LADSPA dos perfis estéreo (duas saídas de programa). |
| `~/.local/lib/som31/audio.py` | Inicializa as páginas de estado compartilhado dos filtros. |
| `~/.local/lib/som31/controle/audio.py` | Calcula coeficientes dos biquads, margem de ganho e escreve os ajustes do painel nas páginas. |
| `~/.local/lib/som31/fontes.py` | Detecta se há um fluxo multicanal ativo para evitar duplicação do canal central. |

O motor funciona a 48 kHz. Os arquivos `$XDG_RUNTIME_DIR/som31/painel.bin` e variantes `.verde`, `.rosa`, `.duplo` têm 4096 bytes. O cabeçalho guarda sequência, taxa, indicadores e medidores. A configuração 3.1 começa no byte 64 e contém 232 doubles. A do estéreo tem 116 doubles. Depois dos parâmetros legados, os filtros recebem 24 registros adicionais, cada um com 88 bytes (ganho e modo em floats, dez coeficientes em doubles). São seis controles por saída física. Os bytes 4088–4091 identificam as caixas físicas e o byte 4095 indica a rota ativa. A sequência sinaliza alterações. O filtro usa transição progressiva de 40 ms.

### Perfis de saída

| Perfil | Disposição |
|---|---|
| 3.1 | Esquerda, direita, central e subwoofer. Aceita áudio 5.1 e adapta para quatro alto-falantes. Os modos Música e Cinema têm EQ independente. |
| Estéreo verde | Dois canais para a porta verde traseira. |
| Estéreo rosa | Dois canais para a porta rosa traseira. |
| Estéreo rosa + verde | Dois canais de programa replicados nas duas portas. |

O sistema foi montado e calibrado inicialmente com as frontais na rosa e a central/subwoofer na verde. O controle de ligação física do Equalizador permite corrigir inversões. Os cortes e ganhos do 3.1 são distintos dos ajustes estéreo. O fone frontal é um dispositivo à parte.

### Serviços e dados

| Serviço de usuário | Papel |
|---|---|
| `som31-controle.service` | Painel, bandeja, mixagem, MIDI, USB e integração com o player. |
| `som31.service` | Placa virtual, perfis e filtros LADSPA. |
| `som31-fontes.service` | Identifica a reprodução multicanal. |

| Configuração | Conteúdo |
|---|---|
| `~/.config/som31/perfis.json` | Modos Música/Cinema, EQ, crossover, atraso, polaridade e perfis estéreo. |
| `~/.config/som31/mixer/config.json` | Configuração geral do mixer, dispositivos, perfil ativo. |
| `~/.config/som31/mixer/profiles/profile-*.json` | Mixagens, canais, ordem e vínculos MIDI/Detented. |
| `~/.config/som31/mixer/controle.json` | Portas, luzes, bancos, rodas, botões MIDI, playlists e ações do YouTube. |
| `~/.config/som31/mixer/youtube-local.json` | Credencial de integração local, arquivo privado. |

As mixagens e os perfis do equalizador são armazenados separadamente. As credenciais não fazem parte do workspace nem da documentação. Preserve as permissões dos arquivos e mantenha-os fora de commits, logs e capturas de tela.

## 4. Plugin do YouTube Music

O app instalado é **YouTube Music/Pear Desktop 3.12.0**, Flatpak `com.github.th_ch.youtube_music`. A integração existente usa o plugin oficial **API Server** e o cliente Python, com comunicação HTTP/WebSocket em `127.0.0.1:26538`. Os controles comuns usam também o serviço MPRIS `org.mpris.MediaPlayer2.YoutubeMusic`.

### Arquivos do plugin

A raiz **YouTube Music — código 3.12.0** contém o repositório oficial completo. Veja o caminho relativo:

| Fonte oficial | Função |
|---|---|
| `src/plugins/api-server/index.ts` | Registro e metadados do plugin. |
| `src/plugins/api-server/config.ts` | Configurações de porta, host e autorização. |
| `src/plugins/api-server/menu.ts` | Comportamento do menu de configuração. |
| `src/plugins/api-server/backend/main.ts` | Inicializa o servidor HTTP/WebSocket e integra eventos do player. |
| `src/plugins/api-server/backend/routes/control.ts` | Endpoints de reprodução, busca, fila, volume e outras ações. |
| `src/plugins/api-server/backend/routes/auth.ts` | Autorização dos clientes. |
| `src/plugins/api-server/backend/routes/websocket.ts` | Eventos ao vivo enviados ao cliente. |
| `src/plugins/api-server/backend/scheme/` | Schemas das solicitações e respostas. |

O plugin oficial original está no arquivo abaixo.

`/var/lib/flatpak/app/com.github.th_ch.youtube_music/current/active/files/lib/com.github.th_ch.youtube_music/resources/app.asar`

Entrada interna: `dist/main/api-server-Bv8P5iV1.js`.

O menu do KDE e o VS Code usam o iniciador `/home/idmir/.local/lib/som31/iniciar-youtube`. A extensão do usuário em `/home/idmir/.local/lib/som31/yt-wheels/files` usa o mesmo perfil do Flatpak. Na raiz de fonte `work/dinamico/plugin`, edite `bridge.js` para o servidor local, `renderer.js` para o player e `scratch.js` para o processamento. O script `build.py` verifica a versão e gera a cópia. O script `enable.py` instala a integração e pode reabrir o player pausado. Com o argumento `probe`, apenas consulta o estado. O arquivo `plugin-instalado/api-server-Bv8P5iV1.js` contém o código oficial anterior à extensão. Para desenvolver, use o código TypeScript na raiz do repositório oficial. O Flatpak usa um pacote compilado e somente leitura; alterações no clone ainda precisam de uma compilação e execução de desenvolvimento ou empacotamento.

### Como depurar a integração

- Para mudar o comportamento dos botões da Starlight, abra o arquivo real `controle/youtube.py` e as classes `Youtube`, `LocalAPI` e `Worker`. Coloque breakpoints no método `execute()`, na fila de ações, em `LocalAPI.send()` ou em `event()`.
- Inicie **1. Depurar serviço real (anexar)** e use a aba **Controles MIDI → YouTube Music**. O player real recebe as ações e o estado retorna ao painel.
- Para verificar o backend TypeScript, consulte os endpoints em `routes/control.ts` e o registro em `main.ts`. O workspace mantém essa fonte no mesmo local para navegação entre os dois projetos.
- Para alterar o próprio plugin, abra um terminal na raiz do Pear Desktop e use Node 22 ou superior e pnpm 11 ou superior. O computador tem Node 22.23.3 e pnpm 12.14.0.

```bash
pnpm install --frozen-lockfile
pnpm dev:debug
```

O comando de desenvolvimento prepara uma instância Electron a partir do clone. As dependências do clone ainda não foram instaladas, pois a depuração do cliente real é independente delas. Separe o perfil de dados e a porta do player de desenvolvimento para evitar disputa pela mesma instância ou pela porta 26538. O arquivo de configuração do Flatpak atual está em `~/.var/app/com.github.th_ch.youtube_music/config/YouTube Music/config.json`. O aplicativo requer autorização do usuário para aceitar o cliente.

### Fluxo dos botões

```mermaid
sequenceDiagram
    participant MIDI as DJControl Starlight
    participant C as Controle de Som
    participant API as Plugin API Server
    participant Y as YouTube Music
    MIDI->>C: Nota ou CC
    C->>C: Localiza vínculo e executa ação
    C->>API: Solicitação autenticada
    API->>Y: Comando do player
    Y-->>API: Estado alterado
    API-->>C: Evento WebSocket
    C-->>MIDI: Atualiza luzes
```

Os sete vínculos originais usam PLAY, CUE, SYNC e os quatro pads HOT CUE do lado esquerdo. O HOT CUE 1 direito inicia a playlist full se esse pad estava disponível. O conjunto de ações personalizáveis fica em `GROUPS` e `ACTIONS` em `youtube.py`.

## 5. Tarefas disponíveis e diagnóstico

Abra **Terminal → Executar tarefa**.

| Tarefa | Ação |
|---|---|
| Controle de Som: ativar depuração | Reinicia a interface com debugpy na porta local 5678. |
| Controle de Som: restaurar serviço normal | Encerra o modo debug e reativa a unidade normal. |
| Controle de Som: abrir normalmente | Inicia e mostra o painel. |
| Controle de Som: estado | Mostra o serviço e o estado de áudio, MIDI e plugin. |
| Controle de Som: acompanhar logs | Acompanha os registros da interface. |
| Motor PipeWire: compilar com símbolos de depuração | Gera os três binários nativos em `nativo/build/`. |
| Motor PipeWire: acompanhar logs | Acompanha o motor e detector de fontes. |
| YouTube Music: abrir com Wheels | Abre o player com a extensão local quando a versão é compatível. |

Também é possível consultar pelo terminal:

```bash
systemctl --user status som31-controle.service som31.service som31-fontes.service
journalctl --user -u som31-controle.service -n 80 --no-pager
pactl list short sinks
pactl list short sink-inputs
aconnect -l
/usr/bin/python3 -B ~/.local/lib/som31/controle/controle.py estado
```

O utilitário entende `mostrar`, `mixer`, `knobs`, `eq`, `midi`, `wheels`, `youtube`, `estado`, `ocultar` e `sair`. Ele encaminha os pedidos à instância já aberta pelo socket local. `estado` permite consultar se o painel tem áudio, MIDI, USB, filtro e player conectados.

Se pressionar F5 sem efeito, confira a extensão Python Debugger, a tarefa de preparação, os logs e a porta local 5678. Se a interface foi aberta em outro terminal e não pelo systemd, encerre a instância extra antes de executar a configuração 1 ou 2. Se o painel ficar preso em um breakpoint, use Continuar ou Parar Depuração.

## 6. Desenvolvimento do motor nativo

O motor C está em outro processo. O debug Python não acompanha as funções LADSPA. O workspace contém os arquivos fontes da versão instalada e um script de compilação com símbolos DWARF.

```bash
cd "/home/idmir/Documents/Codex/2026-12-21/situa-o-desde-que-instalei-meu-2/outputs/Desenvolvimento/nativo"
./compilar.sh
gdb build/som31-perfis
```

No GDB, você pode inspecionar símbolos, tipos e código. Ao depurar a execução real de `som31-perfis`, o processo controla a placa virtual que fornece a saída das caixas. Use uma sessão isolada para executar e pausar esse processo e validar filtros antes de substituir arquivos instalados. Os antigos testes de áudio estão em `work/31/tests/` e `work/eq/tests/`. Os cabeçalhos LADSPA e PipeWire usados na compilação estão em `work/31/sdk/usr/include` e `work/perfis/sdk/usr/include`.

A compilação com símbolos foi executada com sucesso em 26/12/2026. Os binários com símbolos estão disponíveis no workspace, enquanto o serviço real usa as versões estáveis. Qualquer mudança no ABI das estruturas compartilhadas exige atualizar em conjunto `audio.py` nas duas localizações e os filtros. Reiniciar somente o Python é suficiente para alterações da interface. Substituições no motor demandam reiniciar o serviço de áudio, validar todos os perfis e manter cópia dos três binários anteriores.

## 7. Versões, backups e manutenção

- A raiz `work/dinamico` contém a implementação instalada do reforço de faixas fixo/adaptativo, os testes e o instalador com retorno automático em caso de falha. A configuração por knob e por perfil fica em `mixer/profiles/profile-*.json`, no vínculo `eq_binding`. O arquivo `perfis.json` mantém uma cópia da configuração de processamento da mixagem ativa para inicialização do DSP. Veja também [Guia dos Detented adaptativos](../Detented-Adaptativo/Guia.md).
- O backup da atualização de controladoras está em `outputs/Controladoras/antes.tar.gz`. O anterior está em `outputs/Detented-Adaptativo/antes.tar.gz`. Há outros backups históricos nas pastas `outputs/Som-3.1`, `outputs/Perfis-da-caixa`, `outputs/Equalizador-por-perfil`, `outputs/Controle-unificado`, `outputs/YouTube-Music` e `outputs/Knobs`.
- O workspace tem caminhos absolutos locais para manter o depurador e o processo sincronizados. Se o projeto for movido ou a conta do usuário mudar, ajuste os caminhos da configuração e deste guia.
- O código do Pear Desktop veio de https://github.com/pear-devs/pear-desktop/tree/v3.12.0. O mixer integrado deriva do NativMix 1.1.4; as licenças locais acompanham a instalação.
