# Rodada — transições por cor e duração

14/12/2026. Base: f87d92e10d85dec8a218cad1507f6b6c86f0a542 (já continha corte e escurecimento).

Acrescentado clareamento suave e três durações de transição (0,2/0,4/0,6 s). O M06 divide cada efeito na fronteira das cenas sem alterar a duração total. O player simula a cor e duração escolhidas; o roteiro JSON registra o tempo efetivo (zero para corte). Padrão e chamadas antigas preservados. Validação estrita das opções.

Validação: sintaxe JavaScript e 34 verificações isoladas de opacidade/corte aprovadas. Teste isolado em FFmpeg com vídeo sintético vermelho de 3 s a 30 fps, duas fronteiras, cores preta/branca e três durações: seis combinações produziram 90 quadros cada; amostras nos cortes atingiram preto/branco e retornaram à cor original entre efeitos. Teste do filtro, não da execução integral do Marketron. Um método de teste Python acrescentado, não executado. WebView/Windows, áudio e equivalência visual em anúncios reais pendentes. Clareamento não é dissolução entre imagens; a prévia continua silenciosa. Nenhuma dependência adicional.
