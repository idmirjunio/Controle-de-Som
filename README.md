# Controle de Som 3.1

O Controle de Som é um módulo das **Configurações do Sistema** do KDE Plasma 6. O menu abre diretamente o KCM. Os controles físicos e os filtros de áudio continuam ativos ao fechar a janela.

[Guia do Mixer, MIDI e Wheels](docs/Controladoras/Guia.md) · [Controles Detented](docs/Detented-Adaptativo/Guia.md) · [Instalação e operação](kcm/README.md)

## Depurar no VS Code

Abra [Controle de Som KCM.code-workspace](kcm/Controle%20de%20Som%20KCM.code-workspace) ou a pasta raiz do projeto. A workspace da Área de Trabalho abre a mesma raiz. Os perfis e as tarefas estão em `.vscode/`. Se o editor já estava aberto durante a atualização, use **Desenvolvedor → Recarregar Janela**.

1. Em [kcm.cpp](kcm/kcm.cpp), coloque um ponto de parada na condição que consulta `socket.state()` dentro de `SomModule::open()`.
2. Em **Executar e Depurar**, selecione **KCM · Configurações do Sistema (C++ / GDB)** e pressione **F5**. A compilação Debug ocorre antes da abertura. O GDB registra o ponto como pendente até o KDE carregar o plugin.
3. Ao parar, inspecione as variáveis ou a pilha. Pressione **F5** para continuar. Para acompanhar um evento de interface, coloque um ponto em `SomModule::send()` e troque de aba.
4. Para depurar a interface, escolha **KCM · Interface (QML)**. Em [main.qml](kcm/ui/main.qml), coloque um ponto na função `showPage(i)`. Pressione **F5** e clique em outra aba. Encerre a janela de teste ao terminar.

As duas opções abrem uma instância das Configurações do Sistema com D-Bus próprio. O KDE carrega `kcm/build-debug/bin/plasma/kcms/systemsettings/kcm_som31.so`. O plugin instalado permanece intacto. **O controlador de som é o da sessão atual**. Mudar volumes ou perfis pela janela de depuração tem efeito real. Para testar com áudio e configurações temporários use **KCM · testar projeto e motor isolados**.

A extensão C/C++ da Microsoft fornece `cppdbg`. A extensão Qt QML fornece o depurador de QML. A tarefa **KCM · validar ponto de parada no GDB** verifica automaticamente a origem do plugin e o ponto de parada, sem usar a sessão de áudio.

## Compilar e verificar

Execute a partir da raiz do repositório.

| Objetivo | Comando |
|---|---|
| Compilar o plugin e o suporte à depuração QML | `bash ferramentas/depurar.sh` |
| Verificar o breakpoint no KDE sem abrir uma janela visível | `bash ferramentas/verificar-debug.sh` |
| Compilar o motor e executar os testes do projeto | `bash ferramentas/testar.sh` |
| Preparar a versão de instalação do KCM e do controlador | `bash kcm/build.sh` |
| Atualizar o KCM e o controlador instalados | `bash kcm/build.sh install` |

O projeto requer um ambiente Plasma 6 com o motor Som31 já configurado para a instalação. Consulte as [dependências do KCM](kcm/README.md) e as [ferramentas do motor e do depurador](ferramentas/README.md). A instalação nativa e a inicialização da sessão dispensam Python. Os testes de integração e de processamento de sinais usam Python 3 e NumPy.

## Onde alterar

| Local | Responsabilidade |
|---|---|
| `kcm/kcm.cpp`, `kcm/ui/`, `kcm/kcm_som31.json` | Módulo C++/QML, interface e registro no KDE |
| `kcm/controller.cpp`, `audio.cpp`, `eq.cpp`, `midi.cpp`, `player.cpp` | Controlador da sessão, perfis, áudio, MIDI, Arduino e player |
| `kcm/packaging/` | Atualização, unidades systemd de referência, atalhos e lançador do player |
| `ferramentas/nativo/` | Código C do motor PipeWire e dos dois filtros LADSPA |
| `tests/`, `kcm/tests/` | Testes de processamento de sinais, controle, comunicação e interface |

## Licença

GPL-3.0 ou posterior. O mixer e os controles incluem adaptações do [NativMix 1.1.4](https://github.com/knoellix/NativMix/tree/v1.1.4), de Christian Möllmann (knoelliX). Consulte [COPYING](COPYING).
