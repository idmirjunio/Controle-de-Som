# Detented de graves, médios e agudos

Versão instalada e testada em 26/12/2026.

## Configurar

1. Abra Controle de Som → Knobs.
2. Clique no tipo de um canal existente ou em + Canal.
3. Escolha Detented. Em Faixa, selecione Graves, Médios ou Agudos. A opção Banda específica do EQ permanece disponível.
4. Escolha Fixo ou Adaptativo, marque os alto-falantes e salve.
5. Use o knob com o mouse ou associe um controle MIDI. O centro é 0 dB e o mínimo é −12 dB. O máximo varia conforme a faixa e as caixas selecionadas.

O modo Fixo mantém o ganho escolhido. O modo Adaptativo acompanha o nível RMS filtrado da faixa, aplicando o máximo nos trechos moderados (até −30 dBFS) e reduzindo esse reforço progressivamente até 0 dB em −15 dBFS. O detector usa ataque de aproximadamente 20 ms e retorno de 300 ms. Ganhos negativos são cortes fixos.

## Frequências e proteção

| Faixa | Centro inicial | Q | Reforço máximo total por caixa |
|---|---|---:|---:|
| Graves no subwoofer | 85 Hz | 0,7 | +3 dB |
| Graves nas caixas pequenas | 150 Hz | 0,7 | +1 dB |
| Médios | 1 kHz | 0,7 | +3 dB |
| Agudos | 6 kHz | 0,7 | +3 dB |

Desmarque Frequência adequada a cada caixa para escolher a frequência manualmente. Q é ajustável sempre. O controle permite até seis knobs por caixa. Cada um conserva sua própria posição. Ganhos positivos de knobs simultâneos da mesma faixa dividem o limite de reforço da caixa.

No 3.1, o subwoofer agora tem passa-altas de proteção em 60 Hz (Linkwitz–Riley 24 dB/oitava), além do passa-baixas de crossover já configurado. Os demais cortes e EQs que você já ajustou são preservados. Quando um reforço de graves está ativo no estéreo, a saída da caixa selecionada recebe a proteção de graves adequada (60–150 Hz para o subwoofer, passa-altas em 150 Hz para as caixas pequenas). O limitador age por saída, mantendo as outras independentes.

## Perfis

Os vínculos identificam fisicamente Esquerda, Direita, Central e Subwoofer em todas as rotas. Em um perfil que não tenha a caixa, o vínculo fica em espera. No perfil rosa + verde, cada saída física tem sua própria cadeia de reforços embora o KDE continue apresentando dois canais estéreo de programa.

Cada knob guarda independentemente sua posição, modo, frequência e Q nos cinco perfis (Música, Cinema, verde, rosa e duplo). Faixa e vínculos são comuns aos cinco. Os ajustes de outra mixagem ficam guardados quando se troca de mixagem.

O Detented anterior de banda específica continua alterar o EQ manual normal. O novo controle de faixa é uma camada adicional. Ao converter um knob antigo, os valores que ele gravou anteriormente no EQ não são apagados.

## Calibração do seu equipamento

Comece com 0 dB e use volume baixo. Sugestão inicial para o falante de 12 cm: Graves, Adaptativo, 85 Hz automático, Q 0,7 e +1 dB. Aumente até +3 dB somente se tocar limpo. Para as caixas pequenas, o reforço de graves é limitado a +1 dB.

O controle de proteção atua em áudio digital e não mede tensão, temperatura ou movimento dos falantes. Se ouvir estalos, chiado ou distorção, diminua o volume e volte o knob ao centro. O ajuste físico final depende da resposta das caixas e da alimentação do PAM8403.

## Testes e arquivos

- Testes LADSPA com sinais sintéticos: `work/dinamico/tests/test_tones.py`.
- Testes de GUI, perfil e persistência: `work/dinamico/tests/test_tone_gui.py`.
- Integração com PipeWire isolado e áudio/mapeamentos anteriores: `work/dinamico/tests/integracao-dinamico.log`.
- Backup antes da instalação: `antes.tar.gz`. Contém os arquivos substituídos e as configurações anteriores, sem a credencial do YouTube Music.
- Documentação de desenvolvimento atualizada: [README do workspace](../Desenvolvimento/README.md).
