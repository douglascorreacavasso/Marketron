"""Banco SQLite único, compartilhado por todos os motores do Marketron."""
from __future__ import annotations

import json
import random
import sqlite3
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable

from .. import config


def agora() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def conectar() -> sqlite3.Connection:
    config.DIR_DADOS.mkdir(parents=True, exist_ok=True)
    conexao = sqlite3.connect(config.BANCO, timeout=30)
    conexao.row_factory = sqlite3.Row
    conexao.execute("PRAGMA journal_mode=WAL")
    conexao.execute("PRAGMA foreign_keys=ON")
    return conexao


def consultar(sql: str, parametros: Iterable[Any] = ()) -> list[dict]:
    with conectar() as conexao:
        linhas = conexao.execute(sql, tuple(parametros)).fetchall()
    return [dict(linha) for linha in linhas]


def um(sql: str, parametros: Iterable[Any] = ()) -> dict | None:
    linhas = consultar(sql, parametros)
    return linhas[0] if linhas else None


def escalar(sql: str, parametros: Iterable[Any] = (), padrao: Any = 0) -> Any:
    with conectar() as conexao:
        linha = conexao.execute(sql, tuple(parametros)).fetchone()
    if linha is None or linha[0] is None:
        return padrao
    return linha[0]


def inserir(sql: str, parametros: Iterable[Any] = ()) -> int:
    with conectar() as conexao:
        cursor = conexao.execute(sql, tuple(parametros))
        identificador = int(cursor.lastrowid or 0)
        conexao.commit()
    return identificador


def atualizar(sql: str, parametros: Iterable[Any] = ()) -> int:
    with conectar() as conexao:
        cursor = conexao.execute(sql, tuple(parametros))
        conexao.commit()
        return cursor.rowcount


def config_obter(chave: str, padrao: Any = None) -> Any:
    linha = um("SELECT valor FROM configuracao WHERE chave = ?", (chave,))
    if linha is None:
        return padrao
    try:
        return json.loads(linha["valor"])
    except (TypeError, json.JSONDecodeError):
        return linha["valor"]


def config_definir(chave: str, valor: Any) -> None:
    texto = json.dumps(valor, ensure_ascii=False)
    if um("SELECT chave FROM configuracao WHERE chave = ?", (chave,)):
        atualizar("UPDATE configuracao SET valor = ? WHERE chave = ?", (texto, chave))
    else:
        inserir("INSERT INTO configuracao (chave, valor) VALUES (?, ?)", (chave, texto))


def registrar_evento(nivel: str, origem: str, mensagem: str) -> int:
    return inserir(
        "INSERT INTO eventos (nivel, origem, mensagem, criado_em) VALUES (?, ?, ?, ?)",
        (nivel, origem, mensagem, agora()),
    )


