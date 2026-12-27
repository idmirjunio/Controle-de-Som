# Controles Detented de graves, médios e agudos

Use um knob **Detented** para ajustar o ganho de uma faixa no Mixer. A posição central equivale a 0 dB. Um clique duplo no disco leva o ganho de volta ao centro.

## Configurar um canal

1. Abra **Controle de Som 3.1** nas Configurações do Sistema. Em **Equalizador** (Ctrl+2), escolha a saída e, se estiver em 3.1, o modo **Música** ou **Cinema**.
2. Em **Mixer** (Ctrl+1), selecione a mixagem. Use um canal existente ou clique em **+ Canal** para adicionar um canal MIDI.
3. Abra **⋮ → Tipo de knob…** e escolha **Detented · Com trava central**. Para editar um canal já configurado, clique em **Detented** na base do canal.
4. Em **Faixa**, escolha **Graves**, **Médios** ou **Agudos**. Em **Comportamento**, escolha **Fixo** ou **Adaptativo**. Selecione os destinos em **Canais do equalizador** e clique em **Salvar**.
5. Gire o disco com o mouse ou abra **⋮ → Vínculos MIDI** e clique em **Associar** na linha **Ganho**. Mova o controle físico para terminar a associação. **Esc** cancela o aprendizado.

[Ver o Mixer](../Controladoras/Mixer.png) · [Ver o Equalizador](../Controladoras/Equalizador.png) · [Preparar Bass e Filter na Starlight](../Controladoras/Guia.md)

## Escolher entre ganho fixo e adaptativo

**Fixo** mantém o ganho solicitado, sujeito aos limites de cada caixa. **Adaptativo** acompanha o nível médio da faixa filtrada. Até −30 dBFS RMS, aplica o reforço integral. Conforme o sinal sobe, reduz o reforço até chegar a 0 dB em −15 dBFS RMS. O detector tem ataque de cerca de 20 ms e retorno de 300 ms. Os cortes permanecem fixos nos dois modos.

A opção **Banda específica do EQ** edita diretamente uma banda do equalizador. Nesse caso, escolha a frequência e os canais que contêm a banda. A opção de comportamento adaptativo aparece para as três faixas de tom. Ao passar de uma banda específica para uma faixa de tom, os ajustes que já estavam no EQ são preservados.

## Frequência, fator Q e limites

| Faixa | Centro automático | Q inicial | Reforço total máximo por caixa |
|---|---|---|---|
| Graves do subwoofer | 85 Hz | 0,7 | +3 dB |
| Graves das frontais e da central | 150 Hz | 0,7 | +1 dB |
| Médios | 1 kHz | 0,7 | +3 dB |
| Agudos | 6 kHz | 0,7 | +3 dB |

Para definir o centro manualmente, desmarque **Frequência adequada a cada caixa** e ajuste **Centro (Hz)**. O **Fator Q** continua disponível com a frequência automática. Um Q maior estreita a faixa.

O mínimo é −12 dB. Cada caixa aceita até seis controles de faixa. Quando dois ou mais controles reforçam a mesma faixa na mesma caixa, o motor reparte o limite proporcionalmente. Por exemplo, se dois knobs de graves pedirem +1 dB cada na frontal esquerda, cada um contribuirá com +0,5 dB. Um controle vinculado ao subwoofer e às frontais pode indicar +3 dB, mas as frontais continuam limitadas a +1 dB nos graves.

## Perfis e destinos

Cada knob guarda ganho, comportamento, frequência e Q em cinco perfis. São os dois modos 3.1, **Música** e **Cinema**, e as três saídas estéreo, **verde**, **rosa** e **rosa + verde**. A faixa e as caixas selecionadas são comuns aos cinco perfis da mixagem. Ao trocar de mixagem, os ajustes anteriores ficam guardados.

**Esquerda**, **Direita**, **Central** e **Subwoofer** identificam as caixas físicas. Se um destino estiver ausente da saída atual, o vínculo volta a atuar quando a caixa estiver disponível. Se todos os destinos estiverem ausentes, o Mixer exibe **Fora do perfil**. Na saída **rosa + verde**, o KDE apresenta dois canais estéreo e o motor aplica os ajustes de cada caixa separadamente.

Para conferir o cabeamento, use **Equalizador → Ajustes EQ → Ligação das caixas 3.1…**. Pause a reprodução antes de mudar a ligação. Ela vale para Música e Cinema. Para salvar uma cópia dos perfis do equalizador, escolha **Ajustes EQ → Exportar todos os perfis…**.

## Calibração e proteção

Comece em 0 dB com o volume baixo. Para o subwoofer de 12 cm desta instalação, uma referência inicial é **Graves**, **Adaptativo**, frequência automática de 85 Hz, Q 0,7 e +1 dB. Se ouvir estalos, chiado ou distorção, baixe o volume e volte ao centro.

Em 3.1, o subwoofer recebe um passa-altas de 60 Hz com inclinação de 24 dB por oitava, além do passa-baixas ajustado no perfil. Em estéreo, um reforço de graves ativa a proteção de 60 a 150 Hz para o subwoofer e o passa-altas de 150 Hz para as outras caixas selecionadas. A proteção digital atua por saída e não mede a temperatura, a tensão ou o deslocamento físico dos falantes.

Consulte o [README do projeto](../../README.md) para verificar o motor de áudio e o módulo das Configurações do Sistema.
