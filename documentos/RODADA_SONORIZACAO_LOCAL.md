# 14/12/2026 — Sonorização local e retorno de produção

Base e6c786aa258668f6f35a2379f8c4c2ecbe1d59cf. Adiciona sintetizador instrumental PCM local (suave/dinâmica), sem IA, áudio externo ou API. M06 oferece trilha opcional, WAV independente e mux AAC no MP4 usando FFmpeg. Sem FFmpeg preserva WAV e quadros, sem declarar vídeo pronto. A tela Anúncios permite selecionar trilha e ouvir arquivos, mostra falhas parciais e não apresenta sucesso integral quando um motor falha. API rejeita produto inexistente e estilo inválido.

Testes novos cobrem determinismo do PCM, parâmetros, fallback e composição do comando FFmpeg com simulação. Não afirmam validação real de codec ou audição. Não inclui locução, gravação de voz, composição musical avançada ou integração Warflow. Preserva catálogo, demais motores e ativos de identidade.
