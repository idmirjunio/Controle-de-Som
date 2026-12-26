# Controle de Som no Kubuntu

## Comece pela Starlight

| Onde | Como usar |
|---|---|
| Mixer | Edite volumes, ganho Detented, grupos A/B e vínculos de cada canal. Arraste o nome ou número para reordenar. |
| Equalizador | Selecione a saída da caixa e ajuste cada canal. Os perfis de EQ continuam separados das mixagens. |
| Controles MIDI → Dispositivos | Associe botões e giros ao dispositivo, ao perfil e aos canais de áudio. |
| Controles MIDI → Knobs | Troque de mixagem, vincule a transição A/B e prepare Bass / Filter. |
| Controles MIDI → Comandos | Cadastre comandos pessoais. Confira o comando antes de associar um botão. |
| Controles MIDI → YouTube Music | Configure transporte, playlists, interações e luzes. |
| Wheels | Use o centro das rodas para scratch e a borda para pitch bend. |

Os atalhos **Ctrl+1 a Ctrl+4** abrem as abas principais na ordem da tabela. **Esc** cancela uma associação. Fechar a janela mantém o aplicativo na bandeja do KDE. **Ctrl+Q** encerra o painel.

## Quatro posições Detented

Em **Controles MIDI → Knobs**, selecione a DJControl Starlight e clique em **Preparar os 4 knobs** uma vez na mixagem desejada. A operação aproveita os Detented já associados aos quatro endereços, cria apenas os que faltam e mantém os ganhos novos em 0 dB. Se um controle já estiver em uso para outra finalidade, o painel avisa antes de criar canais. Clique em **Detented** no Mixer para alterar os destinos, a faixa, o modo e a frequência.

| Seletor físico | Knob esquerdo, canal MIDI 2 | Knob direito, canal MIDI 3 |
|---|---|---|
| Bass, CC 2 | Graves. Na mixagem atual, preserva a regulagem existente das frontais. | Graves do subwoofer |
| Filter, CC 1 | Médios | Agudos |

O seletor físico muda o CC enviado pelo giro na Starlight. A posição inativa mantém seu ganho. A próxima movimentação usa a posição absoluta do knob. **No estéreo rosa, o subwoofer da porta verde está fora do perfil**. Se quiser esse controle ativo nessa saída, abra o Detented do sub e ajuste seus destinos, ou escolha um perfil que inclua a porta verde. Os limites de ganho e as proteções do equalizador continuam valendo. Veja o [guia de faixas adaptativas](../Detented-Adaptativo/Guia.md).

Para usar outro botão de troca, marque **Ler um botão MIDI separado** e associe o botão. Com os quatro endereços da Starlight preparados, a troca por botão pode selecionar o banco para os dois giros. Para controladoras com um único CC por knob, associe também **Giro esquerdo** e **Giro direito** a controles livres e indique os quatro destinos Detented. Se necessário, crie os canais no Mixer. A opção de botão separado pode ficar desligada no modo nativo da Starlight.

[Veja a tela Knobs](Knobs.png) · [Veja o Mixer](Mixer.png)

## Controladoras e dispositivos

A engrenagem ao lado do seletor de controladora abre a configuração geral. Conecte outra controladora, abra essa janela, escolha a porta em **Adicionar uma controladora** e clique em **Adicionar**. Dê um nome a cada uma. Escolher uma no menu muda quais vínculos você edita. As demais permanecem ativas. Use a opção de ativação para suspender uma porta. A principal também pode ser trocada por outra porta, mantendo os vínculos do Mixer.

Cada controladora tem seu próprio leitor, luzes, rodas e vínculos. Duas portas podem enviar o mesmo CC para canais diferentes. Dois aparelhos com nome MIDI idêntico podem exigir selecionar novamente o endereço ALSA se o sistema renumerar as portas. A seção de Arduino permanece em **Entrada MIDI, Arduino e inicialização**.

Em **Dispositivos**, o botão **Associar** recebe o próximo sinal da controladora selecionada. O botão **×** desfaz o vínculo. O nível de um canal altera apenas esse lado. O mudo por canal do fone e do microfone guarda o volume na sessão e o repõe no próximo toque. Sem um valor anterior, usa 30%. O mudo do dispositivo inteiro usa o controle próprio do sistema.

As seções refletem as entradas, saídas e placas que o PipeWire disponibiliza. As placas inativas oferecem seleção de perfil. Na Realtek, mantenha **Pro Audio** para preservar as caixas e o fone independentes. Os perfis 3.1 e estéreo estão na seção **Caixa de som**. Use os vínculos dessa seção para mudar a saída traseira.

[Configuração geral](Controladoras.png) · [Dispositivos](Dispositivos.png)

## YouTube Music

Abra o player pelo menu do KDE. Em **Controles MIDI → YouTube Music**, confira **Conectado**. Os sete vínculos esquerdos foram mantidos. Para as playlists, use o modo HOT CUE nos pads.

| Botão inicial | Ação |
|---|---|
| PLAY esquerdo | Reproduzir ou pausar |
| CUE e SYNC esquerdos | Anterior e próxima |
| HOT CUE 1 e 2 esquerdos | Voltar e avançar pelo tempo configurado |
| HOT CUE 3 e 4 esquerdos | Embaralhar fila e alternar repetição |
| **HOT CUE 1 direito** | Iniciar **full** em ordem aleatória |

Em **Playlist**, desmarque **Aleatória** para tocar na ordem normal. Para criar outro atalho, clique em **+ Playlist**, selecione uma opção da biblioteca ou informe o nome e o link. A lista usa as playlists visíveis para o aplicativo. O link elimina ambiguidades quando os nomes coincidem. O painel salva o identificador. O player abre a página da playlist e aciona a opção nativa correspondente. Remover o atalho preserva a playlist na conta.

