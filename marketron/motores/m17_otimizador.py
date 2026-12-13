"""M17 — Otimizador: correção de campanhas com base em desempenho real."""
from __future__ import annotations

from ..core import db
from ..core.util import mediana
from .base import Motor


class Otimizador(Motor):
    identificador = "M17"
    nome = "Otimizador"
    responsabilidade = "Correção automática de campanhas pouco eficientes."
    categoria = "otimizacao"

    def executar(self, contexto: dict | None = None) -> dict:
        canais = db.consultar(
            "SELECT canal, SUM(alcance) AS alcance, SUM(cliques) AS cliques "
            "FROM metricas GROUP BY canal"
        )
        dados = []
        for canal in canais:
            alcance = float(canal["alcance"] or 0)
            dados.append({
                "canal": canal["canal"],
                "ctr": (float(canal["cliques"] or 0) / alcance * 100) if alcance else 0.0,
            })
        if not dados:
            return {"resumo": "Sem dados de desempenho para otimizar."}

        linha_central = mediana([d["ctr"] for d in dados])
        decisoes = []
        for item in dados:
            if item["ctr"] < linha_central * 0.6:
                item["acao"] = "reduzir frequência e testar novo formato"
                decisoes.append(item)
                db.atualizar(
                    "UPDATE agenda SET status = 'revisar' WHERE canal = ? AND status = 'planejado'",
                    (item["canal"],),
                )
            elif item["ctr"] > linha_central * 1.3:
                item["acao"] = "priorizar: abrir espaço extra na agenda"
                decisoes.append(item)
            else:
                item["acao"] = "manter"

        suspensos = db.escalar("SELECT COUNT(*) FROM agenda WHERE status = 'revisar'")
        resumo = (
            f"{len([d for d in decisoes if d['acao'].startswith('reduzir')])} canais pedem correção, "
            f"{len([d for d in decisoes if d['acao'].startswith('priorizar')])} pedem prioridade; "
            f"{suspensos} itens da agenda em revisão."
        )
        return {"resumo": resumo, "linha_central_ctr": round(linha_central, 2),
                "decisoes": dados, "agenda_em_revisao": suspensos}
