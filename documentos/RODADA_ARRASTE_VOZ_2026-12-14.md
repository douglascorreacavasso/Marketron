# Rodada — arraste de voz e correção do limite musical

Base: 1f9d587cde9b32ed3b72f2a6b49004893c89344e.

Corrigido conflito entre importação de música de até 60 s e o analisador WAV limitado a 30 s. A narração permanece limitada a 30 s; a música usa 60 s, respeitando o limite comum de 6 MiB. Faixa de voz aceita arraste por Pointer Events (mouse/toque), captura do ponteiro, cancelamento e limites calculados por amostras. O slider e o campo numérico continuam disponíveis. A onda é redesenhada apenas quando a análise do arquivo muda, reduzindo trabalho durante a movimentação. Não se corta a voz automaticamente. Motor de mixagem e importação musical anterior preservados.

Validação: sintaxe JS e 30 verificações isoladas executadas sobre o código efetivo, incluindo PCM, duração musical de 45 e 60 s, rejeições, arredondamento e limites do arraste. Testes reproduzíveis em testes/test_onda_narracao.cjs. Não foi realizada interação gráfica real com mouse/toque, WebView Windows ou exportação MP4. Sem dependências novas; importação continua restrita a WAV PCM.
