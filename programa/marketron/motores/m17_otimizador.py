"""M17 — Recomendações de desempenho sem alterações globais de agenda."""
from __future__ import annotations

from contextlib import closing
from datetime import datetime
from ..core import db
from ..core.util import mediana
from .base import Motor
from .evidencia_marketing import metricas_recentes


def recomendar(dados):
    elegiveis = [d for d in dados if d["amostra_suficiente"]]
    central = mediana([d["ctr"] for d in elegiveis]) if len(elegiveis) >= 2 else None
    decisoes = []
    for original in dados:
        d = dict(original)
        if not d["amostra_suficiente"]:
            d["acao"] = "coletar mais dados"
        elif central is None or central <= 0:
            d["acao"] = "sem referência suficiente"
        elif d["ctr"] < central * .6:
            d["acao"] = "reduzir frequência e testar novo formato"
        elif d["ctr"] > central * 1.3:
            d["acao"] = "priorizar: testar espaço extra na agenda"
        else:
            d["acao"] = "manter"
        decisoes.append(d)
    return central, decisoes


class Otimizador(Motor):
    identificador = "M17"
    nome = "Otimizador"
    responsabilidade = "Recomenda ajustes com evidência recente; aplicação restrita à campanha."
    categoria = "otimizacao"

    def executar(self, contexto=None):
        contexto = contexto or {}
        campanha_id = contexto.get("campanha_id") or None
        produto_id = contexto.get("produto_id") or None
        aplicar = contexto.get("aplicar_ajustes") is True
        if aplicar and not campanha_id:
            raise ValueError("Informe a campanha para aplicar ajustes na agenda.")
        if campanha_id:
            campanha = db.um("SELECT * FROM campanhas WHERE id=?", (campanha_id,))
            if not campanha or (produto_id and campanha["produto_id"] != produto_id):
                raise ValueError("Campanha inexistente ou incompatível com o produto.")
        dados = metricas_recentes(campanha_id, produto_id)
        central, decisoes = recomendar(dados)
        alterados = 0
        if aplicar:
            with closing(db.conectar()) as con, con:
                con.execute("BEGIN IMMEDIATE")
                for item in decisoes:
                    if item["acao"].startswith("reduzir"):
                        cursor = con.execute(
                            "UPDATE agenda SET status='revisar' WHERE campanha_id=? AND canal=? "
                            "AND status='planejado' AND quando>=?",
                            (campanha_id, item["canal"], datetime.now().isoformat()))
                        alterados += cursor.rowcount
        return {"resumo": f"{len(decisoes)} canais analisados; {alterados} itens futuros marcados para revisão. "
                          + ("Aplicação restrita à campanha." if aplicar else "Somente recomendações."),
                "linha_central_ctr": round(central, 2) if central is not None else None,
                "decisoes": decisoes, "agenda_em_revisao": alterados, "campanha_id": campanha_id,
                "somente_recomendacoes": not aplicar, "janela_dias": 30}