ESQUEMA = """
CREATE TABLE IF NOT EXISTS configuracao (
    chave TEXT PRIMARY KEY,
    valor TEXT
);

CREATE TABLE IF NOT EXISTS produtos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    categoria TEXT,
    descricao TEXT,
    publico TEXT,
    preco REAL DEFAULT 0,
    url TEXT,
    repositorio TEXT,
    tags TEXT,
    imagens TEXT,
    criado_em TEXT
);

CREATE TABLE IF NOT EXISTS concorrentes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    url TEXT,
    preco_ref REAL,
    notas TEXT,
    atualizado_em TEXT
);

CREATE TABLE IF NOT EXISTS campanhas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    produto_id INTEGER REFERENCES produtos(id) ON DELETE SET NULL,
    objetivo TEXT,
    status TEXT DEFAULT 'planejada',
    nivel_automacao INTEGER DEFAULT 1,
    orcamento REAL DEFAULT 0,
    inicio TEXT,
    fim TEXT,
    criado_em TEXT
);

CREATE TABLE IF NOT EXISTS conteudos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    campanha_id INTEGER REFERENCES campanhas(id) ON DELETE SET NULL,
    produto_id INTEGER REFERENCES produtos(id) ON DELETE SET NULL,
    tipo TEXT,
    titulo TEXT,
    corpo TEXT,
    canal TEXT,
    arquivo TEXT,
    status TEXT DEFAULT 'rascunho',
    pontuacao REAL DEFAULT 0,
    meta TEXT,
    criado_em TEXT
);

CREATE TABLE IF NOT EXISTS publicacoes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conteudo_id INTEGER REFERENCES conteudos(id) ON DELETE CASCADE,
    canal TEXT,
    agendado_para TEXT,
    publicado_em TEXT,
    status TEXT DEFAULT 'na_fila',
    resultado TEXT,
    criado_em TEXT
);

CREATE TABLE IF NOT EXISTS contatos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT,
    email TEXT,
    consentimento INTEGER DEFAULT 0,
    origem TEXT,
    tags TEXT,
    criado_em TEXT
);

CREATE TABLE IF NOT EXISTS leads (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    contato_id INTEGER REFERENCES contatos(id) ON DELETE CASCADE,
    produto_id INTEGER REFERENCES produtos(id) ON DELETE SET NULL,
    etapa TEXT DEFAULT 'novo',
    pontuacao REAL DEFAULT 0,
    ultima_interacao TEXT,
    criado_em TEXT
);

CREATE TABLE IF NOT EXISTS estrategias (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    descricao TEXT,
    canais TEXT,
    relevancia REAL DEFAULT 0,
    alcance REAL DEFAULT 0,
    historico REAL DEFAULT 0,
    facilidade REAL DEFAULT 0,
    seguranca REAL DEFAULT 100,
    pontuacao REAL DEFAULT 0,
    criado_em TEXT
);

CREATE TABLE IF NOT EXISTS regras (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    condicao TEXT,
    acao TEXT,
    prioridade INTEGER DEFAULT 5,
    ativa INTEGER DEFAULT 1,
    criado_em TEXT
);

CREATE TABLE IF NOT EXISTS experimentos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    campanha_id INTEGER REFERENCES campanhas(id) ON DELETE SET NULL,
    metrica TEXT DEFAULT 'ctr',
    variantes TEXT,
    status TEXT DEFAULT 'em_andamento',
    resultado TEXT,
    criado_em TEXT
);

CREATE TABLE IF NOT EXISTS metricas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conteudo_id INTEGER REFERENCES conteudos(id) ON DELETE SET NULL,
    canal TEXT,
    data TEXT,
    hora INTEGER,
    alcance INTEGER DEFAULT 0,
    cliques INTEGER DEFAULT 0,
    conversoes INTEGER DEFAULT 0,
    gasto REAL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS desempenho_horario (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    canal TEXT,
    dia_semana INTEGER,
    hora INTEGER,
    alcance_medio REAL,
    cliques_medios REAL
);

CREATE TABLE IF NOT EXISTS despesas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    data TEXT,
    categoria TEXT,
    descricao TEXT,
    valor REAL,
    tipo TEXT DEFAULT 'despesa'
);

CREATE TABLE IF NOT EXISTS motor_execucoes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    motor TEXT,
    inicio TEXT,
    fim TEXT,
    status TEXT,
    resumo TEXT,
    saida TEXT
);

CREATE TABLE IF NOT EXISTS agenda (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    campanha_id INTEGER REFERENCES campanhas(id) ON DELETE SET NULL,
    conteudo_id INTEGER REFERENCES conteudos(id) ON DELETE SET NULL,
    canal TEXT,
    quando TEXT,
    status TEXT DEFAULT 'planejado',
    criado_em TEXT
);

CREATE TABLE IF NOT EXISTS oportunidades (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fonte TEXT,
    titulo TEXT,
    url TEXT,
    relevancia REAL DEFAULT 0,
    esforco INTEGER DEFAULT 3,
    gratuito INTEGER DEFAULT 1,
    status TEXT DEFAULT 'nova',
    criado_em TEXT
);

CREATE TABLE IF NOT EXISTS mencoes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fonte TEXT,
    texto TEXT,
    sentimento TEXT,
    score REAL DEFAULT 0,
    criado_em TEXT
);

CREATE TABLE IF NOT EXISTS eventos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nivel TEXT,
    origem TEXT,
    mensagem TEXT,
    criado_em TEXT
);
"""


