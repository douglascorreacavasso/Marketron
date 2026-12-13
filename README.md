<p align="center">
  <img src="identidade_visual/logo.png" width="120" alt="Marketron">
</p>

<h1 align="center">MARKETRON</h1>
<p align="center"><strong>Sua marca em movimento</strong><br>
Estúdio de marketing automatizado por múltiplos motores — local, sem IA e sem assinatura.</p>

---

O Marketron é o **auxiliar de marketing do VA — Vendedor Assistente**. O VA é quem cadastra os
produtos, mantém a base comercial, os preços, as fotos e os links de compra. O Marketron pega
esses produtos e cuida só da parte de marketing: transforma em campanha, monta peças visuais e
textos, organiza o calendário, prepara os arquivos finais para publicação e mede o resultado.

Tudo com **algoritmos tradicionais** — regras, estatística, modelos de texto combinatórios,
composição gráfica procedural e automações locais. Nenhum motor chama inteligência artificial,
nuvem obrigatória ou serviço pago.

Ele não é o dono do ecossistema e não substitui os outros programas: a conexão com as plataformas
é do **CMP**, o atendimento é do **CCS**, os padrões de busca são do **MRC**, a inspeção visual das
publicações é do **OCROTA**, os vídeos são do **VID&A**, as imagens do **IMAGINE** e o áudio do
**Warflow**. O Marketron coordena o marketing e aproveita esses serviços quando eles estão
disponíveis.

## Capturas

| Painel | Motores |
| --- | --- |
| ![Painel](documentos/capturas/painel.png) | ![Motores](documentos/capturas/motores.png) |

![Estúdio](documentos/capturas/estudio.png)

## Como os produtos chegam

- **VA — Vendedor Assistente**: cadastro oficial, banco de produtos, preços, estoque, fotos e links.
- **Marketron**: importa do VA (botão *Sincronizar com o VA*) e mostra os produtos em carrossel.
  Em cada produto você define **slogan, CTA, público, benefícios, objetivo, plataformas e formatos**.
- O Marketron não pede repositório nem trata GitHub como destino de produto. Se o produto for um
  software aberto, o link oficial fica no cadastro do VA, como qualquer outro link de compra.

## O que você ganha

- **Auxiliar do VA** — produtos vêm do Vendedor Assistente, já com preço, foto e link.
- **Fábrica de conteúdo** — um vídeo ou uma demonstração vira vários materiais: posts, carrosséis,
  artigos, newsletters, stories e páginas.
- **Rotina de divulgação** — calendário semanal com horários escolhidos pelo desempenho real de
  cada canal, respeitando limites e sem publicar duas vezes o mesmo material.
- **Decisão por dados** — CTR, conversão, funil, custo por conversão e significância estatística
  no lugar de achismo.
- **Custo zero** — publicidade paga desligada por padrão, bloqueio preventivo de qualquer operação
  com cobrança e botão de interrupção geral.
- **Privacidade** — banco SQLite local; e-mail só para contatos que autorizaram; nenhum dado sai
  do computador sem você mandar.

## Os motores

| Motor | Responsabilidade |
| --- | --- |
| M01 Radar | Pesquisa de mercado e tendências sobre a série histórica. |
| M02 Concorrência | Preços e posicionamento frente aos concorrentes cadastrados. |
| M03 Estratégia | Plano de campanha por regras e CTR histórico. |
| M04 Redator | Textos por modelos combinatórios, com antirrepetição. |
| M05 Designer | Banners, carrosséis, stories e SVG procedurais (Pillow). |
| M06 Videomaker | Storyboard, quadros e vídeo MP4 (FFmpeg opcional). |
| M07 Social | Painel de canais, cotas e limites por plataforma. |
| M08 Agenda | Melhor dia e hora por canal, com intervalo mínimo. |
| M09 Publicador | Pacotes de publicação assistida por plataforma. |
| M10 SEO | Auditoria técnica, palavras-chave por TF-IDF, sitemap e robots. |
| M11 Publicidade | Simulador de mídia paga com bloqueio de gasto real. |
| M12 E-mail | Newsletter só para contatos com consentimento. |
| M13 CRM | Leads, etapas e pontuação de acompanhamento. |
| M14 Funil | Taxas por etapa e identificação do gargalo. |
| M15 Laboratório A/B | Teste z de proporções, p-valor e vencedor. |
| M16 Estatístico | Relatórios e gráfico de desempenho por canal. |
| M17 Otimizador | Corta o que rende pouco e prioriza o que rende. |
| M18 Fiscal | Gastos, receitas, teto mensal e custo por conversão. |
| M19 Vigilante | Menções, sentimento por léxico e alertas. |
| M20 Vitrine | Páginas de produto prontas para publicar, com CTA do produto. |
| M21 Orquestrador | Pipeline que coordena os demais motores. |

## Como rodar

**Windows, sem instalar nada:** execute `Marketron.exe` (na raiz do projeto ou pelo atalho
*Marketron* na área de trabalho). Ele abre em janela própria, com o ícone do programa na barra
de tarefas, e guarda banco e materiais ao lado do executável.

Para regerar o executável: `ferramentas\gerar_executavel.ps1` (PyInstaller embute o ícone e a
interface). O `Marketron.exe` não vai para o Git por tamanho; gere o seu com o script.

**A partir do código**, com **Python 3.10 ou superior**. Para a produção gráfica, **Pillow**. Para o vídeo, o
**FFmpeg** (opcional: sem ele o motor entrega quadros e storyboard). A janela nativa usa
**pywebview** quando instalado; sem ele o programa abre em janela de aplicativo do Edge/Chrome,
sem abas e sem barra de endereço.

```bash
# Windows (PowerShell)
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python run_marketron.py

# Linux / macOS
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python run_marketron.py
```

Atalhos úteis:

```bash
python run_marketron.py --autoteste   # roda a API, os motores e confere tudo
python run_marketron.py --web         # só o servidor local (127.0.0.1)
```

## Testes

```bash
python -m unittest discover -s testes -v
```

Os testes cobrem banco, regras, proteção de custos, textos, artes, SEO, agenda, pipeline e as
rotas da API. Nada depende de internet.

## Estrutura

```
marketron/
  core/        banco SQLite, regras, guarda de custos, servidor local
  motores/     os motores (M01 … M21)
  interface/   a central de operações (HTML/CSS/JS, sem frameworks)
biblioteca/    frases, estratégias e modelos editáveis
identidade_visual/  logo, ícone e vetor
testes/        suíte de testes
documentos/    manual, arquitetura e modo aula
dados/         banco local (criado na primeira execução, fora do Git)
saidas/        materiais gerados (fora do Git)
```

## Custos e limites

- Meta de despesa externa obrigatória: **R$ 0,00**. O programa bloqueia ações pagas por padrão.
- A publicação externa depende das APIs oficiais e das regras de cada plataforma; o Marketron
  monta o pacote e deixa a confirmação para você.
- Números de simulação não são promessa de resultado comercial.
- A produção sem IA é limitada aos modelos, regras e materiais cadastrados — e é isso que a torna
  previsível e auditável.

## Licença

MIT — veja [LICENSE](LICENSE). Autor: Douglas Corrêa Cavasso.
