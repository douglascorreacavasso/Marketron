"""M04 — Redator: os textos do anúncio, por modelos combinatórios, sem IA.

Cada texto é montado a partir de bancos de frases de venda e dos campos reais
da ficha do produto (nome, descrição, preço, oferta, site). A semente é
determinística e um verificador de similaridade impede dois anúncios iguais.
"""
from __future__ import annotations

import json
import math
import random
from pathlib import Path

from ..core import aprovacao as aprendizado
from ..core import db
from ..core import cain24_drafts
from ..core.util import similaridade, slug
from .base import Motor

FRASES_PADRAO = {
    "aberturas": [
        "Procurando {tarefa} com preço que cabe no bolso?",
        "Esse é o tipo de {tarefa} que some do estoque rápido.",
        "Chegou o {produto}, e ele resolve o que você precisa.",
        "Separamos uma novidade para quem gosta de {tarefa}.",
        "Olha o que chegou para quem curte {tarefa}.",
    ],
    "beneficios": [
        "chega rápido",
        "tem garantia de troca",
        "vem com nota",
        "sai mais barato que na loja física",
        "tem estoque pronto para envio",
        "acompanha o rastreio",
    ],
    "provas": [
        "avaliações reais na loja",
        "embalagem reforçada para o transporte",
        "troca garantida se vier com defeito",
        "envio no mesmo dia útil",
        "nota fiscal em todos os pedidos",
    ],
    "chamadas": [
        "Compre o {produto} pelo link da loja.",
        "Aproveite enquanto tem estoque.",
        "Clique no link e garanta o seu.",
        "Chama no WhatsApp que eu te ajudo a escolher.",
        "Salve este post para não perder a oferta.",
    ],
    "hashtags": ["#oferta", "#achadinhos", "#compreaqui", "#novidade", "#promocao"],
}

ESTRUTURAS = {
    "post": "{abertura}\n\n{corpo}\n\n{preco}\n{chamada}\n\n{hashtags}",
    "legenda": "{abertura} {corpo_curto}\n{preco}\n{chamada}\n{hashtags}",
    "carrossel": "{abertura}\n\n{corpo}\n\n{chamada}",
    "email": "Assunto: {assunto}\n\nOlá, {nome}!\n\n{abertura}\n\n{corpo}\n\n{preco}\n{chamada}",
    "artigo": "{titulo}\n\n{abertura}\n\n{corpo}\n\n{chamada}",
    "story": "{abertura}\n{corpo_curto}\n{preco}\n{chamada}",
    "newsletter": "Novidades do mês\n\n{corpo}\n\n{preco}\n{chamada}",
}


