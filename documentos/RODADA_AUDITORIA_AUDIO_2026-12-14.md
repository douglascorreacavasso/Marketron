# Rodada — auditoria sonora do material publicitário

Base: 459f2cdcaa4919ce3d23b11e5531e21eb3bf5b1d.

Novo módulo analisa o WAV final da mixagem antes de codificar AAC. Mede duração, pico de amostra, RMS em dBFS, amostras no limite PCM e percentual aproximado de silêncio por blocos de 100 ms. Alertas orientativos para silêncio completo, RMS abaixo de -35 dBFS, pico acima de -1 dBFS e silêncio de pelo menos 80%. Sem áudio intencional não gera alerta. Prévia e geração exibem os mesmos indicadores; roteiro JSON registra a análise. Não bloqueia exportação nem altera volume, música ou narração. Limiares são heurísticas, não exigências de plataformas.

Validação: sintaxe JavaScript conferida; seis testes Python preparados. A análise não mede LUFS, true peak, inteligibilidade nem o AAC após codificação. Homologação completa do programa e Windows pendentes. Nenhuma dependência externa adicionada.
