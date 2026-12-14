# Rodada — prévia temporária do roteiro audiovisual

14/12/2026. Base: 705cc8fa378b67e779c446e188a17a1002565f54.

Novo endpoint renderiza de dois a seis cartões JPEG em memória, usando briefing, fotos, CTAs e semente do M06. A interface permite reproduzir, pausar, reiniciar, avançar pelo controle de tempo e saltar por cena. Simula zoom e fade, sem áudio; não é MP4 nem exige FFmpeg. A prévia não grava arquivos, conteúdos ou tarefas de publicação. O player interrompe a animação ao perder sua conexão com a interface. Resolução limitada a 480×720 para a visualização.

Validação: sintaxe JavaScript verificada e 23 verificações isoladas executadas sobre limites de cena, efeitos e validação de respostas. Dois testes Python adicionados, não executados. O player completo no WebView, imagens comerciais reais e equivalência com a exportação FFmpeg ainda precisam de homologação. Não inclui transições entre cenas, áudio de prévia ou arraste. Nenhum serviço pago, IA ou alteração no VA.