def _carregar_frases() -> dict:
    caminho = db.config.DIR_BIBLIOTECA / "textos" / "frases.json"
    if caminho.exists():
        try:
            return json.loads(caminho.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return FRASES_PADRAO


class Redator(Motor):
    identificador = "M04"
    nome = "Redator"
    responsabilidade = "Criação de textos por modelos combinatórios."
    categoria = "conteudo"

    def _gerar(self, produto: dict, tipo: str, variacao: int) -> dict:
        # Modelos antigos incluem garantias e promessas não verificadas.
        # Só os dados fornecidos na ficha sustentam afirmações comerciais.
        publico = "cliente"
        tarefa = (produto.get("categoria") or "esse produto").lower()
        semente = variacao * 37 + int(produto.get("id") or 1) * 101
        aleatorio = random.Random(semente)

        preco = float(produto.get("preco") or 0)
        promo = float(produto.get("preco_promocional") or 0)
        preco = preco if math.isfinite(preco) and preco > 0 else 0
        promo = promo if math.isfinite(promo) and promo > 0 else 0
        if promo > 0 and preco > promo:
            preco_texto = (f"De R$ {preco:,.2f} por R$ {promo:,.2f}")
            preco_texto = preco_texto.replace(",", "X").replace(".", ",").replace("X", ".")
        elif preco > 0:
            preco_texto = "Por R$ " + f"{preco:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        else:
            preco_texto = "Consulte o preço na loja."

        nome = produto["nome"]
        abertura = aleatorio.choice([
            f"Conheça {nome}.", f"Confira os detalhes de {nome}.",
            f"Descubra {nome}.", f"Veja {nome} mais de perto.",
            f"Em destaque: {nome}.",
        ])
        descricao = (produto.get("descricao") or "").strip()
        corpo = descricao or f"Consulte a ficha de {nome} para mais informações."
        if produto.get("marca"):
            corpo += f"\nMarca: {produto['marca']}."
        chamada = aleatorio.choice([
            "Confira os detalhes.", "Conheça as características do produto.",
            "Veja as informações de compra.", "Saiba mais sobre o produto.",
        ])
        if produto.get("link_compra"):
            chamada += f" Link: {produto['link_compra']}"
        termos = [t for t in "".join(c if c.isalnum() else " " for c in tarefa).split()
                  if len(t) > 2][:3]
        hashtags = " ".join("#" + t for t in dict.fromkeys(termos))
        titulo = f"{nome} — {aleatorio.choice(['conheça o produto', 'detalhes', 'em destaque', 'saiba mais'])}"

        texto_final = ESTRUTURAS.get(tipo, ESTRUTURAS["post"]).format(
            abertura=abertura,
            corpo=corpo,
            corpo_curto=corpo.split(". ")[0] + ".",
            chamada=chamada,
            hashtags=hashtags,
            assunto=titulo,
            nome=publico,
            titulo=titulo,
            preco=preco_texto,
        )
        return {"titulo": titulo, "corpo": texto_final}

    def executar(self, contexto: dict | None = None) -> dict:
        contexto = contexto or {}
        produto_id = contexto.get("produto_id")
        produto = db.um("SELECT * FROM produtos WHERE id = ?", (produto_id,)) if produto_id else db.um(
            "SELECT * FROM produtos ORDER BY id LIMIT 1"
        )
        if produto is None:
            return {"resumo": "Cadastre um produto antes de redigir."}

        tipos = contexto.get("tipos") or ["legenda", "post", "story", "email"]
        quantidade = int(contexto.get("quantidade") or 1)
        anteriores = [linha["corpo"] or "" for linha in db.consultar(
            "SELECT corpo FROM conteudos ORDER BY id DESC LIMIT 40"
        )]
        criados, bloqueados = [], []
        for tipo in tipos:
            for variacao in range(quantidade):
                material = self._gerar(produto, tipo, variacao)
                tentativas = 0
                while tentativas < 5 and any(
                    similaridade(material["corpo"], antigo) >= 0.8 for antigo in anteriores
                ):
                    variacao += 10
                    material = self._gerar(produto, tipo, variacao)
                    tentativas += 1
                if any(similaridade(material["corpo"], antigo) >= 0.8 for antigo in anteriores):
                    # Only if the normal generator exhausted its candidates; independent CAIN.
                    material = cain24_drafts.propor(produto, tipo, anteriores)
                    if material is None:
                        bloqueados.append(tipo)
                        continue
                identificador = db.inserir(
                    "INSERT INTO conteudos (campanha_id, produto_id, tipo, formato, titulo, corpo,"
                    " canal, status, criado_em) VALUES (?, ?, ?, ?, ?, ?, ?, 'rascunho', ?)",
                    (contexto.get("campanha_id"), produto["id"], tipo, tipo, material["titulo"],
                     material["corpo"], (contexto.get("canais") or [None])[0], db.agora()),
                )
                anteriores.append(material["corpo"])
                pasta = db.config.DIR_SAIDAS / "conteudos"
                pasta.mkdir(parents=True, exist_ok=True)
                arquivo = pasta / f"{identificador:04d}_{slug(material['titulo'])}.txt"
                arquivo.write_text(material["corpo"], encoding="utf-8")
                db.atualizar("UPDATE conteudos SET arquivo = ? WHERE id = ?", (str(arquivo), identificador))
                item = {"id": identificador, "tipo": tipo, "titulo": material["titulo"]}
                if "cain24" in material:
                    item["cain24"] = {k: material["cain24"][k] for k in ("engine","style","max_similarity","used","proof")}
                    item["cain24"]["graph_recorded"] = cain24_drafts.registrar(material, identificador)
                criados.append(item)

        resumo = f"{len(criados)} textos criados para {produto['nome']}"
        if bloqueados:
            resumo += f"; {len(bloqueados)} bloqueados por repetição"
        return {"resumo": resumo, "conteudos": criados, "bloqueados": bloqueados}
