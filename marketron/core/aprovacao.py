"""Aprovação dos materiais e aprendizado com as decisões do usuário.

Cada peça gerada pode ser aprovada ou devolvida com um pedido de ajuste. O
histórico dessas decisões alimenta preferências simples (contagem ponderada)
que os motores usam para escolher formato, canal e horário — aprendizado
estatístico, sem modelo de linguagem.
"""
from __future__ import annotations

import json

from . import db

CANAIS_PADRAO = ["Instagram", "Facebook", "TikTok", "Kwai", "YouTube", "Shopee",
                 "Mercado Livre", "Pinterest", "Telegram", "E-mail", "Site próprio"]


def _tabela() -> None:
    with db.conectar() as conexao:
        conexao.executescript("""
        CREATE TABLE IF NOT EXISTS aprovacoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conteudo_id INTEGER REFERENCES conteudos(id) ON DELETE CASCADE,
            decisao TEXT,
            nota TEXT,
            canais TEXT,
            formato TEXT,
            criado_em TEXT
        );
        """)


def registrar(conteudo_id: int, decisao: str, nota: str = "",
              canais: list[str] | None = None) -> dict:
    _tabela()
    conteudo = db.um("SELECT * FROM conteudos WHERE id = ?", (conteudo_id,))
    if conteudo is None:
        return {"erro": "Conteúdo não encontrado."}
    canais = canais or []
    db.inserir(
        "INSERT INTO aprovacoes (conteudo_id, decisao, nota, canais, formato, criado_em) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (conteudo_id, decisao, nota, json.dumps(canais, ensure_ascii=False),
         conteudo.get("formato") or conteudo.get("tipo") or "", db.agora()),
    )

    if decisao == "ok":
        db.atualizar("UPDATE conteudos SET status = 'aprovado' WHERE id = ?", (conteudo_id,))
        for canal in canais:
            db.inserir(
                "INSERT INTO publicacoes (conteudo_id, canal, status, criado_em) "
                "VALUES (?, ?, 'na_fila', ?)",
                (conteudo_id, canal, db.agora()),
            )
        resumo = f"Peça aprovada para {len(canais)} canal(is)."
    else:
        db.atualizar("UPDATE conteudos SET status = 'ajuste' WHERE id = ?", (conteudo_id,))
        resumo = "Ajuste registrado; a próxima geração já usa esse histórico."
    db.registrar_evento("info", "aprovação", resumo)
    return {"ok": True, "resumo": resumo, "preferencias": preferencias()}


def preferencias() -> dict:
    """Lê o histórico e devolve o que o Marketron aprendeu."""
    _tabela()
    linhas = db.consultar("SELECT * FROM aprovacoes ORDER BY id DESC LIMIT 300")
    aprovados, recusados = {}, {}
    canais_ok, canais_nao = {}, {}
    for linha in linhas:
        formato = (linha.get("formato") or "geral").strip()
        if linha["decisao"] == "ok":
            aprovados[formato] = aprovados.get(formato, 0) + 1
            try:
                canais = json.loads(linha.get("canais") or "[]")
            except json.JSONDecodeError:
                canais = []
            for canal in canais:
                canais_ok[canal] = canais_ok.get(canal, 0) + 1
        else:
            recusados[formato] = recusados.get(formato, 0) + 1
    formatos = sorted(
        aprovados,
        key=lambda f: aprovados.get(f, 0) - recusados.get(f, 0),
        reverse=True,
    )
    canais = sorted(canais_ok, key=lambda c: canais_ok[c], reverse=True)
    total = len(linhas)
    if total == 0:
        leitura = "Ainda não há decisões registradas: aprove ou peça ajuste para o programa aprender."
    else:
        leitura = (
            f"{total} decisão(ões). Formato que mais agrada: "
            f"{formatos[0] if formatos else 'sem destaque'}; canal com mais aprovações: "
            f"{canais[0] if canais else 'sem destaque'}."
        )
    resultado = {
        "total": total,
        "formatos_preferidos": formatos[:5],
        "canais_preferidos": canais[:5],
        "aprovados": aprovados,
        "recusados": recusados,
        "leitura": leitura,
    }
    db.config_definir("preferencias", resultado)
    return resultado


def ordenar_formatos(tipos: list[str]) -> list[str]:
    """Reordena os formatos para começar pelos que mais recebem aprovação."""
    prefs = db.config_obter("preferencias") or {}
    ordem = prefs.get("formatos_preferidos") or []
    if not ordem:
        return tipos
    return sorted(tipos, key=lambda t: ordem.index(t) if t in ordem else len(ordem))
