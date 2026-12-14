# Rodada — roteiro audiovisual editável

14/12/2026. Base: 156e554b4b51475dc99c506370959af8fe3fa591.

O M06 recebe três cenas com duração individual (passo de 0,1 s, mínimo 1 s), chamada opcional e total validado pelo servidor. O estúdio exibe uma linha de tempo proporcional, total em tempo real e botão de redistribuição. Cada cena utiliza o briefing comercial como base; a chamada manual não altera a ficha VA. O motor salva roteiro.json junto aos quadros, inclusive sem FFmpeg, com início, duração, chamada configurada e arquivo de cada cena. O áudio conserva a duração total. O endpoint do estúdio já encaminha as opções retornadas por opcoes_video; a API anterior sem cenas continua compatível.

Validação realizada: parser JavaScript aceitou app.js; conferência estática dos IDs novos. Acrescentados três testes Python, ainda não executados nesta sessão. Não foi feita renderização nesta rodada. O editor tem três cenas fixas, sem arraste, edição livre de camadas, prévia animada ou transição entre cenas. Valores e textos comerciais precisam de revisão antes da aprovação. Nenhum envio, serviço pago ou nova dependência.
