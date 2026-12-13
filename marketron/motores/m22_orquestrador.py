"""M22 — Orquestrador: coordena os motores na ordem certa."""
from __future__ import annotations

from ..core import db
from ..core.guarda import Guarda
from .base import Motor

PIPELINE_PADRAO = ["M01", "M03", "M04", "M05", "M08", "M09", "M16", "M17"]


class Orquestrador(Motor):
    identificador = "M22"
    nome = "Orquestrador"
    responsabilidade = "Coordenação de todos os motores."
    categoria = "coordenacao"

    def executar(self, contexto: dict | None = None) -> dict:
        from . import obter

        etapas = contexto.get("motores") or db.config_obter("pipeline", PIPELINE_PADRAO)
        apenas_automaticos = bool(contexto.get("apenas_automaticos", False))
        resultados = []
        for identificador in etapas:
            if not Guarda.ativo():
                resultados.append({"motor": identificador, "status": "pausado"})
                break
            motor = obter(identificador)
            if motor is None:
                continue
            if apenas_automaticos and not motor.automatico:
                continue
            resultados.append(motor.rodar(contexto))
        falhas = [r for r in resultados if r.get("status") == "erro"]
        resumo = (
            f"{len(resultados)} motores executados em sequência"
            + (f", {len(falhas)} com falha" if falhas else ", todos concluídos")
            + "."
        )
        return {"resumo": resumo, "resultados": resultados}
