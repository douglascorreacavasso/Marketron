"""M02 — Comparação local de referências comerciais explicitamente selecionadas."""
from __future__ import annotations

import math
from statistics import median
from ..core import db
from .base import Motor


def preco_conhecido(valor):
    try:
        p = float(valor)
        return p if math.isfinite(p) and p > 0 else None
    except (TypeError, ValueError, OverflowError):
        return None


def comparar(produto, referencias):
    preco = preco_conhecido(produto.get("preco"))
    validas = [dict(c, preco_ref=preco_conhecido(c.get("preco_ref"))) for c in referencias]
    precos = [c["preco_ref"] for c in validas if c["preco_ref"] is not None]
    centro = median(precos) if precos else None
    diferenca = (preco - centro) / centro * 100 if preco is not None and centro is not None else None
    posicao = ("sem comparação" if diferenca is None else
               "abaixo das referências" if diferenca < -0.01 else
               "acima das referências" if diferenca > 0.01 else "equivalente às referências")
    return {"produto": produto["nome"], "produto_id": produto["id"], "preco": preco,
            "posicao": posicao, "diferenca_mediana_pct": round(diferenca, 2) if diferenca is not None else None,
            "referencia_mediana": round(centro, 2) if centro is not None else None,
            "minimo": min(precos) if precos else None, "maximo": max(precos) if precos else None,
            "quantidade_validas": len(precos), "referencias": validas}


class Concorrencia(Motor):
    identificador = "M02"
    nome = "Concorrência"
    responsabilidade = "Compara preços de referências equivalentes selecionadas pelo usuário."
    categoria = "pesquisa"

    def executar(self, contexto: dict | None = None) -> dict:
        contexto = contexto or {}
        concorrentes = db.consultar("SELECT * FROM concorrentes ORDER BY nome, id")
        ids = contexto.get("concorrentes_ids")
        produto_id = contexto.get("produto_id")
        if ids is None:
            return {"resumo": "Selecione um produto e referências equivalentes antes de comparar preços.",
                    "concorrentes": len(concorrentes), "referencias_disponiveis": concorrentes,
                    "comparativo": [], "vantagens": [], "preco_medio_concorrentes": None}
        if (not isinstance(ids, list) or not 1 <= len(ids) <= 100
                or any(type(i) is not int or i <= 0 for i in ids)):
            raise ValueError("Selecione de 1 a 100 referências válidas.")
        if type(produto_id) is not int or produto_id <= 0:
            raise ValueError("Selecione um produto existente.")
        if contexto.get("equivalencia_confirmada") is not True:
            raise ValueError("Confirme equivalência de unidade, moeda e condições comerciais.")
        produto = db.um("SELECT * FROM produtos WHERE id=?", (produto_id,))
        if not produto:
            raise ValueError("Produto não encontrado.")
        por_id = {c["id"]: c for c in concorrentes}
        if any(i not in por_id for i in ids):
            raise ValueError("Referência não encontrada.")
        referencias = [por_id[i] for i in dict.fromkeys(ids)]
        resultado = comparar(produto, referencias)
        precos = [r["preco_ref"] for r in resultado["referencias"] if r["preco_ref"] is not None]
        return {"resumo": f"{produto['nome']}: {resultado['posicao']}; "
                          f"{len(precos)} referências com preço positivo informado.",
                "concorrentes": len(referencias),
                "preco_medio_concorrentes": round(sum(precos)/len(precos), 2) if precos else None,
                "comparativo": [resultado], "vantagens": [],
                "metodo": "mediana das referências selecionadas, não estimativa do mercado",
                "avisos": ["Preço zero ou ausente não significa gratuidade.",
                           "Equivalência confirmada pelo usuário; preços não consultados na internet.",
                           "Datas de observação originais preservadas."]}
