# Rodada — onda e faixa visual da narração

Base: b89c6f7772b1e0cc0eae7459560618fcd1bd7cd5.

O estúdio analisa o WAV PCM no navegador local, exibindo até 160 picos mono e a faixa proporcional ao vídeo, duração, início e fim. Controle deslizante sincronizado com o campo numérico; limite calculado em amostras, sem corte automático de voz. Arquivos incompatíveis, vazios, truncados ou fora do tempo são sinalizados antes do envio. O servidor continua sendo a validação definitiva; motor de áudio, ducking, formatos e integração VA não foram alterados. A análise é cacheada por arquivo selecionado; resultados atrasados não substituem a seleção atual.

Validação: sintaxe JavaScript verificada; 16 casos isolados de PCM mono/estéreo, cancelamento entre canais, dados inválidos e limites de posição executados no ambiente JavaScript. Teste reproduzível em Node em testes/test_onda_narracao.cjs. Não houve execução gráfica do WebView, teste integral de exportação nem teste de áudio real nesta rodada. A onda representa picos do WAV original antes dos ganhos, não a mixagem final. Controle por slider/teclado, sem arraste direto do bloco. Sem dependências novas.
