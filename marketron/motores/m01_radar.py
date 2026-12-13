"""M01 — Radar: pesquisa de mercado, tendências e oportunidades.

Lê a série histórica de métricas por canal, mede crescimento recente contra o
período anterior e transforma isso em leitura de tendência, sem previsão
mágica: só estatística descritiva sobre os dados que existem.
"""
from __future__ import annotations

import json
from datetime import date, timedelta

from ..core import db
from ..core.util import inclinacao, variacao_percentual
from .base import Motor


class Radar(Motor):
    identificador = "M01"
    nome = "Radar"
    responsabilidade = "Pesquisa de mercado, tendências e oportunidades."
    categoria = "pesquisa"

    def _serie(self, canal: str, dias: int) -> list[dict]:
        inicio = (date.today() - timedelta(days=dias)).isoformat()
        return db.consultar(
            "SELECT data, SUM(alcance) AS alcance, SUM(cliques) AS cliques "
            "FROM metricas WHERE canal = ? AND data >= ? GROUP BY data ORDER BY data",
            (canal, inicio),
        )

    def executar(self, contexto: dict | None = None) -> dict:
        canais = [linha["canal"] for linha in db.consultar(
            "SELECT DISTINCT canal FROM metricas ORDER BY canal"
        )]
        tendencias = []
        for canal in canais:
            serie = self._serie(canal, 60)
            valores = [float(linha["alcance"] or 0) for linha in serie]
            if len(valores) < 8:
                continue
            metade = len(valores) // 2
            anterior, recente = valores[:metade], valores[metade:]
            crescimento = variacao_percentual(sum(anterior) / len(anterior),
                                             sum(recente) / len(recente))
            inclinacao_recente = inclinacao(recente)
            if crescimento >= 15:
                classificacao = "alta"
            elif crescimento >= 3:
                classificacao = "estável para cima"
            elif crescimento <= -15:
                classificacao = "queda"
            else:
                classificacao = "estável"
            cliques = sum(float(linha["cliques"] or 0) for linha in serie)
            alcance = sum(valores) or 1
            tendencias.append({
                "canal": canal,
                "crescimento_pct": round(crescimento, 1),
                "inclinacao_diaria": round(inclinacao_recente, 2),
                "ctr_pct": round(cliques / alcance * 100, 2),
                "classificacao": classificacao,
            })
        tendencias.sort(key=lambda item: item["crescimento_pct"], reverse=True)

        oportunidades = db.consultar("SELECT * FROM oportunidades ORDER BY relevancia DESC")
        melhor = tendencias[0] if tendencias else None
        pior = tendencias[-1] if tendencias else None

        relatorio = {
            "data": date.today().isoformat(),
            "tendencias": tendencias,
            "melhor_canal": melhor,
            "canal_em_queda": pior,
            "oportunidades_gratuitas": len([o for o in oportunidades if o["gratuito"]]),
            "leitura": (
                f"{melhor['canal']} cresce {melhor['crescimento_pct']}% e sustenta a maior janela; "
                f"{pior['canal']} pede teste de formato."
            ) if melhor and pior else "Sem série suficiente para leitura de tendência.",
        }
        arquivo = db.config.DIR_SAIDAS / "relatorios" / f"radar_{date.today().isoformat()}.json"
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        arquivo.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")
        return {"resumo": relatorio["leitura"], "relatorio": relatorio, "arquivo": str(arquivo)}
