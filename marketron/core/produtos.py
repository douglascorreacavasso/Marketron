"""Produtos no Marketron: espelho de leitura do VA + campos de marketing.

O cadastro oficial é do VA. Aqui só guardamos o que o marketing precisa e,
quando o VA não tem produto (ou o usuário quer testar), um produto local
marcado como tal.
"""
from __future__ import annotations

import json
from typing import Any

from ..integracoes import va
from . import db

CAMPOS_MARKETING = ("slogan", "cta", "publico", "beneficios", "objetivo",
                    "plataformas", "formatos", "tags")

COLUNAS_NOVAS = {
    "va_id": "INTEGER",
    "va_status": "TEXT",
    "sku": "TEXT",
    "slogan": "TEXT",
    "cta": "TEXT",
    "beneficios": "TEXT",
    "objetivo": "TEXT",
    "plataformas": "TEXT",
    "formatos": "TEXT",
    "origem": "TEXT DEFAULT 'local'",
}


def migrar() -> None:
    existentes = {linha["name"] for linha in db.consultar("PRAGMA table_info(produtos)")}
    for coluna, tipo in COLUNAS_NOVAS.items():
        if coluna not in existentes:
            db.atualizar(f"ALTER TABLE produtos ADD COLUMN {coluna} {tipo}")

    if not db.config_obter("migracao_va", False):
        # Os quatro produtos de demonstração davam a impressão de cadastro
        # próprio do Marketron. A fonte agora é o VA.
        db.atualizar(
            "DELETE FROM produtos WHERE va_id IS NULL AND nome IN "
            "('Artezão', 'Origami', 'NexSQL', 'CIS')"
        )
        db.config_definir("migracao_va", True)


def _json(valor: Any, padrao: str = "[]") -> str:
    if isinstance(valor, str):
        return valor or padrao
    return json.dumps(valor or [], ensure_ascii=False)


def sincronizar() -> dict:
    """Traz os produtos do VA para a tabela local (sem tocar nos campos de marketing)."""
    remotos = va.produtos()
    criados = atualizados = 0
    for remoto in remotos:
        existente = db.um("SELECT id FROM produtos WHERE va_id = ?", (remoto["va_id"],))
        valores = (
            remoto["sku"], remoto["nome"], remoto["tipo"], remoto["categoria"],
            remoto["marca"], remoto["descricao"], remoto["preco"], remoto["preco_promo"],
            remoto["estoque"], remoto["link_compra"], _json(remoto["sites"]),
            _json(remoto["fotos"]), remoto["status"],
        )
        if existente:
            db.atualizar(
                "UPDATE produtos SET sku=?, nome=?, tipo=?, categoria=?, marca=?, descricao=?, "
                "preco=?, preco_promocional=?, estoque=?, link_compra=?, sites=?, fotos=?, va_status=?, "
                "origem='va', atualizado_em=? WHERE id=?",
                valores + (db.agora(), existente["id"]),
            )
            atualizados += 1
        else:
            db.inserir(
                "INSERT INTO produtos (sku, nome, tipo, categoria, marca, descricao, preco, "
                "preco_promocional, estoque, link_compra, sites, fotos, va_status, origem, va_id, criado_em, atualizado_em)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'va', ?, ?, ?)",
                valores + (remoto["va_id"], db.agora(), db.agora()),
            )
            criados += 1

    # Produtos que saíram do VA deixam de aparecer como vindos de lá.
    if remotos:
        ids_validos = tuple(remoto["va_id"] for remoto in remotos)
        marcadores = ",".join("?" for _ in ids_validos)
        db.atualizar(
            f"UPDATE produtos SET origem = 'arquivado' WHERE origem = 'va' AND va_id NOT IN ({marcadores})",
            ids_validos,
        )
    db.config_definir("va_sincronizado_em", db.agora())
    return {"criados": criados, "atualizados": atualizados, "total": len(remotos)}


def listar(incluir_arquivados: bool = False) -> list[dict]:
    clausula = "" if incluir_arquivados else "WHERE COALESCE(origem, 'local') != 'arquivado'"
    return db.consultar(f"SELECT * FROM produtos {clausula} ORDER BY nome")


def salvar_marketing(produto_id: int, dados: dict) -> dict:
    produto = db.um("SELECT * FROM produtos WHERE id = ?", (produto_id,))
    if produto is None:
        return {"erro": "Produto não encontrado."}
    campos = {
        "slogan": dados.get("slogan", produto.get("slogan") or ""),
        "cta": dados.get("cta", produto.get("cta") or ""),
        "publico": dados.get("publico", produto.get("publico") or ""),
        "beneficios": dados.get("beneficios", produto.get("beneficios") or ""),
        "objetivo": dados.get("objetivo", produto.get("objetivo") or "alcance"),
        "plataformas": _json(dados.get("plataformas", produto.get("plataformas") or [])),
        "formatos": _json(dados.get("formatos", produto.get("formatos") or [])),
        "tags": dados.get("tags", produto.get("tags") or ""),
    }
    db.atualizar(
        "UPDATE produtos SET slogan=?, cta=?, publico=?, beneficios=?, objetivo=?, "
        "plataformas=?, formatos=?, tags=? WHERE id=?",
        (campos["slogan"], campos["cta"], campos["publico"], campos["beneficios"],
         campos["objetivo"], campos["plataformas"], campos["formatos"], campos["tags"], produto_id),
    )
    return {"ok": True, "id": produto_id}


def criar_local(dados: dict) -> dict:
    nome = (dados.get("nome") or "").strip()
    if not nome:
        return {"erro": "Informe o nome do produto."}
    identificador = db.inserir(
        "INSERT INTO produtos (nome, categoria, descricao, publico, preco, link_compra, tags, "
        "origem, criado_em) VALUES (?, ?, ?, ?, ?, ?, ?, 'local', ?)",
        (nome, dados.get("categoria") or "", dados.get("descricao") or "",
         dados.get("publico") or "", float(dados.get("preco") or 0),
         dados.get("url") or "", dados.get("tags") or "", db.agora()),
    )
    salvar_marketing(identificador, dados)
    return {"ok": True, "id": identificador}
