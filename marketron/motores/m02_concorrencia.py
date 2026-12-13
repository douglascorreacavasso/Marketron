"""M02 — Concorrência: preços, posicionamento e mudanças de estratégia."""
from __future__ import annotations

from ..core import db
from ..core.util import media
from .base import Motor


class Concorrencia(Motor):
    identificador = "M02"
    nome = "Concorrência"
    responsabilidade = "Monitoramento de concorrentes, preços e estratégias."
    categoria = "pesquisa"

    def executar(self, contexto: dict | None = None) -> dict:
        concorrentes = db.consultar("SELECT * FROM concorrentes ORDER BY nome")
        produtos = db.consultar("SELECT * FROM produtos ORDER BY nome")
        if not concorrentes:
            return {"resumo": "Nenhum concorrente cadastrado."}

        precos = [float(c["preco_ref"] or 0) for c in concorrentes if float(c["preco_ref"] or 0) > 0]
        preco_medio = media(precos)
        comparativo = []
        vantagens = []
        for produto in produtos:
            preco_produto = float(produto["preco"] or 0)
            posicao = "gratuito" if preco_produto == 0 else (
                "abaixo do mercado" if preco_produto < preco_medio else "acima do mercado"
            )
            comparativo.append({
                "produto": produto["nome"],
                "preco": preco_produto,
                "posicao": posicao,
                "diferenca_media_pct": round((preco_produto - preco_medio) / preco_medio * 100, 1) if preco_medio else 0,
            })
            if preco_produto == 0:
                vantagens.append(
                    f"{produto['nome']}: gratuito contra média de R$ {preco_medio:.2f}/mês dos concorrentes."
                )

        for concorrente in concorrentes:
            db.atualizar(
                "UPDATE concorrentes SET atualizado_em = ? WHERE id = ?",
                (db.agora(), concorrente["id"]),
            )

        leitura = (
            f"Seu portfólio custa em média R$ {media([c['preco'] for c in comparativo]):.2f} "
            f"contra R$ {preco_medio:.2f} dos concorrentes monitorados."
        )
        return {
            "resumo": leitura,
            "concorrentes": len(concorrentes),
            "preco_medio_concorrentes": round(preco_medio, 2),
            "comparativo": comparativo,
            "vantagens": vantagens,
        }
