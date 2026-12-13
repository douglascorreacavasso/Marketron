"""Proteção de custos, interrupção geral e estado de execução.

Nenhum motor faz chamada paga: o guarda é a barreira única. Qualquer operação
que envolva dinheiro passa por `pode_gastar`, e o botão de interrupção geral
marca `pausado`, que todos os motores consultam antes de agir.
"""
from __future__ import annotations

from ..core import db

ACOES_BLOQUEADAS = {
    "publicar_anuncio_pago",
    "contratar_api",
    "assinar_servico",
    "impulsionar_post",
}


class Guarda:
    @staticmethod
    def pausado() -> bool:
        return bool(db.config_obter("pausado", False))

    @staticmethod
    def pausar(motivo: str = "Interrupção geral acionada") -> None:
        db.config_definir("pausado", True)
        db.registrar_evento("alerta", "guarda", motivo)

    @staticmethod
    def retomar() -> None:
        db.config_definir("pausado", False)
        db.registrar_evento("info", "guarda", "Operações retomadas")

    @staticmethod
    def modo_gratuito() -> bool:
        return bool(db.config_obter("modo_gratuito", True))

    @staticmethod
    def orcamento_mensal() -> float:
        return float(db.config_obter("orcamento_mensal", 0.0) or 0.0)

    @staticmethod
    def gasto_no_mes() -> float:
        return float(db.escalar(
            "SELECT COALESCE(SUM(valor), 0) FROM despesas "
            "WHERE tipo = 'despesa' AND substr(data, 1, 7) = strftime('%Y-%m', 'now')"
        ) or 0.0)

    @classmethod
    def pode_gastar(cls, valor: float, finalidade: str = "operação") -> tuple[bool, str]:
        if cls.modo_gratuito():
            return False, f"Modo gratuito ativo: {finalidade} bloqueada (custo {valor:.2f})."
        limite = cls.orcamento_mensal()
        gasto = cls.gasto_no_mes()
        if limite <= 0:
            return False, "Nenhum orçamento definido: gasto bloqueado."
        if gasto + valor > limite:
            return False, f"Orçamento mensal estourado: gasto {gasto:.2f} de {limite:.2f}."
        return True, "Dentro do orçamento."

    @classmethod
    def bloquear_acao_paga(cls, acao: str) -> tuple[bool, str]:
        if acao in ACOES_BLOQUEADAS:
            db.registrar_evento("alerta", "guarda", f"Ação paga bloqueada: {acao}")
            return False, f"Ação '{acao}' é paga e está bloqueada por padrão."
        return True, "Ação permitida."

    @staticmethod
    def ativo() -> bool:
        """Usado no início de cada motor: False interrompe a execução."""
        return not Guarda.pausado()
