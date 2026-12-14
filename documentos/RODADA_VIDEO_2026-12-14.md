# Rodada — vídeo publicitário configurável

14/12/2026. Base: 412fecce2e63705bdf7c7694f9427d6beac8ef84.

M06 passa a aceitar vertical 1080×1920 ou horizontal 1920×1080, durações 6,4/9/15/30 s e movimento estático, zoom central limitado a 2,5% ou fade de entrada/saída. Trilha instrumental acompanha a duração; FFmpeg recebe limite de tempo, 30 fps e H.264. O storyboard de três quadros aparece na galeria se não houver MP4; não é registrado como vídeo publicado. Cadastro mantém campanha e formato. Removido caminho FFmpeg específico de um usuário; PATH e outros caminhos de instalação continuam disponíveis.

Validação: sintaxe JS conferida; em ambiente Linux, FFmpeg 7.1.5 renderizou três cartões sintéticos horizontais com o filtro zoom, produzindo MP4 1920×1080, 192 quadros, 6,4 s (ffprobe). Teste isolado do filtro, não execução integral do Marketron. Quatro testes Python novos, ainda não executados. Windows, áudio integrado, demais durações e inspeção visual de anúncios reais pendentes. Zoom movimenta o cartão completo, não recorta/segmenta o produto; editor livre de timeline ainda não existe. Nenhum novo serviço externo, IA ou custo publicitário.
