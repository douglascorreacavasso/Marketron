# Manual do MARKETRON

## 1. Primeiro acesso

1. Abra o programa (`run_marketron.py`). A janela mostra o **Painel** com os números do banco local.
2. O programa já vem com quatro produtos de exemplo (Artezão, Origami, NexSQL e CIS) e dados
   fictícios de demonstração. Apague ou edite em **Produtos** quando cadastrar os seus.
3. O selo no topo indica **Operacional** ou **Pausado**. **Interromper tudo** para qualquer
   automação imediatamente; **Retomar** libera de novo.

## 2. Cadastrar produtos

Em **Produtos**, preencha nome, categoria, público, preço, site, repositório, descrição e
palavras-chave. Tudo o que os motores produzem parte desse cadastro: descrição vira texto e
página, palavras-chave viram SEO, repositório alimenta o GitHub Marketing.

## 3. Produzir materiais

Em **Estúdio**:

1. Escolha o produto.
2. Marque os formatos (post, carrossel, e-mail, artigo, stories).
3. Marque **Banner e carrossel** para gerar arte; **Vídeo** se o FFmpeg estiver instalado.
4. Clique em **Gerar materiais**.

Os textos aparecem em **Conteúdos gerados**. **Ver** abre o texto; **Aprovar** libera o conteúdo
para a agenda. As artes e o vídeo ficam em `saidas/conteudos` e o botão **Abrir arquivo** nos
relatórios mostra o resultado.

## 4. Planejar e agendar

- **Motores → M03 Estratégia** monta o plano semanal com base no CTR histórico.
- **Calendário → Agendar pendentes** distribui os conteúdos aprovados nas melhores janelas de
  cada canal (M08), respeitando limite diário e intervalo mínimo.
- O calendário mostra a semana corrente com canal, horário e título.

## 5. Publicar com apoio

**Motores → M09 Publicador** cria um pacote por publicação em `saidas/publicacoes`, com o texto,
a imagem e as instruções específicas da plataforma. O envio em si continua sendo seu, salvo
quando você configurar uma API oficial gratuita.

## 6. Medir

- **Relatórios → Estatístico**: alcance, cliques, CTR e gráfico por canal.
- **Funil**: conversão por etapa e o gargalo principal.
- **A/B**: comparação de formatos com p-valor; amostra pequena é dita como pequena.
- **Fiscal**: despesas do mês, teto e custo por conversão.
- **CRM**: leads por etapa e quem está quente.
- **SEO**: problemas por página, termos sugeridos, sitemap e robots.

## 7. Regras de automação

Em **Estratégias → Editor visual de regras**, escolha o campo, o operador, o valor e a ação. Exemplo:
`ctr < 0.01 → testar_alternativa`. A regra passa a valer imediatamente e cada disparo aparece em
**Histórico de automações** no Painel.

## 8. Custos

Em **Configurações**, o **Modo gratuito** vem ligado: qualquer ação com custo é bloqueada. Se
você definir um orçamento mensal, o simulador de publicidade (M11) passa a mostrar cliques,
conversões e custo por conversão — mas o gasto real continua exigindo sua autorização explícita.

## 9. Backup e restauração

1. Feche o programa.
2. Copie a pasta `dados/` (o arquivo `marketron.db` é o banco inteiro).
3. Para restaurar, devolva a pasta com o programa fechado.

Guardar `saidas/` preserva os materiais gerados.

## 10. Problemas comuns

| Sintoma | Causa provável | Solução |
| --- | --- | --- |
| Janela não abre | pywebview ausente e navegador não encontrado | `pip install pywebview` ou abra com `--web` |
| Vídeo não é gerado | FFmpeg fora do PATH | instale o FFmpeg; os quadros e o storyboard continuam sendo gerados |
| Contatos não recebem e-mail | sem consentimento registrado | marque o consentimento no banco (`contatos.consentimento = 1`) |
| Números zerados | banco recém-criado | rode o motor Estatístico e agende os primeiros conteúdos |
