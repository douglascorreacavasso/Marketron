# Modo aula

Sete passos para dominar o Marketron usando os seus próprios produtos. Cada passo tem uma tarefa
curta e o resultado esperado.

## 1. Conhecer a central

Abra o programa e observe o Painel: produtos, campanhas ativas, alcance, cliques, publicidade e a
fila de operações. O selo do topo diz se as automações estão liberadas.

**Tarefa:** clique em **Interromper tudo** e depois em **Retomar**. O selo muda de cor nos dois
sentidos.

## 2. Cadastrar o primeiro produto

Em **Produtos**, cadastre um programa seu. Descrição com uma frase concreta e três palavras-chave
já bastam.

**Resultado:** o produto aparece na lista e nos seletores do Estúdio e das campanhas.

## 3. Produzir conteúdo

No **Estúdio**, escolha o produto, marque *post*, *carrossel* e *e-mail* e gere. Abra um conteúdo
e leia: o texto foi montado por estruturas e bancos de frases, não por IA.

**Resultado:** três textos na lista e cinco peças gráficas na pasta de saídas.

## 4. Agendar

No **Calendário**, clique em **Agendar pendentes**. O motor M08 escolhe dia e hora pelo histórico
de cada canal.

**Resultado:** a semana preenchida, com no máximo dois itens por canal ao dia.

## 5. Medir

Abra **Relatórios → Estatístico**, depois **Funil** e **A/B**. Compare a leitura com os números:
CTR médio, gargalo do funil e p-valor do experimento de exemplo.

**Resultado:** você sabe qual canal sustenta o resultado e onde o funil trava.

## 6. Automatizar com regras

Em **Estratégias**, crie uma regra: campo `ctr`, operador `<`, valor `0.01`, ação
`testar_alternativa`. Rode o motor Otimizador e veja a decisão no histórico.

**Resultado:** uma regra ativa e um evento registrado.

## 7. Fechar o ciclo

Rode **Motores → Rodar pipeline**. O Orquestrador executa Radar, Estratégia, Redator, Designer,
Agenda, Publicador, Estatístico e Otimizador em sequência, respeitando a pausa.

**Resultado:** o programa produz, agenda, mede e corrige sozinho dentro das regras que você
definiu — e para no botão vermelho quando você quiser.

---

### Exercícios extras

- Cadastre um concorrente e veja o comparativo de preço no motor M02.
- Aumente o limite de conteúdos no Estúdio e observe o bloqueio por repetição.
- Apague um produto de exemplo e veja os seletores se atualizarem.
- Exporte `saidas/vitrine/index.html` e abra no navegador: é uma página pronta para publicar.
