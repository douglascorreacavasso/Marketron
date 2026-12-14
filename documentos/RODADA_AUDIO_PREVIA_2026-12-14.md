# Rodada — áudio na prévia audiovisual

Base: 5b1a7a1afbac61c1b208f98c7de0ec043305e7fa.

A síntese instrumental usa o mesmo escritor WAV para arquivo de exportação e buffer de memória. A prévia retorna áudio opcional de acordo com a trilha escolhida (sem áudio, suave ou dinâmica); não grava arquivos. Player usa currentTime do áudio como relógio das cenas, permite pausar, reiniciar, buscar posição, alterar volume e silenciar. Fechar/substituir o modal libera o áudio; falha de decodificação permite continuar silenciosamente. Limite de 3,6 milhões de caracteres base64 para o WAV, suficiente para 30 s mono PCM a 44,1 kHz. Não é renderização MP4.

Validação: sintaxe JavaScript verificada. Três métodos de teste Python acrescentados (equivalência WAV, duração da prévia e rejeição de trilha inválida), não executados no ambiente completo. Testes de reprodução, sincronização real e WebView Windows pendentes. Áudio apenas instrumental interno; importação de voz e trilhas externas não implementada. Alterações paralelas de transição preservadas; nenhuma API ou IA obrigatória.
