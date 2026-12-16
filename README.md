<p align="center">
  <img src="identidade_visual/logo.png" width="120" alt="Marketron">
</p>

<h1 align="center">MARKETRON</h1>
<p align="center"><strong>Sua marca em movimento</strong><br>
Marketing automatizado por múltiplos motores — o auxiliar de marketing do Assistente de Vendas.</p>

---

O Marketron não cadastra produto: quem faz isso é o **Assistente de Vendas (VA)**, que guarda a
base, o estoque, os clientes e os links das lojas. O Marketron pega esse catálogo, monta o anúncio
do produto em cada formato que a plataforma pede (feed, carrossel, story, banner e foto de loja),
escreve o texto, monta o vídeo vertical, gera a página do produto e deixa o pacote pronto para
publicar. Quem publica é o **CMP**; quem atende é o **CCS**; as buscas são do **MRC** e do
**Pesquisador**; a conferência das publicações e dos concorrentes é do **Ocrota**; imagem, vídeo e
áudio saem do **Imagine**, do **VID&A** e do **ORFEU** quando disponíveis e compatíveis com a política de operação.

Tudo local, sem IA, sem API paga e sem assinatura: os motores usam regras, estatística, modelos
combinatórios de texto, composição gráfica com Pillow e montagem de vídeo com FFmpeg.

## Capturas

| Catálogo | Anúncio |
| --- | --- |
| ![Catálogo](documentos/capturas/catalogo.png) | ![Anúncio](documentos/capturas/anuncio.png) |

![Ficha do produto](documentos/capturas/ficha.png)

## Coletar, pré-visualizar e aprender

- **Coleta do anúncio**: cole o link do produto no seu site, na Shopee ou no Mercado Livre; o
  Marketron lê a página, resume o anúncio e baixa a primeira foto para usar na propaganda.
- **Prévia por plataforma**: escolha Instagram, Facebook, TikTok, **Kwai**, YouTube (horizontal),
  Shopee, Mercado Livre e as demais e veja como o post fica em cada moldura antes de enviar.
- **Aprovação**: "Gostei, pode enviar" coloca a peça na fila dos canais escolhidos; "Pedir ajuste"
  registra o que mudar.
- **Aprendizado**: as decisões viram preferências (formato e plataforma) que o Redator e o
  laboratório usam nas próximas peças — aprendizado estatístico local, sem IA generativa.

## O que você ganha

- **Catálogo no padrão do Assistente de Vendas** — carrossel com foto, preço, oferta, estoque e
  site; ficha com fotos, código, marca, preço de oferta e link de compra. O catálogo vem do VA por
  leitura do `va.sqlite`; nada é escrito no banco dele.
- **Anúncio em todos os formatos** — 1080×1080, 1080×1350, 1080×1920, 1920×1080, 1200×628 e
  1200×1200, sempre com a foto real, o preço, o selo de desconto e a chamada para comprar.
- **Vídeo e página** — vídeo vertical com os cartões do anúncio e página do produto com botão de
  compra, prontas para o CMP ou para postar à mão.
- **Rotina de divulgação** — calendário semanal com horários escolhidos pelo desempenho real de
  cada plataforma, respeitando limites e sem publicar duas vezes a mesma peça.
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
| M05 Designer | Anúncio do produto por formato, sobre a foto real (Pillow). |
| M06 Videomaker | Cartões do anúncio em vídeo vertical MP4 (FFmpeg). |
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
| M20 Vitrine | Página de cada produto, com foto, preço e botão de compra. |
| M21 Orquestrador | Pipeline que coordena os demais motores. |

## Como rodar

**Windows, sem instalar nada:** execute `Marketron.exe` (na raiz do projeto ou pelo atalho
*Marketron* na área de trabalho). Ele abre em janela própria, com o ícone do programa na barra
de tarefas, e guarda banco e materiais ao lado do executável.

Para regerar o executável: `python ferramentas\gerar_executavel.py` (PyInstaller embute o ícone e a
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

## Ecossistema de especialistas — revisão 16/12/2026
Quatro programas independentes possuem fundação V0.1: Pesquisador de Marketing, Criador de Conteúdo de Marketing, Publicador de Marketing e Analista de Marketing. FOTON Studio é um editor transversal opcional, com grafo adaptativo interno de efeitos. A configuração apenas detecta caminhos de instalação/repositório; não comprova comunicação funcional. O Marketron conserva os 21 motores. [Desenho atualizado](https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/tree/main/planejamento/Marketron).
