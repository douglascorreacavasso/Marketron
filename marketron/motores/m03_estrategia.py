"""M03 — Estratégia: planejamento automático de campanhas por regras.

Escolhe canais por desempenho histórico (CTR), distribui os formatos ao longo
da semana e grava o plano na agenda. Nenhuma decisão por "intuição": tudo sai
de médias e regras declaradas.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta

from .. import config
from ..core import db
from ..core.util import media
from .base import Motor


class Estrategia(Motor):
    identificador = "M03"
    nome = "Estratégia"
    responsabilidade = "Planejamento automático de campanhas por regras."
    categoria = "estrategia"

    def _desempenho_por_canal(self) -> list[dict]:
        linhas = db.consultar(
            "SELECT canal, SUM(alcance) AS alcance, SUM(cliques) AS cliques "
            "FROM metricas GROUP BY canal"
        )
        for linha in linhas:
            alcance = float(linha["alcance"] or 0)
            linha["ctr"] = (float(linha["cliques"] or 0) / alcance * 100) if alcance else 0.0
        linhas.sort(key=lambda item: item["ctr"], reverse=True)
        return linhas

    def _melhor_hora(self, canal: str) -> int:
        linha = db.um(
            "SELECT hora, AVG(cliques_medios) AS forca FROM desempenho_horario "
            "WHERE canal = ? GROUP BY hora ORDER BY forca DESC LIMIT 1",
            (canal,),
        )
        return int(linha["hora"]) if linha else 20

    def executar(self, contexto: dict | None = None) -> dict:
        contexto = contexto or {}
        produto_id = contexto.get("produto_id")
        produto = db.um("SELECT * FROM produtos WHERE id = ?", (produto_id,)) if produto_id else db.um(
            "SELECT * FROM produtos ORDER BY id LIMIT 1"
        )
        if produto is None:
            return {"resumo": "Cadastre um produto antes de planejar."}

        permitidos = set(config.CANAIS)
        solicitados = contexto.get("canais")
        if isinstance(solicitados, str):
            solicitados = [solicitados]
        if solicitados:
            permitidos.intersection_update(solicitados)
        canais = [c for c in self._desempenho_por_canal()
                  if c["canal"] in permitidos and float(c["alcance"] or 0) > 0][:4]
        if not canais:
            canais = [{"canal": c, "ctr": None} for c in config.CANAIS if c in permitidos][:4]
        if not canais:
            return {"resumo": "Nenhum canal válido selecionado.", "plano": []}
        campanha_id = contexto.get("campanha_id") or None
        formatos = ["Carrossel", "Vídeo curto", "Tutorial", "Artigo educativo", "Stories"]
        inicio = date.today() + timedelta(days=1)
        plano = []
        for indice in range(7):
            dia = inicio + timedelta(days=indice)
            if dia.weekday() == 6:
                continue
            canal = canais[indice % len(canais)]
            quando = datetime.combine(dia, datetime.min.time()).replace(hour=self._melhor_hora(canal["canal"]))
            formato = formatos[indice % len(formatos)]
            db.inserir(
                "INSERT INTO agenda (campanha_id, canal, quando, status, criado_em) VALUES (?, ?, ?, 'planejado', ?)",
                (campanha_id, canal["canal"], quando.isoformat(), db.agora()),
            )
            plano.append({
                "data": dia.isoformat(),
                "hora": f"{quando.hour:02d}:00",
                "canal": canal["canal"],
                "formato": formato,
                "ctr_historico_pct": round(canal["ctr"], 2) if canal["ctr"] is not None else None,
            })

        melhor_estrategia = db.um("SELECT * FROM estrategias ORDER BY pontuacao DESC LIMIT 1")
        if campanha_id:
            db.atualizar(
                "UPDATE campanhas SET status = 'planejada', inicio = ? WHERE id = ?",
                (inicio.isoformat(), campanha_id),
            )
        resumo = (
            f"Plano de 6 dias para {produto['nome']} em {len(canais)} canais; "
            f"estratégia sugerida: {melhor_estrategia['nome'] if melhor_estrategia else 'nenhuma'}."
        )
        return {"resumo": resumo, "produto": produto["nome"], "plano": plano}
