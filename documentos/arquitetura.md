# Arquitetura do MARKETRON

## Papel no ecossistema

O Marketron é um **auxiliar do VA — Vendedor Assistente**. Não é a base mestre de produtos e não
substitui os outros programas:

| Programa | Papel |
| --- | --- |
| VA | Cadastro e base oficial dos produtos, preços, estoque, fotos e links. |
| Marketron | Transforma produto em campanha: peças, textos, formatos, calendário e pacotes. |
| CMP | Conecta e distribui nas plataformas. |
| CCS | Chats de autoatendimento nos canais. |
| MRC | Padrões de busca e comportamento. |
| OCROTA | Inspeção visual das publicações e dos concorrentes. |
| VID&A | Vídeos dos anúncios. |
| IMAGINE | Imagens e peças gráficas. |
| Warflow | Áudio, locução e trilha. |

O Marketron funciona sozinho; cada integração é opcional. A única dependência de dados é o VA, e
mesmo ela é resolvida por leitura do banco local (o Marketron nunca escreve no VA).

## Visão geral

O Marketron é um monólito local dividido em três camadas:

```
interface (HTML/CSS/JS)  →  servidor local (http.server + JSON)  →  motores →  SQLite
```

- **Interface**: página única servida em `127.0.0.1`, aberta em janela nativa (pywebview) ou em
  janela de aplicativo do Edge/Chrome. Sem framework, sem build, sem CDN.
- **Servidor**: `marketron/core/servidor.py` expõe uma API JSON curta. Não escuta fora de
  `127.0.0.1`.
- **Motores**: vinte e duas classes com a mesma interface (`executar(contexto) -> dict`),
  registradas em `marketron/motores/__init__.py`. Todas herdam de `Motor`, que registra execução,
  duração e resultado em `motor_execucoes`.
- **Banco**: um único arquivo SQLite (`dados/marketron.db`) com WAL, compartilhado por todos os
  motores. Não há cache paralelo de estado.

## Decisões de projeto

| Decisão | Motivo |
| --- | --- |
| SQLite único | Um só lugar para produtos, conteúdo, agenda, métricas e custos; transações simples e backup por cópia de arquivo. |
| Sem IA | O requisito é previsibilidade e custo zero; cada saída é reproduzível a partir de dados e sementes. |
| Produto vem do VA | Evita duas bases de catálogo; o Marketron guarda só os campos de marketing. |
| Sem dependências pesadas | Só Pillow é obrigatório. Estatística (regressão, mediana, teste z) implementada na biblioteca padrão. |
| Publicação assistida | APIs mudam e cobram; o programa monta o pacote e deixa a confirmação para o usuário. |
| Guarda de custos central | Toda operação com dinheiro passa por `Guarda.pode_gastar`; o padrão é gratuito. |
| Regras em JSON | O editor visual grava condição e ação em texto simples, auditável e exportável. |

## Fluxo de dados

1. **Produto** importado do VA (nome, categoria, preço, fotos e link de compra).
2. **Estratégia** escolhe canais por CTR histórico e monta o plano (M03).
3. **Redator** gera textos (M04) e **Designer** as artes (M05); **Videomaker** monta o vídeo (M06).
4. **Agenda** distribui os conteúdos nas melhores janelas (M08) e cria a fila de publicações.
5. **Publicador** gera pacotes por canal (M09); **Vitrine** e **SEO** preparam as páginas (M20, M10).
6. **Métricas** alimentam **Estatístico**, **Funil**, **A/B** e **Otimizador** (M16, M14, M15, M17).
7. **Orquestrador** repete o ciclo (M22) respeitando a interrupção geral.

## Esquema do banco (resumo)

- `produtos`, `concorrentes`, `campanhas`, `estrategias`, `regras`
- `conteudos`, `publicacoes`, `agenda`
- `contatos`, `leads`
- `metricas`, `desempenho_horario`, `experimentos`
- `despesas`, `mencoes`, `oportunidades`
- `motor_execucoes`, `eventos`, `configuracao`

## Extensibilidade

Um motor novo é uma classe com `identificador`, `nome`, `responsabilidade` e `executar`.
Basta registrá-lo em `motores/__init__.py`; a interface o mostra automaticamente, e o
Orquestrador pode incluí-lo no pipeline pela configuração (`pipeline`).

## Limites conhecidos

- Sem FFmpeg o vídeo sai como storyboard + quadros.
- A publicação externa não é automática: depende de API oficial, permissão e revisão humana.
- Não há multiusuário: o banco é local e de uso individual.
- Dados de exemplo são fictícios e existem para a interface nunca nascer vazia.
