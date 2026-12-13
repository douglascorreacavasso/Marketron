"""M18 — Fiscal: gastos, receitas e retorno, com teto mensal."""
from __future__ import annotations

from datetime import date

from ..core import db
from ..core.guarda import Guarda
from ..core.util import media, reais
from .base import Motor


class Fiscal(Motor):
    identificador = "M18"
    nome = "Fiscal"
    responsabilidade = "Controle de gastos, receitas e retorno financeiro."
    categoria = "financeiro"

    def executar(self, contexto: dict | None = None) -> dict:
        mes = date.today().strftime("%Y-%m")
        despesas = db.consultar(
            "SELECT * FROM despesas WHERE tipo = 'despesa' AND substr(data, 1, 7) = ?", (mes,)
        )
        receitas = db.consultar(
            "SELECT * FROM despesas WHERE tipo = 'receita' AND substr(data, 1, 7) = ?", (mes,)
        )
        total_despesa = sum(float(d["valor"] or 0) for d in despesas)
        total_receita = sum(float(r["valor"] or 0) for r in receitas)
        por_categoria: dict[str, float] = {}
        for despesa in despesas:
            categoria = despesa["categoria"] or "outros"
            por_categoria[categoria] = por_categoria.get(categoria, 0.0) + float(despesa["valor"] or 0)

        orcamento = Guarda.orcamento_mensal()
        teto_info = (
            f"teto de {reais(orcamento)} com {reais(max(orcamento - total_despesa, 0))} livres"
            if orcamento > 0 else "modo gratuito: nenhum gasto previsto"
        )
        retorno = (total_receita - total_despesa)
        conversoes = float(db.escalar("SELECT COALESCE(SUM(conversoes), 0) FROM metricas WHERE substr(data,1,7) = ?", (mes,)))
        custo_por_conversao = (total_despesa / conversoes) if conversoes else 0.0

        resumo = (
            f"{mes}: {reais(total_despesa)} em despesas e {reais(total_receita)} em receitas; "
            f"{teto_info}."
        )
        return {
            "resumo": resumo,
            "mes": mes,
            "despesas": round(total_despesa, 2),
            "receitas": round(total_receita, 2),
            "saldo": round(retorno, 2),
            "por_categoria": por_categoria,
            "media_despesa": round(media([float(d["valor"] or 0) for d in despesas]), 2),
            "custo_por_conversao": round(custo_por_conversao, 2),
            "orcamento_definido": orcamento,
        }