def _data(deslocamento: int) -> str:
    return (date.today() - timedelta(days=deslocamento)).isoformat()


def _semear_exemplo() -> None:
    if escalar("SELECT COUNT(*) FROM produtos") > 0:
        return
    aleatorio = random.Random(42)
    agora_txt = agora()

    produtos = [
        ("Artezão", "Artesanato digital", "Editor de peças artesanais com biblioteca de moldes e cálculo de materiais.", "Artesãos e pequenos ateliês", 0.0, "", "", "artesanato,editor,offline"),
        ("Origami", "Design de papel", "Gerador de padrões e instruções de origami a partir de uma foto.", "Educadores e criativos", 0.0, "", "", "origami,educação,design"),
        ("NexSQL", "Dados", "Cliente SQL local com análise visual e exportação de relatórios.", "Analistas e desenvolvedores", 0.0, "", "", "sql,dados,relatórios"),
        ("CIS", "Web", "Clonador de sites para estudo e reconstrução de páginas.", "Desenvolvedores e estudantes", 0.0, "", "", "web,clonagem,estudo"),
    ]
    for nome, categoria, descricao, publico, preco, url, repositorio, tags in produtos:
        inserir(
            "INSERT INTO produtos (nome, categoria, descricao, publico, preco, url, repositorio, tags, criado_em)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (nome, categoria, descricao, publico, preco, url, repositorio, tags, agora_txt),
        )

    for nome, url, preco in [
        ("Canva", "https://www.canva.com", 0.0),
        ("Buffer", "https://buffer.com", 6.0),
        ("Mailchimp", "https://mailchimp.com", 13.0),
    ]:
        inserir(
            "INSERT INTO concorrentes (nome, url, preco_ref, notas, atualizado_em) VALUES (?, ?, ?, ?, ?)",
            (nome, url, preco, "Referência de mercado (mensal, em dólar).", agora_txt),
        )

    campanhas = [
        ("Lançamento do Artezão", 1, "downloads", "ativa", 2, 0.0, _data(10), _data(-20)),
        ("Série Origami para professores", 2, "alcance", "planejada", 1, 0.0, _data(2), _data(-30)),
    ]
    for nome, produto_id, objetivo, status, nivel, orcamento, inicio, fim in campanhas:
        inserir(
            "INSERT INTO campanhas (nome, produto_id, objetivo, status, nivel_automacao, orcamento, inicio, fim, criado_em)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (nome, produto_id, objetivo, status, nivel, orcamento, inicio, fim, agora_txt),
        )

    nomes = ["Ana Lima", "Bruno Sá", "Carla Dias", "Diego Rocha", "Elisa Prado",
             "Fábio Nunes", "Gabi Reis", "Hugo Melo", "Inês Costa", "João Vaz",
             "Karen Alves", "Lucas Freitas"]
    for indice, nome in enumerate(nomes):
        email = nome.lower().replace(" ", ".").replace("á", "a").replace("ã", "a").replace("é", "e").replace("í", "i").replace("ó", "o").replace("ú", "u") + "@exemplo.com.br"
        inserir(
            "INSERT INTO contatos (nome, email, consentimento, origem, tags, criado_em) VALUES (?, ?, ?, ?, ?, ?)",
            (nome, email, 1 if indice % 3 else 0, "site" if indice % 2 else "github", "newsletter", agora_txt),
        )

    for indice in range(6):
        inserir(
            "INSERT INTO leads (contato_id, produto_id, etapa, pontuacao, ultima_interacao, criado_em)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (indice + 1, (indice % 4) + 1, ["novo", "contatado", "interessado", "negociando"][indice % 4],
             35 + indice * 9, agora_txt, agora_txt),
        )

    canais = ["Instagram", "LinkedIn", "YouTube", "Telegram", "GitHub"]
    for dias in range(60):
        for canal in canais:
            base = {"Instagram": 900, "LinkedIn": 420, "YouTube": 300, "Telegram": 240, "GitHub": 180}[canal]
            alcance = int(base * aleatorio.uniform(0.6, 1.6) * (1 + (60 - dias) / 400))
            ctr = aleatorio.uniform(0.015, 0.06)
            cliques = int(alcance * ctr)
            conversoes = int(cliques * aleatorio.uniform(0.01, 0.05))
            inserir(
                "INSERT INTO metricas (canal, data, hora, alcance, cliques, conversoes, gasto)"
                " VALUES (?, ?, ?, ?, ?, ?, 0)",
                (canal, _data(dias), aleatorio.choice([9, 12, 18, 20]), alcance, cliques, conversoes),
            )

    for canal in canais:
        for dia in range(7):
            for hora in (9, 12, 18, 20):
                fator = 1.0 + (0.35 if hora == 20 else 0.15 if hora == 12 else 0.0) + (0.1 if dia in (1, 2) else 0.0)
                inserir(
                    "INSERT INTO desempenho_horario (canal, dia_semana, hora, alcance_medio, cliques_medios)"
                    " VALUES (?, ?, ?, ?, ?)",
                    (canal, dia, hora, 800 * fator, 800 * fator * 0.035),
                )

    regras = [
        ("Novo lançamento disponível", '{"campo": "evento", "op": "==", "valor": "novo_lancamento"}', "preparar_campanha", 1),
        ("Link de download quebrado", '{"campo": "link_quebrado", "op": "==", "valor": true}', "suspender_divulgacao", 1),
        ("Conteúdo repetido", '{"campo": "similaridade", "op": ">=", "valor": 0.8}', "bloquear_publicacao", 1),
        ("Estratégia com poucos resultados", '{"campo": "ctr", "op": "<", "valor": 0.01}', "testar_alternativa", 3),
        ("Estratégia com bons resultados", '{"campo": "ctr", "op": ">=", "valor": 0.04}', "priorizar_formato", 3),
        ("Cota gratuita esgotada", '{"campo": "cota", "op": ">=", "valor": 1}', "adiar_tarefa", 2),
        ("API começou a cobrar", '{"campo": "custo_api", "op": ">", "valor": 0}', "bloquear_integracao", 1),
        ("Produto sem imagens", '{"campo": "imagens", "op": "<=", "valor": 0}', "solicitar_material", 4),
        ("Contato retirou autorização", '{"campo": "consentimento", "op": "==", "valor": false}', "remover_email", 1),
        ("Plataforma alterou regras", '{"campo": "regras_plataforma", "op": "==", "valor": "mudou"}', "suspender_automacao", 1),
    ]
    for nome, condicao, acao, prioridade in regras:
        inserir(
            "INSERT INTO regras (nome, condicao, acao, prioridade, ativa, criado_em) VALUES (?, ?, ?, ?, 1, ?)",
            (nome, condicao, acao, prioridade, agora_txt),
        )

    estrategias = [
        ("Conteúdo educativo semanal", "Artigo + carrossel apontando para o produto.", "Site próprio,LinkedIn,Instagram", 90, 75, 68, 85, 100),
        ("Demonstração em vídeo curto", "Vídeo de 30s mostrando o uso real.", "YouTube,TikTok,Instagram", 88, 80, 55, 60, 100),
        ("Divulgação em comunidades", "Participação útil em fóruns e diretórios.", "GitHub,Reddit,DEV Community", 82, 65, 70, 55, 100),
        ("Newsletter de novidades", "Resumo mensal para contatos autorizados.", "E-mail", 70, 45, 80, 90, 100),
        ("Lançamento no GitHub", "Campanha a partir das notas da versão.", "GitHub,Telegram,LinkedIn", 86, 60, 72, 80, 100),
    ]
    for nome, descricao, canais_txt, relevancia, alcance_v, historico, facilidade, seguranca in estrategias:
        pontuacao = round(relevancia * 0.35 + alcance_v * 0.25 + historico * 0.2 + facilidade * 0.1 + seguranca * 0.1, 1)
        inserir(
            "INSERT INTO estrategias (nome, descricao, canais, relevancia, alcance, historico, facilidade, seguranca, pontuacao, criado_em)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (nome, descricao, canais_txt, relevancia, alcance_v, historico, facilidade, seguranca, pontuacao, agora_txt),
        )

    inserir(
        "INSERT INTO experimentos (nome, campanha_id, metrica, variantes, status, criado_em) VALUES (?, ?, ?, ?, ?, ?)",
        (
            "Formato do anúncio — Artezão",
            1,
            "ctr",
            json.dumps([
                {"nome": "Banner", "exposicao": 1500, "cliques": 52, "conversoes": 3},
                {"nome": "Vídeo", "exposicao": 1500, "cliques": 96, "conversoes": 7},
                {"nome": "Tutorial", "exposicao": 1500, "cliques": 88, "conversoes": 6},
                {"nome": "Artigo", "exposicao": 1500, "cliques": 40, "conversoes": 2},
                {"nome": "Carrossel", "exposicao": 1500, "cliques": 61, "conversoes": 4},
            ], ensure_ascii=False),
            "concluido",
            agora_txt,
        ),
    )

    for dias, categoria, descricao, valor in [
        (25, "domínio", "Renovação do domínio do site", 40.0),
        (18, "energia", "Energia elétrica do mês", 120.0),
        (9, "internet", "Internet residencial", 99.9),
        (3, "equipamento", "Cabo HDMI", 34.9),
    ]:
        inserir(
            "INSERT INTO despesas (data, categoria, descricao, valor, tipo) VALUES (?, ?, ?, ?, 'despesa')",
            (_data(dias), categoria, descricao, valor),
        )

    for fonte, texto, sentimento, score in [
        ("GitHub", "O Artezão salvou meu ateliê, muito bom!", "positivo", 0.8),
        ("Instagram", "Gostei do tutorial, mas faltou exemplo prático.", "neutro", 0.1),
        ("YouTube", "O programa travou ao exportar o PDF.", "negativo", -0.7),
        ("LinkedIn", "Excelente iniciativa de software nacional.", "positivo", 0.9),
        ("Telegram", "Alguém sabe se o NexSQL abre arquivos grandes?", "neutro", 0.0),
    ]:
        inserir(
            "INSERT INTO mencoes (fonte, texto, sentimento, score, criado_em) VALUES (?, ?, ?, ?, ?)",
            (fonte, texto, sentimento, score, agora_txt),
        )

    for fonte, titulo, url, relevancia, esforco in [
        ("GitHub Topics", "Publicar em tópicos de ferramentas offline", "https://github.com/topics", 85, 2),
        ("AlternativeTo", "Cadastrar como alternativa gratuita ao Canva", "https://alternativeto.net", 80, 3),
        ("DEV Community", "Artigo técnico sobre geração sem IA", "https://dev.to", 75, 3),
        ("Product Hunt", "Apresentação do Marketron", "https://www.producthunt.com", 70, 4),
        ("Reddit", "r/opensource — divulgação permitida", "https://www.reddit.com/r/opensource", 60, 3),
    ]:
        inserir(
            "INSERT INTO oportunidades (fonte, titulo, url, relevancia, esforco, gratuito, status, criado_em)"
            " VALUES (?, ?, ?, ?, ?, 1, 'nova', ?)",
            (fonte, titulo, url, relevancia, esforco, agora_txt),
        )

    for chave, valor in [
        ("modo_automatico", False),
        ("modo_gratuito", True),
        ("orcamento_mensal", 0.0),
        ("pausado", False),
        ("nivel_automacao", 1),
        ("esquema_versao", 1),
    ]:
        config_definir(chave, valor)


def inicializar(com_exemplo: bool = True) -> None:
    config.garantir_pastas()
    with conectar() as conexao:
        conexao.executescript(ESQUEMA)
        conexao.commit()
    if com_exemplo:
        _semear_exemplo()
