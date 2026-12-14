# Rodada — transições entre cenas

14/12/2026. Base: 80ba06750a862beac0030afc8526d5071feca97f.

Nova opção de corte direto (padrão) ou escurecimento de 0,4 s centrado em cada troca de cena. O FFmpeg aplica fades limitados às janelas de 0,2 s antes e depois de cada corte, sem alterar a duração; o player silencioso simula a mesma curva. O roteiro JSON registra a transição. A trilha mantém sua duração; não há sobreposição de áudio nem crossfade entre imagens. Mantida compatibilidade com chamadas anteriores.

Validação: 14 verificações JavaScript isoladas de opacidade e corte executadas e sintaxe aceita. Teste real isolado em Linux com FFmpeg: três JPEGs sintéticos 320×180, vídeo de 6,4 s e 192 quadros confirmados por ffprobe; amostragem RGB em nove instantes mostrou escurecimento nas duas fronteiras e recuperação das cores. O teste usou o mesmo encadeamento de filtros, não o aplicativo completo. Um teste Python adicionado, não executado nesta sessão. Full HD, Windows, combinação com trilha/zoom/fade e aparência de produtos reais ainda pendentes. Não é dissolução cruzada; nenhuma nova dependência.

Integração: alteração concorrente ba056f211c936e1f00196dfb1b8ec927a0db4425 adicionou arraste e duplicação. A rodada foi reaplicada sobre esse commit, preservando suas mudanças; sintaxe JavaScript verificada novamente.
