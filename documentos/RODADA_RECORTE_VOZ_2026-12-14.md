# Rodada — recorte não destrutivo da narração

Base: 7959e9d0fb04fb767c80e873658b152fcb2fde25.

Seleção de início e fim no WAV original em centésimos de segundo, fim em branco usa todas as amostras restantes. A faixa visual e os limites de posicionamento passam a representar o trecho escolhido; botão restaura o original. Servidor valida o recorte antes dos motores, prévia e M06 compartilham a preparação das amostras, com rampa de até 5 ms nas bordas cortadas. O roteiro guarda os pontos reais do recorte e posição no vídeo. WAV original permanece intacto. Música importada preservada.

Validação: sintaxe JavaScript e 39 verificações isoladas de análise WAV, limites, posicionamento e recorte executadas. Dois métodos de teste Python adicionados, não executados nesta rodada. Sem homologação gráfica, Windows, MP4 ou teste auditivo integral. Recorte único contínuo, não editor multifaixa. Sem novas dependências.
