"""M11 — Publicidade: simulação de mídia paga e bloqueio de gasto real."""
from __future__ import annotations

from .. import config
from ..core import db
from ..core.guarda import Guarda
from .base import Motor


class Publicidade(Motor):
    identificador = "M11"
    nome = "Publicidade"
    responsabilidade = "Gerenciamento de anúncios pagos e orçamento."
    categoria = "midia"
    automatico = False

    def executar(self, contexto: dict | None = None) -> dict:
        orcamento = float(contexto.get("orcamento") or Guarda.orcamento_mensal() or 0.0)
        cpc = float(contexto.get("cpc") or db.config_obter("cpc_padrao", config.TAXA_CLIQUE_PADRAO))
        conversao = float(contexto.get("conversao") or db.config_obter("conversao_padrao", config.TAXA_CONVERSAO_PADRAO))
        dias = max(int(contexto.get("dias") or 30), 1)

        cliques = orcamento / cpc if cpc > 0 else 0
        conversoes = cliques * conversao
        cpa = orcamento / conversoes if conversoes else 0
        diario = orcamento / dias

        permitido, motivo = Guarda.pode_gastar(orcamento, "anúncio pago")
        simulacao = {
            "orcamento": round(orcamento, 2),
            "custo_por_clique": round(cpc, 2),
            "cliques_estimados": int(cliques),
            "conversoes_estimadas": int(conversoes),
            "limite_diario": round(diario, 2),
            "custo_por_conversao": round(cpa, 2),
            "gasto_real_permitido": permitido,
            "motivo": motivo,
            "aviso": "Simulação matemática; não é garantia de resultado comercial.",
        }
        if not permitido:
            db.registrar_evento("info", "M11", f"Simulação de mídia paga: {motivo}")
        resumo = (
            f"Simulação: {int(cliques)} cliques e {int(conversoes)} conversões com R$ {orcamento:.2f}; "
            + ("gasto liberado." if permitido else "gasto bloqueado.")
        )
        return {"resumo": resumo, "simulacao": simulacao}
