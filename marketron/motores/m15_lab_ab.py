"""M15 — Laboratório A/B: comparação com teste estatístico de proporções."""
from __future__ import annotations

import json

from ..core import db
from ..core.util import teste_ab
from .base import Motor


class LaboratorioAB(Motor):
    identificador = "M15"
    nome = "Laboratório A/B"
    responsabilidade = "Comparação de diferentes anúncios e estratégias."
    categoria = "otimizacao"

    def executar(self, contexto: dict | None = None) -> dict:
        experimento_id = contexto.get("experimento_id")
        if experimento_id:
            experimentos = db.consultar("SELECT * FROM experimentos WHERE id = ?", (experimento_id,))
        else:
            experimentos = db.consultar("SELECT * FROM experimentos ORDER BY id DESC LIMIT 5")
        if not experimentos:
            return {"resumo": "Nenhum experimento cadastrado."}

        analises = []
        for experimento in experimentos:
            try:
                variantes = json.loads(experimento["variantes"] or "[]")
            except json.JSONDecodeError:
                continue
            if len(variantes) < 2:
                continue
            base = variantes[0]
            comparacoes = []
            for variante in variantes[1:]:
                resultado = teste_ab(
                    int(base.get("exposicao", 0)), int(base.get("cliques", 0)),
                    int(variante.get("exposicao", 0)), int(variante.get("cliques", 0)),
                )
                comparacoes.append({
                    "variante": variante.get("nome"),
                    "contra": base.get("nome"),
                    "diferenca_pp": round(resultado["diferenca"] * 100, 2),
                    "p_valor": round(resultado["p"], 4),
                    "significante": resultado["p"] < 0.05,
                })
            vencedora = max(
                variantes,
                key=lambda v: (v.get("cliques", 0) / v.get("exposicao", 1)) if v.get("exposicao") else 0,
            )
            concluiu = any(c["significante"] for c in comparacoes)
            leitura = (
                f"{vencedora.get('nome')} lidera com "
                f"{vencedora.get('cliques', 0) / max(vencedora.get('exposicao', 1), 1) * 100:.2f}% de CTR"
                + (" e a diferença é estatisticamente significante." if concluiu
                   else "; amostra ainda pequena para decidir.")
            )
            db.atualizar(
                "UPDATE experimentos SET resultado = ?, status = ? WHERE id = ?",
                (json.dumps({"vencedora": vencedora.get("nome"), "comparacoes": comparacoes,
                             "leitura": leitura}, ensure_ascii=False),
                 "concluido" if concluiu else "em_andamento", experimento["id"]),
            )
            analises.append({
                "experimento": experimento["nome"],
                "vencedora": vencedora.get("nome"),
                "comparacoes": comparacoes,
                "leitura": leitura,
            })

        resumo = analises[0]["leitura"] if analises else "Experimentos sem dados suficientes."
        return {"resumo": resumo, "analises": analises}
