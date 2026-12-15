"""M13 — CRM: cadastro, acompanhamento e pontuação de potenciais clientes."""
from __future__ import annotations

from datetime import datetime, timezone

from ..core import db
from .base import Motor

ETAPAS = ["novo", "contatado", "interessado", "negociando", "cliente", "perdido"]
PESOS = {"novo": 0.1, "contatado": 0.3, "interessado": 0.55, "negociando": 0.8,
         "cliente": 1.0, "perdido": 0.0}


class CRM(Motor):
    identificador = "M13"
    nome = "CRM"
    responsabilidade = "Cadastro e acompanhamento de potenciais clientes."
    categoria = "relacionamento"

    def executar(self, contexto: dict | None = None) -> dict:
        leads = db.consultar(
            "SELECT l.*, c.nome AS contato, p.nome AS produto FROM leads l "
            "LEFT JOIN contatos c ON c.id = l.contato_id "
            "LEFT JOIN produtos p ON p.id = l.produto_id ORDER BY l.pontuacao DESC"
        )
        for lead in leads:
            peso = PESOS.get(lead["etapa"], 0.2)
            lead["pontuacao_calculada"] = round(peso * 100, 1)
            db.atualizar("UPDATE leads SET pontuacao = ? WHERE id = ?",
                         (lead["pontuacao_calculada"], lead["id"]))

        por_etapa = {etapa: len([l for l in leads if l["etapa"] == etapa]) for etapa in ETAPAS}
        quentes = [l for l in leads if l["pontuacao_calculada"] >= 55 and l["etapa"] not in ("cliente", "perdido")]
        followups = [
            {"lead": l["contato"], "produto": l["produto"], "etapa": l["etapa"],
             "acao": "Enviar material e propor conversa" if l["etapa"] == "interessado" else "Retomar contato"}
            for l in quentes
        ]
        resumo = (
            f"{len(leads)} leads, {len(quentes)} quentes; "
            f"{por_etapa['novo']} novos e {por_etapa['negociando']} em negociação."
        )
        return {"resumo": resumo, "por_etapa": por_etapa, "leads": leads,
                "followups": followups, "atualizado_em": datetime.now(timezone.utc).isoformat()}
