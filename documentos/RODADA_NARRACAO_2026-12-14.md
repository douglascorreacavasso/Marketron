# Rodada — narração WAV e mixagem local

Base: b4f3bd5798196574bcf93242efdfab5a8f88391a.

Importação de WAV PCM 16 bits, 44.100 Hz, mono ou estéreo (até 6 MiB). Voz inicia em zero, não pode exceder o vídeo; se menor, completa com silêncio. Música e voz têm controles independentes; mistura mono com atenuação global se o pico exceder o limite PCM, sem amplificação. Prévia e exportação compartilham o motor. O conteúdo bruto da narração não entra nas opções de vídeo retornadas/logadas; a API encaminha o áudio somente ao M06. Roteiro registra presença de voz e volumes, não o arquivo original. Sem IA, sem serviços externos. Não é editor de áudio completo; não há MP3, resampling, deslocamento temporal ou ducking automático.

Validação: sintaxe JS verificada; três testes Python acrescentados. Teste integral de API, player, Windows e exportação MP4 pendentes. Nenhum upload externo; os bytes são enviados apenas ao servidor local.
