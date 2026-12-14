# Rodada — fotografias por cena

14/12/2026. Base: f8e1e66ac35031f236b464d4de428f9fea57e5b1.

O roteiro permite selecionar uma fotografia existente do produto por cena ou manter o modo automático. A seleção explícita acompanha os tempos e CTA ao mover cenas e aparece em miniatura. Se o produto ou catálogo mudar, referências indisponíveis ficam sinalizadas e impedem a geração até revisão. O servidor normaliza a referência, verifica pertencimento ao catálogo do produto e o M05 rejeita imagem explícita ausente/ilegível em vez de trocar silenciosamente. O roteiro JSON registra a referência escolhida. Não altera dados do VA.

Validação: sintaxe JavaScript e 24 verificações isoladas de distribuição e validação de referências executadas com êxito. Dois testes Python acrescentados, não executados nesta sessão. Interface gráfica, geração de vídeo integral e Windows ainda pendentes. Não inclui upload por cena, arraste livre, prévia animada ou transições. Miniatura indica a foto, não a composição final. Uma falha ao carregar foto durante renderização pode deixar uma pasta parcial sem MP4; não é publicação. Nenhuma nova dependência externa.
