"""M19 — Vigilante: reputação, comentários e menções."""
from __future__ import annotations

import csv
from pathlib import Path

from ..core import db
from ..core.util import media
from .base import Motor

POSITIVAS = {"bom", "ótimo", "otimo", "excelente", "gostei", "salvou", "parabéns", "parabens",
             "funciona", "rápido", "rapido", "útil", "util", "recomendo", "sensacional"}
NEGATIVAS = {"ruim", "péssimo", "pessimo", "travou", "erro", "bug", "odeio", "lixo", "péssima",
             "pessima", "lento", "quebrou", "confuso", "difícil", "dificil", "decepcionou"}


class Vigilante(Motor):
    identificador = "M19"
    nome = "Vigilante"
    responsabilidade = "Monitoramento de reputação, comentários e menções."
    categoria = "monitoramento"

    def _classificar(self, texto: str) -> tuple[str, float]:
        palavras = set(texto.lower().replace(".", " ").replace(",", " ").split())
        positivas = len(palavras & POSITIVAS)
        negativas = len(palavras & NEGATIVAS)
        total = positivas + negativas
        if total == 0:
            return "neutro", 0.0
        score = (positivas - negativas) / total
        if score >= 0.4:
            return "positivo", round(score, 2)
        if score <= -0.4:
            return "negativo", round(score, 2)
        return "neutro", round(score, 2)

    def _importar_csv(self) -> int:
        pasta = db.config.DIR_BIBLIOTECA / "mencoes"
        if not pasta.exists():
            return 0
        importados = 0
        for arquivo in sorted(pasta.glob("*.csv")):
            with arquivo.open(encoding="utf-8", newline="") as handle:
                for linha in csv.DictReader(handle):
                    texto = (linha.get("texto") or "").strip()
                    if not texto:
                        continue
                    sentimento, score = self._classificar(texto)
                    db.inserir(
                        "INSERT INTO mencoes (fonte, texto, sentimento, score, criado_em) VALUES (?, ?, ?, ?, ?)",
                        (linha.get("fonte") or "importado", texto, sentimento, score, db.agora()),
                    )
                    importados += 1
            arquivo.rename(arquivo.with_suffix(".csv.processado"))
        return importados

    def executar(self, contexto: dict | None = None) -> dict:
        importados = self._importar_csv()
        mencoes = db.consultar("SELECT * FROM mencoes ORDER BY id DESC LIMIT 100")
        for mencionar in mencoes:
            if mencionar["sentimento"] not in ("positivo", "negativo", "neutro"):
                sentimento, score = self._classificar(mencionar["texto"])
                db.atualizar("UPDATE mencoes SET sentimento = ?, score = ? WHERE id = ?",
                             (sentimento, score, mencionar["id"]))
        mencoes = db.consultar("SELECT * FROM mencoes ORDER BY id DESC LIMIT 100")

        negativas = [m for m in mencoes if m["sentimento"] == "negativo"]
        positivas = [m for m in mencoes if m["sentimento"] == "positivo"]
        score_medio = media([float(m["score"] or 0) for m in mencoes])
        alertas = []
        if len(negativas) >= 3:
            alertas.append(f"{len(negativas)} menções negativas recentes: verificar suporte e falhas.")
        if score_medio < -0.2:
            alertas.append("Tom geral negativo: preparar resposta pública e correção prioritária.")
        if negativas:
            db.registrar_evento("alerta", "M19", alertas[0] if alertas else "Menção negativa registrada.")

        resumo = (
            f"{len(mencoes)} menções analisadas: {len(positivas)} positivas, {len(negativas)} negativas; "
            f"tom médio {score_medio:+.2f}."
        )
        return {"resumo": resumo, "importados": importados, "score_medio": round(score_medio, 2),
                "alertas": alertas, "negativas": negativas[:5], "mencoes": mencoes[:20]}