Em **Interações**, cada botão alterna a avaliação respectiva. As notificações aparecem após a confirmação do estado. **Usar** realiza a ação na conta conectada. Para receber um aviso com o painel oculto, mantenha as notificações do KDE habilitadas.

### Luzes

Abra a engrenagem da ação. Para o exemplo de PLAY, escolha **Piscar** em **Reproduzindo**, defina **2 Hz** e escolha **Ligada** em **Pausado**. Clique em **Salvar**. A frequência pode variar de 0,2 a 8 Hz por estado. A configuração é independente por controladora e ação. Os comandos sem estado permanente usam **Ao executar** e **Em repouso**, com retorno breve de 260 ms. Se duas regras apontam à mesma luz, a regra acesa tem prioridade.

Por padrão, a saída é a nota do botão. Para LEDs com endereço diferente, marque a opção de endereço manual e informe nota ou CC, número e canal. O hardware precisa aceitar esse retorno. Evite endereços de faders motorizados e CC reservados pelo fabricante.

[YouTube Music](YouTube.png) · [Exemplo de luzes](Luzes.png)

## Wheels

Inicie uma faixa em volume baixo. Gire a borda sem tocar o topo para variar momentaneamente a velocidade e a altura do som. A reprodução retorna à velocidade anterior. Toque o topo e gire para mover o som nos dois sentidos. Ao soltar, o player ajusta a posição uma única vez. As duas rodas usam a mesma faixa e o primeiro toque tem prioridade. A roda depende de reprodução ativa.

O scratch usa uma janela móvel de **5 segundos em memória**, com recuo limitado a 4,5 s e avanço limitado pelo áudio já disponível. Um giro para frente encontra esse limite quando ainda há pouco áudio na memória. Na troca de faixa e na busca, o histórico é reiniciado. O áudio não é salvo em disco nem enviado ao painel. Uma conexão lenta com o serviço de streaming pode causar espera no fim do gesto.

| Ajuste | Valor inicial | Dica |
|---|---|---|
| Sensibilidade | 1,0 × | Diminua se o giro estiver muito rápido. |
| Aceleração | 0,45 | Use 0 para resposta linear. |
| Pitch máximo | 12% | Limita a variação temporária. |
| Estabilizar toque | 16 ms | Aumente um pouco se o toque oscilar. |
| Ignorar passos até | 0 | A Starlight usa passos unitários. Um limiar de 1 os elimina. |
| Valores relativos | 1 / 127 | Há opções de centro em 64 e sinal com magnitude. |

O mapeamento segue a [tabela MIDI da Starlight no Mixxx](https://github.com/mixxxdj/mixxx/blob/main/res/controllers/Hercules%20DJControl%20Starlight.midi.xml). Os lados usam os canais 2 e 3. O toque usa nota 8, o giro com toque usa CC 10 e a borda usa CC 9. Soltar é detectado por Note Off ou por Note On com velocidade zero. Em controladoras que usam o mesmo CC para ambos os giros, associe o giro pela borda e o toque. O estado da nota faz a separação.

O leitor acumula os passos e o transporte usa uma tarefa separada, com intervalo mínimo de 22 ms entre movimentos. A liberação tem prioridade. O player desfaz a alteração se parar de receber mensagens. Após quatro segundos de toque sem movimento, o painel também libera a roda. O efeito usa Web Audio e a propriedade [preservesPitch](https://developer.mozilla.org/en-US/docs/Web/API/HTMLMediaElement/preservesPitch) do player.

[Veja a aba Wheels](Wheels.png)

## Instalação, testes e restauração

A instalação preserva o Flatpak original. A cópia do usuário é iniciada por `/home/idmir/.local/lib/som31/iniciar-youtube`. O atalho do KDE usa a mesma conta, o mesmo servidor local autenticado e o mesmo perfil do player. Uma atualização do Flatpak faz o atalho voltar ao original até a extensão ser compatibilizada. Se a aba mostrar **aguardando extensão**, feche o player e abra-o pelo menu do KDE. Abrir diretamente o Flatpak padrão usa apenas os comandos da versão oficial.

Na pasta de desenvolvimento, `work/dinamico/plugin/` contém o código da extensão. O empacotador verifica a versão do pacote instalado. A função de integração aceita comandos específicos do painel pelo servidor local autenticado. As credenciais ficam fora do backup.

Para repetir os testes locais com controles simulados, use o terminal na raiz de desenvolvimento.

```bash
cd "/home/idmir/Documents/Codex/2026-12-21/situa-o-desde-que-instalei-meu-2/work/dinamico"
python3 -B tests/test_controllers.py
node tests/test_effect.cjs
bash tests/bancada.sh portas.sh
bash tests/bancada.sh grupos.sh
bash tests/bancada.sh retorno.sh
```

O [backup da versão anterior](antes.tar.gz) guarda os arquivos alterados do painel e os ajustes de áudio e do Mixer. Para desfazer a atualização, feche o YouTube Music e use o comando abaixo. Ele repõe os ajustes da data da instalação, inclusive as mixagens existentes naquela data. Salve antes as alterações posteriores que queira manter.

```bash
python3 -B "/home/idmir/Documents/Codex/2026-12-21/situa-o-desde-que-instalei-meu-2/work/dinamico/release/instalar.py" restaurar
```

O retorno desativa o atalho personalizado e preserva a cópia local dos arquivos do player para eventual reinstalação. O serviço de áudio da placa permanece em execução.
