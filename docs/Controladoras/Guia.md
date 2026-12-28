# Controladoras no Controle de Som 3.1

Abra **Controle de Som 3.1** pelo menu de aplicativos ou pesquise pelo nome nas **Configurações do Sistema** do KDE. Em uma janela estreita, a lista no topo substitui as abas.

| Atalho | Aba | O que você pode fazer |
|---|---|---|
| Ctrl+1 | [Mixer](Mixer.png) | Escolher a mixagem, ajustar volumes e ganhos e configurar a transição A/B |
| Ctrl+2 | [Equalizador](Equalizador.png) | Selecionar a saída padrão do KDE, editar filtros e testar cada canal |
| Ctrl+3 | [Controles MIDI](Dispositivos.png) | Associar botões e giros, configurar portas MIDI e Arduino e cadastrar comandos |
| Ctrl+4 | [Wheels](Wheels.png) | Ajustar o toque e o giro das rodas para scratch e pitch bend |
| Ctrl+5 | [YouTube Music](YouTube.png) | Controlar a reprodução, criar atalhos de playlists e configurar luzes MIDI |

O controlador nativo mantém as associações funcionando quando você fecha as Configurações do Sistema. Use **Sessão → Pausar mixer e controladoras** para suspender os controles. O equalizador e a detecção multicanal continuam ativos. **Sessão → Ativar controles ao entrar no KDE** define o comportamento no próximo login.

## Fazer a primeira associação

1. Em **Controles MIDI → Configuração**, escolha a **Porta MIDI**, marque **Ativar esta controladora** e clique em **Salvar**. Confira se aparece **Conectada** no topo.
2. Em **Mixer**, selecione a mixagem. Para testar sem modificar a original, use **⋯ → Duplicar…**. Arraste os títulos para ordenar os canais.
3. Abra **⋮** no canal desejado. Em **Vínculos MIDI**, escolha a controladora. Clique em **Associar** na linha **Volume** e gire o controle físico. Para **Mudo**, pressione um botão. Em um canal Detented, a linha se chama **Ganho**.
4. Mova o controle novamente e confira o valor no Mixer. Para trocar um vínculo, clique no endereço exibido no lugar de **Associar**. O ícone de limpeza ao lado desfaz o vínculo. **Esc** cancela o aprendizado em andamento.

Para criar um canal MIDI, use **+ Canal** no Mixer. Se o botão estiver ausente, verifique se a entrada está em **MIDI** ou **MIDI + USB**. Em **⋮**, escolha os aplicativos ou o dispositivo de áudio. A opção **Master** substitui os destinos do canal e acompanha o volume e o mudo da saída padrão do KDE. Para misturar duas fontes, atribua **Grupo A** a um canal e **Grupo B** ao outro. Ative **Transição A/B** e mova o controle horizontal. Em **Controles MIDI → Mixers**, associe a transição e a troca de mixagens aos controles físicos.

## Preparar Bass e Filter na DJControl Starlight

Selecione a mixagem no Mixer. Em **Controles MIDI → Mixers**, escolha a Starlight e clique em **Preparar os 4 knobs**. O módulo reaproveita os Detented já associados aos quatro endereços e cria os que faltam com ganho inicial de 0 dB. Caso um endereço esteja ocupado por outra função, libere o vínculo antes de repetir a operação.

| Posição física | Esquerda, canal MIDI 2 | Direita, canal MIDI 3 |
|---|---|---|
| Bass, CC 2 | Graves das frontais e da central | Graves do subwoofer |
| Filter, CC 1 | Médios das frontais e da central | Agudos das frontais e da central |

A tabela mostra os destinos dos novos canais. Os controles reaproveitados mantêm seus ajustes. O seletor físico muda o número de CC enviado pelo giro. A função inativa conserva seu ganho. Ao voltar a girar, vale a posição física do knob.

Para mudar os destinos, clique em **Detented** na base do canal no Mixer. Um controle vinculado apenas ao subwoofer fica **Fora do perfil** enquanto uma saída estéreo estiver selecionada. Veja o [guia de faixas adaptativas](../Detented-Adaptativo/Guia.md).

Em uma controladora com um único CC por giro, marque **Usar um botão MIDI para alternar Bass e Filter**. Associe **Botão de troca**, **Giro esquerdo** e **Giro direito**. Indique os quatro canais Detented que cada posição deve controlar. Na Starlight, o seletor físico já alterna os CC e dispensa o botão separado.

## Portas, Arduino e dispositivos de áudio

- **Mais de uma controladora.** Em **Controles MIDI → Configuração → Outra controladora**, selecione a porta e clique em **Adicionar**. Dê um nome a cada uma e salve. O seletor superior determina quais vínculos você edita. Todas as portas ativas funcionam juntas, inclusive quando enviam o mesmo CC. Se o ALSA renumerar dois aparelhos de nome idêntico, confira as portas e use **Reconectar**.
- **Arduino.** Em **Entrada MIDI e Arduino**, escolha **USB · Arduino** ou **MIDI + USB**. Confira a porta e a velocidade do firmware, ajuste a curva de volume e a variação mínima, depois clique em **Salvar entrada**. O estado da conexão aparece nessa seção.
- **Dispositivos.** Cada dispositivo agrupa as ações disponíveis em **Geral**, **Perfis de áudio** e **Canais de áudio**. Associe o volume ou o mudo de uma entrada, de uma saída ou de um único canal. No fone e no microfone, o mudo por canal guarda o nível da sessão e o recupera no próximo toque. Se não houver valor salvo, usa 30%. O mudo do dispositivo inteiro usa o controle do sistema.
- **Saída padrão do KDE.** Em **Dispositivos**, associe **Usar como padrão do KDE** a uma saída física ou virtual. Com duas ou mais saídas, **Próxima saída do KDE** alterna entre elas. Os perfis exibidos são os oferecidos por cada placa.
- **Comandos.** Em **Controles MIDI → Comandos → Adicionar comando**, revise o comando antes de vinculá-lo. O botão executa a linha cadastrada na sua sessão.

