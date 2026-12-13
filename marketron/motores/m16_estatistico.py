"""M16 — Estatístico: análise de resultados e relatórios visuais."""
from __future__ import annotations

import json
from datetime import date

from PIL import Image, ImageDraw

from .. import config
from ..core import db
from ..core.util import media
from .base import Motor
from .m05_designer import _brilhos, _fonte, _gradiente


class Estatistico(Motor):
    identificador = "M16"
    nome = "Estatístico"
    responsabilidade = "Análise de resultados e desempenho."
    categoria = "analise"

    def _grafico(self, dados: list[dict], caminho) -> str:
        largura, altura = 900, 420
        imagem = _brilhos(_gradiente((largura, altura), config.PALETA["fundo"], config.PALETA["fundo_2"]), 5)
        desenho = ImageDraw.Draw(imagem)
        desenho.text((36, 24), "Alcance por canal", font=_fonte(26, True), fill=config.PALETA["texto"])
        base_y, altura_max = altura - 70, 260
        maior = max((d["alcance"] for d in dados), default=1) or 1
        largura_barra = (largura - 72) / max(len(dados), 1) - 18
        for indice, item in enumerate(dados):
            x = 36 + indice * (largura_barra + 18)
            altura_barra = max(6, item["alcance"] / maior * altura_max)
            cor = config.PALETA["ciano"] if indice % 2 else config.PALETA["azul"]
            desenho.rounded_rectangle([x, base_y - altura_barra, x + largura_barra, base_y],
                                     radius=8, fill=cor)
            desenho.text((x, base_y + 10), item["canal"][:10], font=_fonte(18),
                         fill=config.PALETA["texto_fraco"])
            desenho.text((x, base_y - altura_barra - 26), f"{item['alcance']:,}".replace(",", "."),
                         font=_fonte(18), fill=config.PALETA["texto"])
        imagem.save(caminho, "PNG")
        return str(caminho)

    def executar(self, contexto: dict | None = None) -> dict:
        por_canal = db.consultar(
            "SELECT canal, SUM(alcance) AS alcance, SUM(cliques) AS cliques, "
            "SUM(conversoes) AS conversoes, SUM(gasto) AS gasto FROM metricas GROUP BY canal "
            "ORDER BY alcance DESC"
        )
        for item in por_canal:
            alcance = float(item["alcance"] or 0)
            item["ctr_pct"] = round(float(item["cliques"] or 0) / alcance * 100, 2) if alcance else 0.0
            item["conversao_pct"] = round(float(item["conversoes"] or 0) / max(item["cliques"] or 1, 1) * 100, 2)

        serie = db.consultar(
            "SELECT data, SUM(alcance) AS alcance FROM metricas GROUP BY data ORDER BY data"
        )
        ultimos = serie[-30:] if len(serie) > 30 else serie
        pasta = db.config.DIR_SAIDAS / "relatorios"
        pasta.mkdir(parents=True, exist_ok=True)
        grafico = self._grafico(por_canal, pasta / f"desempenho_{date.today().isoformat()}.png")

        total_alcance = sum(int(i["alcance"] or 0) for i in por_canal)
        total_cliques = sum(int(i["cliques"] or 0) for i in por_canal)
        total_conversoes = sum(int(i["conversoes"] or 0) for i in por_canal)
        relatorio = {
            "data": date.today().isoformat(),
            "alcance": total_alcance,
            "cliques": total_cliques,
            "conversoes": total_conversoes,
            "ctr_medio_pct": round(total_cliques / total_alcance * 100, 2) if total_alcance else 0.0,
            "canais": por_canal,
            "serie_30_dias": ultimos,
            "media_diaria": round(media([i["alcance"] for i in ultimos]), 0),
            "grafico": grafico,
        }
        (pasta / f"relatorio_{date.today().isoformat()}.json").write_text(
            json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        resumo = (
            f"{total_alcance:,} de alcance e {total_cliques:,} cliques no período; "
            f"CTR médio de {relatorio['ctr_medio_pct']}%."
        ).replace(",", ".")
        return {"resumo": resumo, "relatorio": relatorio}
