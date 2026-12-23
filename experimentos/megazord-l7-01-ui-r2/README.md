# MEGAZORD L7-01 — controlador do Catálogo Marketron (R2)

Continuação cumulativa de f22617845f25d30c6876ebd24b3d2545d46508c4. A prova anterior era integração por script e pacotes locais. Agora há um caminho real no HTML/JS do Catálogo, servido pelo servidor Python Marketron no perfil isolado, que inicia os jobs de um New API autenticado e verifica a prévia antes de montar o pacote. **Não é comércio ativo.**

## Resultado real (Windows)

- Fixture autoral novo, organizador geométrico verde de dois compartimentos, sem preço, estoque, contato, URL de compra ou cliente. VA Banco/mídia real, sincronização nativa corrigida na rodada anterior; uma criação, cópia da foto SHA idêntico, DB VA sintético SHA intacto.
- A ação “Criar rascunho local” exige confirmação, executa M04 e M05 reais, cria uma campanha planejada com orçamento e automação zero e uma peça quadrada 1080×1080. Texto usa frases estritamente verificadas; sobreposição de demonstração elimina CTA e preço que o M05 original introduzia. CCS motor.js real responde cor verde; VA abstém garantia sem dados.
- A prévia mostra mídia, texto e SHA-256 vinculando campanha, conteúdo, canal e bytes da mídia. Só a segunda ação explicitamente confirmada é aceita. Modificação de um byte depois da prévia bloqueia a aprovação; restauração exata permite validar.
- M09 da rodada anterior monta a pasta local. Verificados manifesto, texto e mídia copiada; SHA coincide com o arquivo aprovado, `local_only=true`, `sent=false`. Nenhuma API pública de publicação. Um único produto/campanha/conteúdo/aprovação/publicação pronta local; contatos, publicação externa e cobrança = 0. Repetir aprovação e criação retorna o mesmo recibo/campanha; reload preserva.
- **19 controles de UI/HTTP/estado + 3 negativas no New API + 40 regressões nativas**. Quatro jobs concluídos (duas execuções de motores e dois retornos idempotentes), dois falharam propositalmente (hash trocado; mídia adulterada). Sem erro de console e sem rede externa do renderer.
- Capturas `proof-draft.png` e `proof-ready.png` são quadros reais da UI offscreen do Electron após a abertura natural, e mostram o hash e a confirmação local; não são mockups. `proof.json` só contém evidência sintética. Nenhum programa instalado ou base real foi tocado.

## Reprodução

Na cópia candidata desta branch, com Python + Pillow e Node locais, mantenha diretório de estágio novo em E:. Extraia apenas fontes próprias:
- VA commit c615a14d6d5987beb5a88bd2501d4a9fab8adf72: pasta PROGRAMA_V1/va (sem DADOS).
- CCS 073576cfacc01b0560cad57e93177f4e271cc667: PROGRAMA_V1/web/motor.js.
- New API 51071f47cd89d3bd071ca2fc0ab748c0c03afdbb: programa/candidato/server.py.

Execute `python -B experimentos/megazord-l7-01-ui-r2/run-ui-r2.py` com variáveis de ambiente L701_TEST_STAGE (pasta inexistente), L701_VA_ROOT (pasta PROGRAMA_V1 pinada), L701_CCS_JS (arquivo motor.js pinado), L701_NEWAPI_ROOT (pasta candidato pinada) e L701_ELECTRON (Electron 39.8.10 oficial). A rota experimental fica desativada por padrão; sem configuração explícita o painel permanece oculto (GET retorna enabled=false e POST 404). O runner inicializa um perfil/VA novos, não copia clientes, limita operações a um fixture e bloqueia o fallback de VA para instalações reais. A UI offscreen não permite requisições externas. Não usar dados de produção. O teste unitário nativo passou 40/40 com VA sintético e socket externo recusado.

Apenas o corredor sintético imagem + texto foi demonstrado nesta rodada (M06/vídeo fica na prova R3 anterior; Estúdio Mídia dedicado não integrado). Não homologa aquisição, pagamento, venda, postagem, automação da loja real, banco de clientes, criação generalista de campanhas ou Megazord inteiro. Nenhuma promoção do instalado.
