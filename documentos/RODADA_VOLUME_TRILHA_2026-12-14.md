# Rodada — volume da trilha na produção

Base: f3e45cfa4b5aab65176c3668957337e0749961e4.

Controle de volume de 0 a 100% no briefing audiovisual, validado pelo servidor. O mesmo ganho é aplicado às amostras PCM da prévia e do WAV de exportação; o M06 usa o WAV resultante no MP4, sem ganho adicional. O player inicia com volume de escuta de 100% para evitar atenuação dupla; silenciar e controlar escuta não altera o briefing. Volume zero mantém uma trilha silenciosa com a duração original. Valores omitidos mantêm 100%, preservando chamadas anteriores. O JSON registra trilha e volume.

Validação: sintaxe JavaScript conferida. Três métodos de teste Python acrescentados. A homologação integral no WebView, FFmpeg e Windows permanece pendente. O ganho é linear de amplitude, não normalização perceptual de loudness. A importação de narrações e músicas externas não está incluída nesta rodada. Nenhuma nova dependência, serviço pago ou alteração no catálogo VA.