## YouTube Music

Abra o player pelo menu do KDE e selecione a aba **YouTube Music** no Controle de Som. Se necessário, clique em **Conectar** e autorize na janela do player. **Conectado** indica acesso à API local. **Controle básico** indica que apenas parte das funções está disponível. A aba **Wheels** mostra separadamente se a extensão está ativa.

### Botões da Starlight

O botão **Restaurar padrão** substitui os vínculos de transporte do YouTube Music pelos sete botões do lado esquerdo e mantém os atalhos de playlists. Se houver conflitos com outros recursos, confira o aviso sobre controles em uso. Selecione o modo HOT CUE para usar os pads.

| Botão esquerdo | Ação |
|---|---|
| PLAY | Reproduzir ou pausar |
| CUE e SYNC | Faixa anterior e próxima faixa |
| HOT CUE 1 e 2 | Voltar e avançar pelo tempo definido em **Salto** |
| HOT CUE 3 e 4 | Embaralhar a fila e alternar a repetição |

Em **Playlists → Adicionar playlist**, escolha uma opção da biblioteca ou informe o nome e o link. Use o link se o nome se repetir. Para reproduzir a playlist **full** com o primeiro pad direito, marque **Começar em ordem aleatória**, salve e associe **HOT CUE 1 · D**. Para tocar na ordem normal, desmarque **Aleatória**. **Remover atalho** preserva a playlist da conta. Iniciar playlists por esse controle exige a extensão do player.

Em **Interações**, **Usar** altera a avaliação da faixa na conta conectada. Mantenha as notificações do KDE habilitadas para receber a confirmação com o módulo fechado.

### Luzes MIDI

Em **Controles MIDI → Luzes**, escolha a controladora e ative as luzes MIDI. Use o botão de ajustes ao lado de uma saída, mixagem, banco ou ação do YouTube Music. O KDE exibe notificações para as ações do YouTube Music executadas via MIDI. Para o botão PLAY, escolha **Piscar** em **Reproduzindo**, ajuste para **2 Hz** e selecione **Ligada** em **Pausado**. Clique em **Salvar**. A frequência aceita valores de 0,2 a 8 Hz por estado. Ações momentâneas usam **Ao executar** e **Em repouso**, com retorno após 260 ms.

Por padrão, a luz usa a nota associada ao botão. Para outro endereço, marque **Usar endereço MIDI personalizado** e informe nota ou CC, número e canal. Use endereços de LED aceitos pela controladora e evite endereços de faders motorizados.

## Wheels

Selecione a controladora em **Wheels**, marque **Ativar rodas** e inicie uma faixa em volume baixo. As duas rodas atuam na mesma faixa e o primeiro toque tem prioridade.

- **Pitch bend** varia a velocidade e a altura do som por um instante quando você gira a borda sem tocar o topo.
- **Scratch** permite tocar o topo e girar nos dois sentidos. Ao soltar, o player ajusta a posição. A extensão mantém cinco segundos de áudio em memória e permite recuar até 4,5 s. O avanço depende do áudio disponível. A troca de faixa e a busca reiniciam o histórico.

| Resposta do giro | Padrão | Quando ajustar |
|---|---|---|
| Sensibilidade | 1,0 × | Reduza para movimentos mais curtos |
| Aceleração | 0,45 | Use 0 para resposta linear |
| Pitch máximo | 12% | Ajuste de 1% a 200%. A partir da velocidade normal, +200% equivale a 3×. A extensão limita a desaceleração a 0,3×. |
| Estabilizar toque | 16 ms | Aumente se a detecção de toque oscilar |
| Ignorar passos até | 0 | Mantenha 0 na Starlight para reconhecer passos unitários |
| Valores MIDI | 1 / 127 · relativo | Se necessário, escolha **Centro em 64** ou **Sinal e magnitude** |

Na Starlight, a roda esquerda usa o canal 2 e a direita, o 3. Em cada lado, **Toque** usa a nota 8, **Giro com toque** usa CC 10 e **Giro pela borda** usa CC 9. Se a controladora enviar o mesmo CC para os dois giros, associe o giro pela borda e o toque. O estado da nota distingue os movimentos. O controlador libera a roda após quatro segundos sem movimento.

### Se aparecer “aguardando extensão”

O atalho do KDE chama `~/.local/lib/som31/iniciar-youtube`. A abertura direta do Flatpak padrão deixa recursos como scratch e início de playlists indisponíveis. Uma instância aberta continua tocando até você encerrá-la. Quando for conveniente, saia completamente do player e abra-o pelo menu do KDE. Se o Flatpak tiver sido atualizado, o lançador usa o aplicativo padrão até haver uma extensão compatível. Se aparecer **somente pitch bend**, a extensão está conectada, mas o scratch ainda está indisponível.

Consulte o [README do projeto](../../README.md) para compilar e testar o módulo.
