# Rodada — estabilidade e contraste visual

Base: b78485614c23fc03f85ddbfcbb9c576349dfac6a.

A execução anterior do GitHub Actions (49445722510) rodou 107 testes e teve quatro erros: duas regressões de áudio/vídeo e duas de versionamento/renderização. Os logs mostram ValueError: Operation on closed image. As quatro simulações devolviam sempre a mesma instância PIL, embora o renderizador real produza nova imagem por chamada. Corrigidas para criar uma instância nova, mantendo todos os testes e o fechamento de recursos de produção.

Auditoria visual ampliada com contraste nominal de três pares de cores (texto/painel, destaque/painel, texto/botão), limiar conservador de 4,5:1. A interface exibe detalhes de encaixe, tamanho da fonte e razões de contraste. Não é verificação de acessibilidade integral, contraste pixel a pixel ou OCR. Três novos testes de contraste adicionados. Sintaxe JS verificada. Resultado da nova suíte deve ser conferido no Actions; não equivale à homologação gráfica do Windows. Nenhuma nova dependência.
