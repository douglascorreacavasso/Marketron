# Rodada — roteiro com cenas variáveis

14/12/2026. Base: 06a862a5680e98cdb4756e81ffb16846f50c8a43.

M06 e interface passam a trabalhar com 2 a 6 cenas, CTA e duração por cena. Comandos adicionar, remover e mover para cima/baixo. Alterações na quantidade redistribuem o tempo em décimos, com mínimo de 1 segundo; mover preserva CTA e duração. A seleção de foto continua sequencial pela posição. Storyboard e JSON registram a ordem e os tempos reais do roteiro; sem FFmpeg, continuam disponíveis os cartões. Não houve alteração no cadastro VA.

Validação: sintaxe JavaScript verificada e 23 verificações isoladas executadas sobre a distribuição/validação JavaScript (quatro durações × cinco quantidades e três limites inválidos). Dois métodos de teste Python adicionados, não executados. O ambiente não consegue clonar o repositório por DNS; teste integral, FFmpeg e interface gráfica pendentes. Ordenação por botões, sem arraste livre ou transições novas. Nenhum serviço externo obrigatório.
