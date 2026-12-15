"""M20 — Vitrine: a página de cada produto, pronta para publicar.

Cada página traz as fotos reais do produto, o preço (com oferta quando existe)
e o botão que leva ao anúncio na loja. O visual é o da loja, não o do
Marketron: quem vê a página vê o produto.
"""
from __future__ import annotations

import json
import shutil
from datetime import date
from pathlib import Path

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
<meta property="og:title" content="{nome}">
<meta property="og:description" content="{descricao}">
<meta property="og:image" content="{foto}">
<link rel="stylesheet" href="estilo.css">
</head>
<body>
<header>
  <a class="marca" href="index.html">{loja}</a>
  <nav><a href="index.html">Produtos</a><a href="#comprar">Comprar</a></nav>
</header>
<main>
  <section class="hero">
    <div class="galeria">
      <img class="principal" src="{foto}" alt="{nome}">
      {miniaturas}
    </div>
    <div class="ficha">
      <p class="selo">{categoria}</p>
      <h1>{nome}</h1>
      <p class="preco">{preco}{preco_antigo}</p>
      <p class="sub">{descricao}</p>
      <p class="estoque">{estoque}</p>
      <a class="botao" id="comprar" href="{link}">Comprar agora</a>
      <p class="seguro">Envio com rastreio · troca garantida · nota fiscal</p>
      <ul class="detalhes">{detalhes}</ul>
    </div>
  </section>
