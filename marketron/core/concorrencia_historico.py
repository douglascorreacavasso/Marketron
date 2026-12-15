"""Histórico local de observações comerciais, sem acesso externo."""
from __future__ import annotations

import math
from contextlib import closing
from . import db


def validar_observacao(dados):
    notas = dados.get("notas", "")
    preco = dados.get("preco_ref")
    if not isinstance(notas, str) or len(notas) > 1000:
        raise ValueError("Notas devem ter até 1000 caracteres.")
    if preco is not None and (type(preco) not in (int, float) or not 0 < preco <= 10**12
                              or not math.isfinite(preco)):
        raise ValueError("Informe um preço positivo ou deixe vazio.")
    return preco, notas.strip()


def _inserir(con, referencia, preco, notas, data, origem):
    return con.execute(
        "INSERT INTO concorrentes_observacoes (concorrente_id,preco,notas,observado_em,origem) VALUES (?,?,?,?,?)",
        (referencia, preco, notas, data, origem)).lastrowid


def cadastrar(dados):
    nome = dados.get("nome")
    if not isinstance(nome, str) or not nome.strip() or len(nome.strip()) > 160:
        raise ValueError("Informe um nome de referência de até 160 caracteres.")
    preco, notas = validar_observacao(dados)
    with closing(db.conectar()) as con, con:
        con.execute("BEGIN IMMEDIATE")
        agora = db.agora()
        referencia = con.execute(
            "INSERT INTO concorrentes (nome,preco_ref,notas,atualizado_em) VALUES (?,?,?,?)",
            (nome.strip(), preco, notas, agora)).lastrowid
        _inserir(con, referencia, preco, notas, agora, "manual")
    return {"ok": True, "id": referencia}


def registrar(referencia, dados):
    preco, notas = validar_observacao(dados)
    with closing(db.conectar()) as con, con:
        con.execute("BEGIN IMMEDIATE")
        anterior = con.execute("SELECT * FROM concorrentes WHERE id=?", (referencia,)).fetchone()
        if anterior is None:
            raise ValueError("Referência não encontrada.")
        # Cadastros antigos podem ter data de consulta, não data de observação.
        if not con.execute("SELECT 1 FROM concorrentes_observacoes WHERE concorrente_id=? LIMIT 1",
                           (referencia,)).fetchone():
            _inserir(con, referencia, anterior["preco_ref"], anterior["notas"],
                     anterior["atualizado_em"], "legado_nao_verificado")
        agora = db.agora()
        observacao = _inserir(con, referencia, preco, notas, agora, "manual")
        con.execute("UPDATE concorrentes SET preco_ref=?, notas=?, atualizado_em=? WHERE id=?",
                    (preco, notas, agora, referencia))
    return {"ok": True, "id": referencia, "observacao_id": observacao}


def resumir_historico(observacoes):
    # Comparação apenas entre as duas últimas observações manuais, sem
    # saltar um registro de preço indisponível ou usar dados legados.
    manuais = [o for o in observacoes if o["origem"] == "manual"]
    variacao = None
    if len(manuais) >= 2:
        atual, anterior = manuais[0]["preco"], manuais[1]["preco"]
        if atual is not None and anterior is not None and atual > 0 and anterior > 0:
            variacao = round((atual - anterior) / anterior * 100, 2)
    return {"observacoes_manuais": len(manuais), "variacao_pct": variacao}


def historico(referencia):
    ref = db.um("SELECT * FROM concorrentes WHERE id=?", (referencia,))
    if ref is None:
        raise ValueError("Referência não encontrada.")
    observacoes = db.consultar(
        "SELECT * FROM concorrentes_observacoes WHERE concorrente_id=? ORDER BY id DESC LIMIT 100",
        (referencia,))
    if not observacoes:
        observacoes = [{"id": None, "concorrente_id": referencia, "preco": ref["preco_ref"],
                        "notas": ref["notas"], "observado_em": ref["atualizado_em"],
                        "origem": "legado_nao_verificado"}]
    return {"ok": True, "referencia": ref, "observacoes": observacoes,
            **resumir_historico(observacoes), "limite": 100,
            "aviso": "Variação nominal entre registros manuais; confirme mesmas condições. Datas legadas não verificadas."}
