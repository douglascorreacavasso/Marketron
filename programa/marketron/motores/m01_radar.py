"""M01 — Radar: tendências observadas em janelas de calendário equivalentes."""
from __future__ import annotations

import json
import math
import uuid
from datetime import date, timedelta
from ..core import db
from .base import Motor

JANELA = 30
MIN_DIAS = 7


def analisar_serie(serie: list[dict], hoje: date) -> dict:
    """Compara médias por dia observado, sem imputar zero para dados ausentes."""
    corte = hoje - timedelta(days=JANELA - 1)
    inicio = corte - timedelta(days=JANELA)
    diarios = {}
    for linha in serie:
        try:
            dia = date.fromisoformat(linha["data"])
            alcance, cliques = float(linha["alcance"]), float(linha["cliques"])
        except (KeyError, TypeError, ValueError, OverflowError):
            continue
        if not inicio <= dia <= hoje or not all(math.isfinite(v) and v >= 0 for v in (alcance, cliques)):
            continue
        a, c = diarios.get(dia, (0, 0))
        diarios[dia] = (a + alcance, c + cliques)
    anterior = [(d, a, c) for d, (a, c) in sorted(diarios.items()) if d < corte]
    recente = [(d, a, c) for d, (a, c) in sorted(diarios.items()) if d >= corte]
    def resumo(linhas):
        alcance = sum(a for _, a, _ in linhas)
        cliques = sum(c for _, _, c in linhas)
        return {"dias_observados": len(linhas), "alcance": alcance, "cliques": cliques,
                "media_alcance": round(alcance / len(linhas), 2) if linhas else None,
                "ctr_pct": round(cliques / alcance * 100, 2) if alcance else None}
    a, r = resumo(anterior), resumo(recente)
    saida = {"anterior": a, "recente": r, "crescimento_pct": None, "inclinacao_diaria": None,
             "ctr_pct": r["ctr_pct"], "classificacao": "dados_insuficientes"}
    if len(anterior) < MIN_DIAS or len(recente) < MIN_DIAS:
        return saida
    base = a["alcance"] / len(anterior)
    atual = r["alcance"] / len(recente)
    if base == 0:
        saida["classificacao"] = "base_zero" if atual > 0 else "sem_alcance"
        return saida
    crescimento = (atual - base) / base * 100
    xs = [(d - corte).days for d, _, _ in recente]
    ys = [a for _, a, _ in recente]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    divisor = sum((x - mx) ** 2 for x in xs)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / divisor if divisor else 0
    classe = ("alta" if crescimento >= 15 else "estável para cima" if crescimento >= 3
              else "queda" if crescimento <= -15 else "estável para baixo" if crescimento <= -3 else "estável")
    saida.update(crescimento_pct=round(crescimento, 1), inclinacao_diaria=round(slope, 2),
                 classificacao=classe)
    return saida


class Radar(Motor):
    identificador = "M01"
    nome = "Radar"
    responsabilidade = "Tendências locais de alcance e oportunidades cadastradas."
    categoria = "pesquisa"

    def executar(self, contexto: dict | None = None) -> dict:
        contexto = contexto or {}
        hoje = date.today()
        corte = hoje - timedelta(days=JANELA - 1)
        inicio = corte - timedelta(days=JANELA)
        produto_id = contexto.get("produto_id") or None
        campanha_id = contexto.get("campanha_id") or None
        filtros = ["m.data BETWEEN ? AND ?", "m.alcance >= 0", "m.cliques >= 0",
                   "m.canal IS NOT NULL", "m.canal <> ''"]
        args = [inicio.isoformat(), hoje.isoformat()]
        if produto_id is not None:
            filtros.append("c.produto_id = ?")
            args.append(produto_id)
        if campanha_id is not None:
            filtros.append("c.campanha_id = ?")
            args.append(campanha_id)
        linhas = db.consultar(
            "SELECT m.canal, m.data, SUM(m.alcance) AS alcance, SUM(m.cliques) AS cliques "
            "FROM metricas m LEFT JOIN conteudos c ON c.id=m.conteudo_id WHERE "
            + " AND ".join(filtros) + " GROUP BY m.canal,m.data ORDER BY m.canal,m.data", args)
        series = {}
        for linha in linhas:
            series.setdefault(linha["canal"], []).append(linha)
        tendencias = [{"canal": canal, **analisar_serie(serie, hoje)} for canal, serie in series.items()]
        tendencias.sort(key=lambda t: (t["crescimento_pct"] is None, -(t["crescimento_pct"] or 0), t["canal"]))
        altas = [t for t in tendencias if t["crescimento_pct"] is not None and t["crescimento_pct"] > 0]
        quedas = [t for t in tendencias if t["classificacao"] == "queda"]
        melhor = altas[0] if altas else None
        pior = quedas[-1] if quedas else None
        comparaveis = sum(t["crescimento_pct"] is not None for t in tendencias)
        leitura = (f"{comparaveis} canais com períodos comparáveis; "
                   f"{len(tendencias)-comparaveis} sem base suficiente ou com base zero. "
                   + (f"Maior crescimento observado: {melhor['canal']} ({melhor['crescimento_pct']}%). " if melhor else "")
                   + (f"Queda relevante: {pior['canal']} ({pior['crescimento_pct']}%)." if pior else "Nenhuma queda de 15% ou mais identificada.")
                   ) if comparaveis else "Sem base suficiente para comparar tendências de alcance."
        oportunidades = db.consultar("SELECT * FROM oportunidades ORDER BY relevancia DESC")
        relatorio = {"data": hoje.isoformat(), "produto_id": produto_id, "campanha_id": campanha_id,
                     "periodos": {"anterior": [inicio.isoformat(), (corte-timedelta(days=1)).isoformat()],
                                  "recente": [corte.isoformat(), hoje.isoformat()]},
                     "metodo": "média de alcance por dia observado; mínimo de 7 dias em cada janela de 30",
                     "tendencias": tendencias, "melhor_canal": melhor, "canal_em_queda": pior,
                     "oportunidades_gratuitas": sum(bool(o["gratuito"]) for o in oportunidades),
                     "escopo_oportunidades": "cadastro geral, sem consulta externa",
                     "leitura": leitura}
        if contexto.get("somente_previa") is True:
            return {"resumo": leitura, "relatorio": relatorio}
        arquivo = db.config.DIR_SAIDAS / "relatorios" / f"radar_{hoje.isoformat()}_{uuid.uuid4().hex}.json"
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        arquivo.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")
        return {"resumo": leitura, "relatorio": relatorio, "arquivo": str(arquivo)}
