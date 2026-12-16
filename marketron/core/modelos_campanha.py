"""Biblioteca local de modelos orgânicos; campanhas recebem uma cópia independente."""
from __future__ import annotations

import json
from contextlib import closing
from .. import config
from . import db

OBJETIVOS = ("vendas", "alcance", "cliques", "seguidores")
DIAS = (1, 2, 3, 4, 5, 6)


def validar_briefing(dados):
    if not isinstance(dados, dict):
        raise ValueError("Briefing inválido.")
    resultado = {}
    for campo, limite in (("publico", 500), ("mensagem", 1000), ("restricoes", 500)):
        valor = dados.get(campo, "")
        if not isinstance(valor, str) or len(valor) > limite:
            raise ValueError(f"{campo}: máximo de {limite} caracteres.")
        resultado[campo] = valor.strip()
    if not resultado["publico"] or not resultado["mensagem"]:
        raise ValueError("Informe público e mensagem da campanha.")
    objetivo = dados.get("objetivo", "alcance")
    if objetivo not in OBJETIVOS:
        raise ValueError("Objetivo inválido.")
    canais = dados.get("canais")
    if not isinstance(canais, list) or not 1 <= len(canais) <= 4 or any(
            not isinstance(c, str) or c not in config.CANAIS for c in canais):
        raise ValueError("Escolha de 1 a 4 canais válidos.")
    if len(set(canais)) != len(canais):
        raise ValueError("Não repita canais.")
    frequencia = dados.get("frequencia", 3)
    if type(frequencia) is not int or frequencia not in DIAS:
        raise ValueError("Frequência deve ser de 1 a 6 dias por semana.")
    resultado.update(objetivo=objetivo, canais=canais, frequencia=frequencia)
    return resultado


def _json(dados):
    return json.dumps(dados, ensure_ascii=False, sort_keys=True)


def listar():
    return [{**r, "briefing": json.loads(r["briefing"])}
            for r in db.consultar("SELECT * FROM modelos_campanha ORDER BY nome,id")]


def criar(dados):
    nome = dados.get("nome")
    if not isinstance(nome, str) or not nome.strip() or len(nome.strip()) > 90:
        raise ValueError("Nome do modelo deve ter até 90 caracteres.")
    briefing = validar_briefing(dados)
    identificador = db.inserir(
        "INSERT INTO modelos_campanha(nome,briefing,criado_em) VALUES (?,?,?)",
        (nome.strip(), _json(briefing), db.agora()))
    return {"ok": True, "id": identificador}


def aplicar(modelo_id, dados):
    produto_id = dados.get("produto_id")
    if type(produto_id) is not int or produto_id <= 0:
        raise ValueError("Selecione um produto.")
    nome = dados.get("nome")
    if not isinstance(nome, str) or not nome.strip() or len(nome.strip()) > 90:
        raise ValueError("Informe o nome da nova campanha (até 90 caracteres).")
    with closing(db.conectar()) as con, con:
        con.execute("BEGIN IMMEDIATE")
        modelo = con.execute("SELECT * FROM modelos_campanha WHERE id=?", (modelo_id,)).fetchone()
        if modelo is None:
            raise ValueError("Modelo inexistente.")
        if not con.execute("SELECT id FROM produtos WHERE id=?", (produto_id,)).fetchone():
            raise ValueError("Produto inexistente.")
        briefing = validar_briefing(json.loads(modelo["briefing"]))
        identificador = con.execute(
            "INSERT INTO campanhas(nome,produto_id,objetivo,status,nivel_automacao,orcamento,criado_em) "
            "VALUES (?,?,?,'planejada',1,0,?)",
            (nome.strip(), produto_id, briefing["objetivo"], db.agora())).lastrowid
        con.execute("INSERT INTO briefings_campanha(campanha_id,modelo_id,briefing) VALUES (?,?,?)",
                    (identificador,modelo_id,_json(briefing)))
    return {"ok": True, "id": identificador, "briefing": briefing}


def briefing_da_campanha(campanha_id):
    if campanha_id is None:
        return None
    linha = db.um("SELECT briefing FROM briefings_campanha WHERE campanha_id=?", (campanha_id,))
    return validar_briefing(json.loads(linha["briefing"])) if linha else None
