"""M14 — Funil: taxas de conversão por etapa e gargalo principal."""
from __future__ import annotations

from ..core import db
from .base import Motor

ETAPAS = ["novo", "contatado", "interessado", "negociando", "cliente"]


class Funil(Motor):
    identificador = "M14"
    nome = "Funil"
    responsabilidade = "Automação das etapas de conversão e vendas."
    categoria = "relacionamento"

    def executar(self, contexto: dict | None = None) -> dict:
        contagem = {}
        for etapa in ETAPAS:
            contagem[etapa] = db.escalar("SELECT COUNT(*) FROM leads WHERE etapa = ?", (etapa,))

        # Cada etapa acumula as seguintes: quem chegou a "cliente" passou por todas.
        acumulado, total = {}, 0
        for etapa in reversed(ETAPAS):
            total += contagem[etapa]
            acumulado[etapa] = total

        etapas = []
        gargalo, pior_taxa = None, 101.0
        for indice, etapa in enumerate(ETAPAS[:-1]):
            atual, seguinte = acumulado[etapa], acumulado[ETAPAS[indice + 1]]
            taxa = (seguinte / atual * 100) if atual else 0.0
            etapas.append({"etapa": etapa, "quantidade": atual, "taxa_para_proxima": round(taxa, 1)})
            if taxa < pior_taxa and atual > 0:
                pior_taxa, gargalo = taxa, etapa
        etapas.append({"etapa": "cliente", "quantidade": acumulado["cliente"], "taxa_para_proxima": 100.0})

        cliques = float(db.escalar("SELECT COALESCE(SUM(cliques), 0) FROM metricas"))
        conversoes = float(db.escalar("SELECT COALESCE(SUM(conversoes), 0) FROM metricas"))
        taxa_global = (conversoes / cliques * 100) if cliques else 0.0

        acao = {
            "novo": "Qualificar melhor antes do primeiro contato.",
            "contatado": "Enviar material específico do produto na primeira resposta.",
            "interessado": "Propor uma demonstração curta e um prazo claro.",
            "negociando": "Fechar com condição objetiva, sem desconto automático.",
        }.get(gargalo or "", "Manter o fluxo atual e observar mais dados.")

        resumo = (
            f"Gargalo em '{gargalo}' ({pior_taxa:.1f}% de avanço); conversão geral de cliques "
            f"{taxa_global:.2f}%."
        )
        return {"resumo": resumo, "etapas": etapas, "gargalo": gargalo, "acao_sugerida": acao,
                "conversao_global_pct": round(taxa_global, 2)}
