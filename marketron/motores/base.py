"""Base comum dos 21 motores."""
from __future__ import annotations

import json
import time
import traceback
from typing import Any

from ..core import db
from ..core.guarda import Guarda


class Motor:
    identificador: str = "M00"
    nome: str = "Motor"
    responsabilidade: str = ""
    categoria: str = "geral"
    automatico: bool = True

    def executar(self, contexto: dict | None = None) -> dict:
        raise NotImplementedError

    def status_saida(self, saida: dict) -> str:
        """Motores compostos podem informar conclusão parcial ou interrupção."""
        return "ok"

    def rodar(self, contexto: dict | None = None) -> dict:
        if not Guarda.ativo():
            return {"motor": self.identificador, "status": "pausado",
                    "resumo": "Interrupção geral ativa: nada foi executado."}
        inicio = db.agora()
        t0 = time.time()
        try:
            saida = self.executar(contexto or {}) or {}
            status = self.status_saida(saida)
            resumo = saida.get("resumo", "Executado.")
        except Exception as erro:  # noqa: BLE001 - o motor não derruba o programa
            status = "erro"
            resumo = f"Falha no motor: {erro}"
            saida = {"erro": str(erro), "trace": traceback.format_exc(limit=3)}
        fim = db.agora()
        duracao = round(time.time() - t0, 3)
        db.inserir(
            "INSERT INTO motor_execucoes (motor, inicio, fim, status, resumo, saida)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (self.identificador, inicio, fim, status,
             resumo, json.dumps(saida, ensure_ascii=False, default=str)),
        )
        db.registrar_evento("info" if status == "ok" else "erro", self.identificador, resumo)
        retorno = {"motor": self.identificador, "nome": self.nome, "status": status,
                   "resumo": resumo, "duracao": duracao, "saida": saida}
        # O resultado real do motor não é revertido nem repetido por falha da memória.
        try:
            from ..core.experiencia import registrar_motor
            evento = registrar_motor(self.identificador, contexto or {}, status, saida)
            if evento:
                retorno["experiencia_id"] = evento
        except Exception:
            retorno["aviso_experiencia"] = "Operação concluída com estado informado; registro de experiência indisponível."
        return retorno

    def ficha(self) -> dict[str, Any]:
        return {
            "id": self.identificador,
            "nome": self.nome,
            "responsabilidade": self.responsabilidade,
            "categoria": self.categoria,
            "automatico": self.automatico,
        }
