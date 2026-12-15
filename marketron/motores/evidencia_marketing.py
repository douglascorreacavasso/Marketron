"""Indicadores recentes de marketing: amostra e origem explícitas."""
from __future__ import annotations

import math
from datetime import date, timedelta
from ..core import db

MIN_ALCANCE = 500
MIN_DIAS = 3
JANELA = 30


def metricas_recentes(campanha_id=None, produto_id=None, hoje=None):
    hoje = hoje or date.today()
    inicio = hoje - timedelta(days=JANELA - 1)
    filtros = ["m.data >= ?", "m.data <= ?", "m.alcance >= 0", "m.cliques >= 0"]
    args = [inicio.isoformat(), hoje.isoformat()]
    if campanha_id is not None:
        filtros.append("c.campanha_id = ?")
        args.append(campanha_id)
    elif produto_id is not None:
        filtros.append("c.produto_id = ?")
        args.append(produto_id)
    linhas = db.consultar(
        "SELECT m.canal, SUM(m.alcance) AS alcance, SUM(m.cliques) AS cliques, "
        "COUNT(DISTINCT m.data) AS dias FROM metricas m LEFT JOIN conteudos c ON c.id=m.conteudo_id "
        "WHERE " + " AND ".join(filtros) + " GROUP BY m.canal", args)
    return [avaliar_amostra(linha) for linha in linhas]


def avaliar_amostra(linha):
    alcance = float(linha.get("alcance") or 0)
    cliques = float(linha.get("cliques") or 0)
    dias = int(linha.get("dias") or 0)
    valido = math.isfinite(alcance) and math.isfinite(cliques) and alcance > 0 and cliques >= 0
    suficiente = valido and alcance >= MIN_ALCANCE and dias >= MIN_DIAS
    return {"canal": linha["canal"], "alcance": alcance if valido else 0,
            "cliques": cliques if valido else 0, "dias": dias,
            "ctr": cliques / alcance * 100 if valido else None,
            "amostra_suficiente": suficiente}
