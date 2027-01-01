# Ferramentas do Controle de Som

Esta pasta contém o motor de áudio do Som31 e os comandos de depuração e testes usados pelo VS Code. Os comandos abaixo partem da raiz do repositório.

## Motor PipeWire

`bash ferramentas/nativo/compilar.sh` produz quatro arquivos em `ferramentas/nativo/build/`. Esse comando só compila. Ele mantém o áudio da sessão em execução.

| Fonte | Arquivo gerado | Uso |
|---|---|---|
| `filtro.c` | `som31-filtro` | Conecta o filtro interno à saída padrão escolhida no KDE |
| `som31.c` | `som31.so` | Processamento LADSPA em 3.1 |
| `estereo.c` | `som31st.so` | Processamento LADSPA das rotas estéreo |
| `multi.c` | `som31multi.so` | Processamento LADSPA independente para 1 a 32 canais |

O cabeçalho `tone.h` contém os controles de faixa dos três filtros. O arquivo `multi.h` define a página versionada `painel.bin.multi` dos mapas dinâmicos. Os filtros usam as páginas de memória preparadas pelo inicializador nativo e atualizadas pelo equalizador. A unidade [som31-controle.service](../kcm/packaging/som31-controle.service) mostra o caminho das bibliotecas e da página de controle.

A compilação usa GCC, `libpipewire-0.3-dev`, `libspa-0.2-dev` e `ladspa-sdk`. O script aceita os cabeçalhos locais em `.sdk/` na raiz ou no caminho indicado por `SOM31_INCLUDE`. As dependências Qt do KCM ficam separadas, em `kcm/sdk/` ou nos pacotes do sistema.

## Depuração e testes

- `depurar.sh` compila o KCM com símbolos e sem otimizações em `kcm/build-debug/`. O arquivo `compile_commands.json` orienta o IntelliSense.
- `kcm-gdb` executa o GDB em um D-Bus de sessão privado. Isso evita que outra janela do KDE receba o pedido de abertura.
- `kcm-qml` é chamado pela extensão Qt QML com uma porta dinâmica. Ele habilita o depurador Qt apenas no processo de teste, em `127.0.0.1`. O suporte de depuração é compilado separadamente e fica fora da instalação. Esta tarefa usa o carregador GNU `/usr/bin/ld.so` do Kubuntu.
- `verificar-debug.sh` abre o KDE em modo offscreen com uma pasta temporária, confirma que o GDB parou em `SomModule::open` e identifica o plugin carregado. Requer GDB e `dbus-run-session`.
- `testar.sh` recompila o motor e o KCM, executa os testes do controlador e da interface em sessão temporária e mede o sinal dos filtros com Python 3 e NumPy. O script usa `/usr/bin/python3` para os testes de sinal.

A referência compactada em `kcm/tests/eq_reference.bin.gz` preserva 16 páginas de parâmetros da versão anterior para comparação. Os testes em `tests/` usam o inicializador C++ e os filtros recompilados. As imagens da bancada ficam em `kcm/build/shots/`.

Para abrir o KCM com dados da sessão real, consulte [Depurar no VS Code](../README.md#depurar-no-vs-code). As opções de atualização e de reversão ficam em [kcm/packaging](../kcm/packaging/).
