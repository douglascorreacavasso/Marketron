# Rodada — auditoria visual do estúdio

Base: 2e4341b49fe43c80f7fba9a8fb72e698d32ef477.

O designer tenta encaixar texto integral antes de abreviar, limitando a redução da fonte a 65% do tamanho inicial. Registra por campo texto integral, reduzido, abreviado ou omitido. Alerta quando a foto está ausente ou ilegível; peças sem foto continuam permitidas. Diagnóstico disponível nas prévias de imagem, galeria, prévia de vídeo e roteiro JSON por cena. Imagens são fechadas depois de usadas. Não altera o catálogo comercial nem publica material automaticamente.

Validação: sintaxe JavaScript conferida. Cinco testes Python adicionados, não executados nesta sessão. A verificação se baseia nas caixas calculadas pelo próprio renderizador; não é OCR, classificação estética nem inspeção do JPEG/MP4 final. Limite de 65% é heurístico; textos extensos podem ainda ser abreviados ou omitidos, explicitamente sinalizados. Homologação gráfica e Windows pendentes. Sem novas dependências.
