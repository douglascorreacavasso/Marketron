"""Ponte com o Assistente de Vendas (VA).

O VA é a fonte oficial dos produtos: cadastro, preços, estoque, fotos e links.
O Marketron lê esse banco em modo somente leitura, copia as fotos para a
própria pasta e guarda só o que é de marketing. Nada é escrito no VA.
"""
from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path

CAMINHOS_PADRAO = [
    Path("E:/PROJETOS/VA -  Vendedor Assistente/PROGRAMA_V1/DADOS/va.sqlite"),
    Path("E:/PROJETOS/VA - Vendedor Assistente/PROGRAMA_V1/DADOS/va.sqlite"),
    Path("C:/Users/Douglas/Documents/GitHub/VA -  Vendedor Assistente/PROGRAMA_V1/DADOS/va.sqlite"),
    Path("C:/Users/Douglas/Documents/GitHub/VA---Vendedor-Assistente/PROGRAMA_V1/DADOS/va.sqlite"),
]


def _configurado() -> str:
    try:
        from ..core import db

        return str(db.config_obter("va_banco", "") or "")
    except Exception:  # noqa: BLE001 - sem banco ainda, segue o padrão
        return ""


def caminho_banco(personalizado: str | None = None) -> Path | None:
    for candidato in (personalizado, os.environ.get("MARKETRON_VA"), _configurado()):
        if candidato:
            caminho = Path(str(candidato))
            if caminho.is_file():
                return caminho
            if caminho.is_dir():
                for nome in ("va.sqlite", "DADOS/va.sqlite", "PROGRAMA_V1/DADOS/va.sqlite"):
                    teste = caminho / nome
                    if teste.is_file():
                        return teste
    for candidato in CAMINHOS_PADRAO:
        if candidato.is_file():
            return candidato
    return None


def mensagem_indisponivel() -> str:
    return ("Não achei o banco do Assistente de Vendas. Abra o VA uma vez ou informe "
            "o caminho do va.sqlite em Configurações para o Marketron puxar o catálogo.")


def _lista(campo: object) -> list[str]:
    if not campo:
        return []
    texto = str(campo).strip()
    if not texto:
        return []
    try:
        valor = json.loads(texto)
        if isinstance(valor, list):
            return [str(item) for item in valor if item]
        if isinstance(valor, str):
            return [valor]
    except json.JSONDecodeError:
        pass
    for separador in ("|", ";"):
        if separador in texto:
            return [parte.strip() for parte in texto.split(separador) if parte.strip()]
    return [texto]


def produtos(caminho: str | None = None) -> list[dict]:
    """Produtos do VA, normalizados para o que o marketing precisa."""
    banco = caminho_banco(caminho)
    if banco is None:
        return []
    try:
        conexao = sqlite3.connect(f"file:{banco.as_posix()}?mode=ro", uri=True, timeout=10)
        conexao.row_factory = sqlite3.Row
    except sqlite3.Error:
        return []
    try:
        linhas = conexao.execute(
            "SELECT id, sku, titulo, tipo, categoria, marca, descricao, preco, preco_promo, "
            "estoque, fotos, video, gif, link_compra, sites, status FROM produtos ORDER BY id DESC"
        ).fetchall()
    except sqlite3.Error:
        return []
    finally:
        conexao.close()

    pasta_fotos = banco.parent / "fotos"
    normalizados = []
    for linha in linhas:
        normalizados.append({
            "va_id": linha["id"],
            "sku": linha["sku"] or "",
            "nome": (linha["titulo"] or "Produto sem título").strip(),
            "tipo": linha["tipo"] or "",
            "categoria": linha["categoria"] or "",
            "marca": linha["marca"] or "",
            "descricao": linha["descricao"] or "",
            "preco": float(linha["preco"] or 0),
            "preco_promo": float(linha["preco_promo"] or 0),
            "estoque": int(linha["estoque"] or 0),
            "fotos": _lista(linha["fotos"]),
            "pasta_va": str(pasta_fotos),
            "video": linha["video"] or "",
            "gif": linha["gif"] or "",
            "link_compra": linha["link_compra"] or "",
            "sites": _lista(linha["sites"]),
            "status": linha["status"] or "ativo",
        })
    return normalizados


def resumo() -> dict:
    banco = caminho_banco()
    if banco is None:
        return {"disponivel": False, "caminho": None, "total": 0}
    try:
        conexao = sqlite3.connect(f"file:{banco.as_posix()}?mode=ro", uri=True, timeout=10)
        total = int(conexao.execute("SELECT COUNT(*) FROM produtos").fetchone()[0])
        conexao.close()
    except sqlite3.Error:
        total = 0
    return {"disponivel": True, "caminho": str(banco), "total": total}