</main>
<footer><p>© {ano} {loja}. Fotos e preços do catálogo do Assistente de Vendas.</p></footer>
</body>
</html>"""

ESTILO = """*{box-sizing:border-box}
body{margin:0;background:%(fundo)s;color:%(texto)s;font-family:Segoe UI,Arial,sans-serif;line-height:1.6}
header{display:flex;justify-content:space-between;align-items:center;padding:20px 6vw;border-bottom:1px solid %(borda)s}
.marca{font-weight:800;letter-spacing:2px;color:%(ciano)s;text-decoration:none;text-transform:uppercase}
nav a{color:%(texto_fraco)s;text-decoration:none;margin-left:24px;font-size:14px}
.hero{display:grid;grid-template-columns:1.1fr 1fr;gap:5vw;padding:6vh 6vw;align-items:start}
.galeria{display:flex;flex-direction:column;gap:10px}
.galeria .principal{width:100%%;border-radius:22px;border:1px solid %(borda)s;background:%(cartao)s}
.miniaturas{display:flex;gap:8px}
.miniaturas img{width:74px;height:74px;object-fit:cover;border-radius:12px;border:1px solid %(borda)s;cursor:pointer}
.selo{color:%(ciano)s;text-transform:uppercase;letter-spacing:2px;font-size:12px;margin:0}
h1{font-size:clamp(28px,4vw,42px);margin:8px 0 12px}
.preco{font-size:34px;font-weight:800;color:%(ciano)s;margin:0}
.preco .antigo{font-size:18px;color:%(texto_fraco)s;text-decoration:line-through;margin-left:12px;font-weight:500}
.sub{font-size:17px;color:%(texto_fraco)s}
.estoque{color:%(alerta)s;font-size:14px}
.botao{display:inline-block;margin-top:10px;padding:16px 34px;border-radius:999px;background:%(azul)s;
color:#fff;text-decoration:none;font-weight:800;font-size:17px}
.seguro{font-size:13px;color:%(texto_fraco)s}
.detalhes{margin-top:18px;padding-left:18px;color:%(texto_fraco)s;font-size:14px}
.grade{display:grid;gap:20px;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));padding:4vh 6vw}
.card{background:%(cartao)s;border:1px solid %(borda)s;border-radius:18px;overflow:hidden;text-decoration:none;color:inherit}
.card img{width:100%%;aspect-ratio:1;object-fit:cover;background:#0a0f22}
.card .txt{padding:14px}
.card b{display:block;font-size:15px}
.card span{color:%(ciano)s;font-weight:700}
footer{padding:32px 6vw;border-top:1px solid %(borda)s;color:%(texto_fraco)s;font-size:13px}
@media (max-width:820px){.hero{grid-template-columns:1fr}}
"""


def _reais(valor: float) -> str:
    return "R$ " + f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _lista(campo) -> list[str]:
    if not campo:
        return []
    if isinstance(campo, list):
        return [str(item) for item in campo]
    try:
        dados = json.loads(str(campo))
        return [str(item) for item in dados] if isinstance(dados, list) else [str(campo)]
    except json.JSONDecodeError:
        return [parte.strip() for parte in str(campo).split(",") if parte.strip()]


class Vitrine(Motor):
    identificador = "M20"
    nome = "Vitrine"
    responsabilidade = "Cria a página de cada produto, com foto, preço e botão de compra."
    categoria = "conteudo"

    def _fotos(self, produto: dict) -> list[str]:
        pasta = config.DIR_SAIDAS / "vitrine" / "fotos"
        pasta.mkdir(parents=True, exist_ok=True)
        copiadas: list[str] = []
        for indice, foto in enumerate(_lista(produto.get("fotos"))):
            origem = config.DIR_FOTOS / foto
            if not origem.is_file():
                continue
            destino = pasta / f"p{produto['id']}_{indice}{origem.suffix.lower() or '.jpg'}"
            if not destino.exists():
                shutil.copy2(origem, destino)
            copiadas.append(f"fotos/{destino.name}")
        return copiadas

    def executar(self, contexto: dict | None = None) -> dict:
        produtos = db.consultar("SELECT * FROM produtos ORDER BY nome")
        if not produtos:
            return {"resumo": "Cadastre um produto para gerar a vitrine."}
        pasta = config.DIR_SAIDAS / "vitrine"
        pasta.mkdir(parents=True, exist_ok=True)
        (pasta / "estilo.css").write_text(ESTILO % config.PALETA, encoding="utf-8")

        paginas, cartoes = [], []
        for produto in produtos:
            fotos = self._fotos(produto)
            principal = fotos[0] if fotos else ""
            miniaturas = "".join(f'<img src="{foto}" alt="{produto["nome"]}">' for foto in fotos[1:5])
            preco = float(produto.get("preco_promocional") or 0) or float(produto.get("preco") or 0)
            preco_antigo = ""
            if float(produto.get("preco_promocional") or 0) > 0 and float(produto.get("preco") or 0) > preco:
                preco_antigo = f'<span class="antigo">{_reais(float(produto["preco"]))}</span>'
            estoque = int(produto.get("estoque") or 0)
            estoque_texto = (f"{estoque} unidades em estoque" if estoque > 3
                             else "Últimas unidades" if estoque > 0 else "Sem estoque no momento")
            detalhes = []
            if produto.get("marca"):
                detalhes.append(f"Marca: {produto['marca']}")
            if produto.get("sku"):
                detalhes.append(f"Código: {produto['sku']}")
            if produto.get("sites"):
                detalhes.append(f"Também anunciado em: {produto['sites']}")
            if produto.get("descricao"):
                for frase in [p.strip() for p in str(produto["descricao"]).split(".") if p.strip()][:4]:
                    detalhes.append(frase.capitalize())
            html = BASE.format(
                titulo=f"{produto['nome']} — {produto.get('marca') or 'loja'}",
                descricao=(produto.get("descricao") or "")[:155].replace('"', ""),
                nome=produto["nome"],
                categoria=produto.get("categoria") or "Produto",
                loja=(produto.get("marca") or "Loja").upper(),
                foto=principal or "fotos/sem-foto.svg",
                miniaturas=miniaturas,
                preco=_reais(preco) if preco > 0 else "Consulte",
                preco_antigo=preco_antigo,
                estoque=estoque_texto,
                link=produto.get("link_compra") or "#comprar",
                detalhes="".join(f"<li>{item}</li>" for item in detalhes),
                ano=date.today().year,
            )
            nome_arquivo = f"{slug(produto['nome'])}.html"
            (pasta / nome_arquivo).write_text(html, encoding="utf-8")
            paginas.append(nome_arquivo)
            cartoes.append(
                f'<a class="card" href="{nome_arquivo}">'
                f'<img src="{principal or "fotos/sem-foto.svg"}" alt="{produto["nome"]}">'
                f'<div class="txt"><b>{produto["nome"]}</b>'
                f'<span>{_reais(preco) if preco > 0 else "Consulte"}</span></div></a>'
            )

        sem_foto = pasta / "fotos" / "sem-foto.svg"
        if not sem_foto.exists():
            sem_foto.write_text(
                '<svg xmlns="http://www.w3.org/2000/svg" width="600" height="600">'
                f'<rect width="600" height="600" fill="{config.PALETA["cartao"]}"/>'
                '<text x="300" y="306" font-family="Arial" font-size="26" fill="#93A3CC" '
                'text-anchor="middle">sem foto</text></svg>', encoding="utf-8")

        indice = f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Produtos — {config.APP_NOME}</title>
<link rel="stylesheet" href="estilo.css"></head>
<body><header><a class="marca" href="index.html">Produtos</a>
<nav><a href="#produtos">Todos</a></nav></header>
<h1 style="padding:4vh 6vw 0;margin:0">Nossos produtos</h1>
<section id="produtos" class="grade">{''.join(cartoes)}</section>
<footer><p>Catálogo gerado pelo {config.APP_NOME} a partir do Assistente de Vendas.</p></footer>
</body></html>"""
        (pasta / "index.html").write_text(indice, encoding="utf-8")
        return {"resumo": f"{len(paginas)} páginas de produto e o catálogo gerados em {pasta}.",
                "paginas": paginas, "pasta": str(pasta)}
