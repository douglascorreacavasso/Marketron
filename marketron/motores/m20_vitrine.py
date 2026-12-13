"""M20 — Vitrine: páginas de divulgação dos produtos, prontas para publicar."""
from __future__ import annotations

from datetime import date

from .. import config
from ..core import db
from ..core.util import slug
from .base import Motor

BASE = """<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titulo}</title>
<meta name="description" content="{descricao}">
<link rel="stylesheet" href="estilo.css">
</head>
<body>
<header>
  <a class="marca" href="index.html">MARKETRON</a>
  <nav><a href="index.html">Produtos</a><a href="#contato">Contato</a></nav>
</header>
<main>
  <section class="hero">
    <p class="selo">{categoria}</p>
    <h1>{nome}</h1>
    <p class="sub">{descricao}</p>
    <p class="publico">Para {publico}</p>
    <a class="botao" href="{url}">Conhecer o {nome}</a>
  </section>
  <section class="blocos">
    <article><h2>O que resolve</h2><p>{problema}</p></article>
    <article><h2>Como funciona</h2><p>{como}</p></article>
    <article><h2>Por que confiar</h2><p>{confianca}</p></article>
  </section>
  <section id="contato" class="contato">
    <h2>Quer testar?</h2>
    <p>Escreva para contato@exemplo.com.br e conte o que você precisa.</p>
  </section>
</main>
<footer><p>© {ano} {autor}. Software local, sem assinatura.</p></footer>
</body>
</html>"""

ESTILO = """*{box-sizing:border-box}body{margin:0;background:%(fundo)s;color:%(texto)s;
font-family:Segoe UI,Arial,sans-serif;line-height:1.6}
header{display:flex;justify-content:space-between;align-items:center;padding:24px 6vw;
border-bottom:1px solid %(borda)s}
.marca{font-weight:800;letter-spacing:3px;color:%(ciano)s;text-decoration:none}
nav a{color:%(texto_fraco)s;text-decoration:none;margin-left:24px;font-size:14px}
.hero{padding:10vh 6vw 8vh;background:radial-gradient(60%% 60%% at 80%% 10%%,%(violeta)s33,transparent),
radial-gradient(50%% 50%% at 10%% 90%%,%(azul)s33,transparent)}
.selo{color:%(ciano)s;text-transform:uppercase;letter-spacing:2px;font-size:12px}
h1{font-size:clamp(38px,6vw,68px);margin:8px 0 16px}
.sub{font-size:20px;color:%(texto_fraco)s;max-width:640px}
.publico{color:%(violeta)s;font-size:14px}
.botao{display:inline-block;margin-top:24px;padding:14px 28px;border-radius:999px;
background:%(azul)s;color:#fff;text-decoration:none;font-weight:700}
.blocos{display:grid;gap:20px;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));padding:6vh 6vw}
.blocos article{background:%(cartao)s;border:1px solid %(borda)s;border-radius:18px;padding:24px}
h2{font-size:18px;color:%(ciano)s;margin-top:0}
.contato{padding:8vh 6vw;text-align:center}
footer{padding:32px 6vw;border-top:1px solid %(borda)s;color:%(texto_fraco)s;font-size:13px}
"""


class Vitrine(Motor):
    identificador = "M20"
    nome = "Vitrine"
    responsabilidade = "Criação de páginas de divulgação dos produtos."
    categoria = "conteudo"

    def executar(self, contexto: dict | None = None) -> dict:
        produtos = db.consultar("SELECT * FROM produtos ORDER BY nome")
        if not produtos:
            return {"resumo": "Cadastre um produto para gerar a vitrine."}
        pasta = db.config.DIR_SAIDAS / "vitrine"
        pasta.mkdir(parents=True, exist_ok=True)
        (pasta / "estilo.css").write_text(ESTILO % config.PALETA, encoding="utf-8")

        paginas = []
        for produto in produtos:
            nome_arquivo = f"{slug(produto['nome'])}.html"
            html = BASE.format(
                titulo=f"{produto['nome']} — {config.APP_NOME}",
                descricao=(produto["descricao"] or "")[:155],
                categoria=produto["categoria"] or "Software",
                nome=produto["nome"],
                publico=produto["publico"] or "quem faz no computador",
                url=produto["url"] or "#contato",
                problema=produto["descricao"] or "Menos retrabalho no dia a dia.",
                como="Programa local, aberto e sem dependência de nuvem.",
                confianca="Documentação em português e atualizações no GitHub.",
                ano=date.today().year,
                autor="Douglas Corrêa Cavasso",
            )
            (pasta / nome_arquivo).write_text(html, encoding="utf-8")
            paginas.append(nome_arquivo)

        cartoes = "".join(
            f'<article class="bloco"><h2>{p["nome"]}</h2><p>{p["descricao"] or ""}</p>'
            f'<a class="botao" href="{slug(p["nome"])}.html">Ver página</a></article>'
            for p in produtos
        )
        indice = BASE.format(
            titulo=f"{config.APP_NOME} — {config.APP_SLOGAN}",
            descricao=config.APP_DESCRICAO,
            categoria="Estúdio de marketing",
            nome=config.APP_NOME,
            publico="pequenos negócios e criadores independentes",
            url="#produtos",
            problema="Automatiza a divulgação sem IA e sem assinatura.",
            como="22 motores locais com banco único e regras editáveis.",
            confianca=f"{len(produtos)} produtos publicados e documentação completa.",
            ano=date.today().year,
            autor="Douglas Corrêa Cavasso",
        ).replace("</main>", f'<section id="produtos" class="blocos">{cartoes}</section></main>')
        (pasta / "index.html").write_text(indice, encoding="utf-8")

        return {"resumo": f"{len(paginas)} páginas de produto e a portada geradas em {pasta}.",
                "paginas": paginas, "pasta": str(pasta)}
