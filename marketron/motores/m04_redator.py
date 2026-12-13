"""M04 — Redator: textos por modelos combinatórios, sem IA.

Cada texto é montado a partir de bancos de frases e de uma estrutura por
formato. A semente é determinística (id do produto + variação), para que o
mesmo pedido gere o mesmo texto, e um verificador de similaridade impede que
dois materiais saiam praticamente iguais.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

from ..core import db
from ..core.util import similaridade, slug
from .base import Motor

FRASES_PADRAO = {
    "aberturas": [
        "Você já perdeu tempo com {tarefa}?",
        "Existe um jeito mais simples de {tarefa}.",
        "Se {publico} pudesse economizar uma hora por dia, o que faria com ela?",
        "Nem todo programa precisa de internet para resolver o problema.",
        "O {produto} nasceu de uma pergunta simples: por que isso ainda é difícil?",
    ],
    "beneficios": [
        "funciona offline",
        "roda no seu computador, sem assinatura",
        "guarda seus dados só com você",
        "faz o trabalho repetitivo em segundos",
        "não depende de inteligência artificial nem de nuvem",
    ],
    "provas": [
        "feito para {publico}",
        "testado em uso real",
        "documentação em português",
        "atualizações publicadas no GitHub",
    ],
    "chamadas": [
        "Conheça o {produto} e comece hoje.",
        "Baixe o {produto} e teste na sua máquina.",
        "Veja o passo a passo completo no site.",
        "Comente o que você faria diferente.",
        "Salve este conteúdo para não perder.",
    ],
    "hashtags": ["#softwarelivre", "#produtividade", "#feitoNoBrasil", "#opensource", "#semIA"],
}

ESTRUTURAS = {
    "post": "{abertura}\n\n{corpo}\n\n{chamada}\n\n{hashtags}",
    "carrossel": "{abertura}\n\n{corpo}\n\n{chamada}",
    "email": "Assunto: {assunto}\n\nOlá, {nome}!\n\n{abertura}\n\n{corpo}\n\n{chamada}",
    "artigo": "{titulo}\n\n{abertura}\n\n{corpo}\n\n{chamada}",
    "story": "{abertura}\n{corpo_curto}\n{chamada}",
    "newsletter": "Novidades do mês\n\n{corpo}\n\n{chamada}",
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
        frases = _carregar_frases()
        publico = (produto.get("publico") or "seu público").lower()
        tarefa = (produto.get("categoria") or "essa tarefa").lower()
        semente = variacao * 37 + int(produto.get("id") or 1) * 101
        aleatorio = random.Random(semente)

        abertura = aleatorio.choice(frases["aberturas"]).format(
            tarefa=tarefa, publico=publico, produto=produto["nome"]
        )
        beneficios = aleatorio.sample(frases["beneficios"], k=min(3, len(frases["beneficios"])))
        corpo = (
            f"O {produto['nome']} {produto.get('descricao', '').rstrip('.').lower()} "
            f"Ele {', '.join(beneficios[:-1])} e {beneficios[-1]}."
        )
        chamada = aleatorio.choice(frases["chamadas"]).format(produto=produto["nome"])
        hashtags = " ".join(aleatorio.sample(frases["hashtags"], k=3))
        titulo = f"{produto['nome']}: {aleatorio.choice(['o jeito simples', 'menos cliques', 'sem nuvem', 'direto ao ponto'])}"

        texto = ESTRUTURAS.get(tipo, ESTRUTURAS["post"]).format(
            abertura=abertura,
            corpo=corpo,
            corpo_curto=corpo.split(". ")[0] + ".",
            chamada=chamada,
            hashtags=hashtags,
            assunto=titulo,
            nome=produto.get("publico") or "tudo bem",
            titulo=titulo,
        )
        return {"titulo": titulo, "corpo": texto}

    def executar(self, contexto: dict | None = None) -> dict:
        produto_id = contexto.get("produto_id")
        produto = db.um("SELECT * FROM produtos WHERE id = ?", (produto_id,)) if produto_id else db.um(
            "SELECT * FROM produtos ORDER BY id LIMIT 1"
        )
        if produto is None:
            return {"resumo": "Cadastre um produto antes de redigir."}

        tipos = contexto.get("tipos") or ["post", "carrossel", "email", "artigo", "story"]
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
                if tentativas == 5:
                    bloqueados.append(tipo)
                    continue
                identificador = db.inserir(
                    "INSERT INTO conteudos (campanha_id, produto_id, tipo, titulo, corpo, canal, status, criado_em)"
                    " VALUES (?, ?, ?, ?, ?, ?, 'rascunho', ?)",
                    (contexto.get("campanha_id"), produto["id"], tipo, material["titulo"],
                     material["corpo"], None, db.agora()),
                )
                anteriores.append(material["corpo"])
                pasta = db.config.DIR_SAIDAS / "conteudos"
                pasta.mkdir(parents=True, exist_ok=True)
                arquivo = pasta / f"{identificador:04d}_{slug(material['titulo'])}.txt"
                arquivo.write_text(material["corpo"], encoding="utf-8")
                db.atualizar("UPDATE conteudos SET arquivo = ? WHERE id = ?", (str(arquivo), identificador))
                criados.append({"id": identificador, "tipo": tipo, "titulo": material["titulo"]})

        resumo = f"{len(criados)} textos criados para {produto['nome']}"
        if bloqueados:
            resumo += f"; {len(bloqueados)} bloqueados por repetição"
        return {"resumo": resumo, "conteudos": criados, "bloqueados": bloqueados}
