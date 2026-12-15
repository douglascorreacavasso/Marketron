"""M21 — Orquestrador: valida e executa um fluxo finito, com rastreabilidade."""
from __future__ import annotations

from ..core import db
from ..core.guarda import Guarda
from .base import Motor

PIPELINE_PADRAO = ["M01", "M03", "M04", "M05", "M08", "M09", "M16", "M17"]
ESCOPO_GLOBAL = {"M08", "M09"}


def preparar_pipeline(etapas, obter, apenas_automaticos=False):
    if not isinstance(etapas, list) or not 1 <= len(etapas) <= 20:
        raise ValueError("O pipeline deve conter de 1 a 20 motores.")
    vistos = set()
    plano = []
    for entrada in etapas:
        if not isinstance(entrada, str):
            raise ValueError("Identificador de motor inválido.")
        identificador = entrada.strip().upper()
        if identificador == "M21":
            raise ValueError("O Orquestrador não pode executar a si próprio.")
        if identificador in vistos:
            raise ValueError("Motor repetido no pipeline: " + identificador)
        motor = obter(identificador)
        if motor is None:
            raise ValueError("Motor desconhecido: " + identificador)
        vistos.add(identificador)
        plano.append({"motor": identificador, "nome": motor.nome,
                      "automatico": motor.automatico,
                      "estado": "ignorado" if apenas_automaticos and not motor.automatico else "pendente",
                      "escopo": "fila geral de conteúdos" if identificador in ESCOPO_GLOBAL else "conforme regras do motor"})
    return plano


class Orquestrador(Motor):
    identificador = "M21"
    nome = "Orquestrador"
    responsabilidade = "Valida, coordena e registra a sequência dos motores."
    categoria = "coordenacao"

    def status_saida(self, saida: dict) -> str:
        estado = saida.get("estado_pipeline")
        return "erro" if estado == "falhou" else "pausado" if estado == "pausado" else "ok"

    def executar(self, contexto: dict | None = None) -> dict:
        from . import obter

        contexto = dict(contexto or {})
        etapas = contexto.get("motores", db.config_obter("pipeline", PIPELINE_PADRAO))
        apenas_automaticos = contexto.get("apenas_automaticos", False) is True
        plano = preparar_pipeline(etapas, obter, apenas_automaticos)
        if contexto.get("somente_previa_pipeline") is True:
            return {"resumo": "Sequência validada. Nenhum motor filho executado.",
                    "estado_pipeline": "previa", "plano": plano, "resultados": []}
        resultados = []
        estado = "concluido"
        motivo = ""
        for etapa in plano:
            if etapa["estado"] == "ignorado":
                continue
            if estado != "concluido":
                etapa["estado"] = "nao_executado"
                continue
            if not Guarda.ativo():
                estado = "pausado"
                etapa["estado"] = "nao_executado"
                motivo = "Interrupção geral ativa."
                continue
            identificador = etapa["motor"]
            try:
                resultado = obter(identificador).rodar(dict(contexto))
                if not isinstance(resultado, dict):
                    raise ValueError("Resposta inválida do motor.")
            except Exception as erro:
                resultado = {"motor": identificador, "status": "erro", "resumo": str(erro)}
            resultados.append(resultado)
            status = resultado.get("status")
            saida = resultado.get("saida") or {}
            # M09 pode devolver pacotes parcialmente concluídos sem lançar exceção.
            parcial = identificador == "M09" and isinstance(saida, dict) and bool(saida.get("falhas"))
            if status == "ok" and not parcial:
                etapa["estado"] = "concluido"
            elif status == "pausado":
                etapa["estado"] = "pausado"
                estado = "pausado"
                motivo = f"{identificador}: interrompido."
            else:
                etapa["estado"] = "falhou"
                estado = "falhou"
                motivo = f"{identificador}: " + ("pacotes incompletos" if parcial else str(resultado.get("resumo") or "falha"))
        concluidos = sum(e["estado"] == "concluido" for e in plano)
        ignorados = sum(e["estado"] == "ignorado" for e in plano)
        resumo = f"{concluidos} de {len(plano)} etapas concluídas; {ignorados} ignoradas."
        if motivo:
            resumo += " " + motivo + " Etapas seguintes não executadas."
        return {"resumo": resumo, "estado_pipeline": estado, "plano": plano,
                "resultados": resultados, "concluidos": concluidos, "ignorados": ignorados,
                "motivo_interrupcao": motivo}
