# Ponte de arquivos — especialistas V0.3
O Marketron verifica hashes de ResearchPack e CreativePack, versão, produto/revisão, vínculo e variante; prepara pedido para Criador; revisa materiais em rascunho; prepara pedido do Publicador somente após aprovação explícita da variante e fuso; recebe AnalysisReport vinculado a produto/variantes. Interface CLI sem execução de programas externos:
python -m marketron.core.fluxo_especialistas solicitar-criativo pesquisa.json faq pedido.json
python -m marketron.core.fluxo_especialistas revisar-criativo pesquisa.json criativo.json revisao.json
python -m marketron.core.fluxo_especialistas solicitar-publicacao pesquisa.json criativo.json decisao.json pedido-publicador.json
python -m marketron.core.fluxo_especialistas revisar-relatorio criativo.json analise.json retorno.json
Não sobrescreve arquivos. Hash não autentica autor, não substitui revisão comercial; relatório vinculado não prova causalidade. Não publica, não dispara CMP, não modifica catálogo VA. Fila e revisão humanas mantidas. Testes com objetos de contrato sintéticos; execução integrada dos repositórios em ambiente real ainda pendente.
