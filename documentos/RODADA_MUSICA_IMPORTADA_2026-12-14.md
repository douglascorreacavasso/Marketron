# Rodada — música importada no estúdio

14/12/2026. Base: ccb21130d219fd935234f8f1da19a5c134f38a7c, que já incluía narração WAV, faixa de voz, ducking e prévia sonora.

Novo modo de trilha WAV local independente da narração. Permite escolher o ponto de início no arquivo, volume e mixagem com a voz existente. PCM 16 bits, 44,1 kHz, mono/estéreo (mixagem mono), até 6 MiB e 60 s. Recorta o excesso ou completa com silêncio, com rampas de até 100 ms. Não repete nem altera a velocidade. A prévia e o MP4 usam a mesma função de mixagem. Metadados registram o início, não o conteúdo base64. Validação da requisição antes da produção e limite HTTP de 40 MiB (preserva upload de foto de 24 MB). Arquivo escolhido permanece local. Compatível com WAV produzido por Warflow, sem integração automática.

Validação: parser JS e 10 verificações isoladas do ponto de início executadas. Dois testes Python acrescentados, ainda não executados nesta sessão. Homologação da interface, MP4 e áudio real pendentes. Não inclui MP3, repetição, estéreo na saída ou editor de música multifaixas. Nenhuma dependência nova.
