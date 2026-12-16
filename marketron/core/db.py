"""Banco SQLite único, compartilhado por todos os motores do Marketron."""
from __future__ import annotations

import json
import random
import sqlite3
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable

from .. import config

ESQUEMA_VERSAO = 2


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
    sku TEXT,
    tipo TEXT DEFAULT 'produto',
    categoria TEXT,
    marca TEXT,
    descricao TEXT,
    publico TEXT,
    preco REAL DEFAULT 0,
    preco_promocional REAL DEFAULT 0,
    estoque INTEGER DEFAULT 0,
    link_compra TEXT,
    sites TEXT,
    tags TEXT,
    fotos TEXT,
    va_id INTEGER,
    origem TEXT DEFAULT 'local',
    criado_em TEXT,
    atualizado_em TEXT
);

CREATE TABLE IF NOT EXISTS concorrentes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    url TEXT,
    preco_ref REAL,
    notas TEXT,
    atualizado_em TEXT
);

CREATE TABLE IF NOT EXISTS concorrentes_observacoes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    concorrente_id INTEGER NOT NULL REFERENCES concorrentes(id) ON DELETE CASCADE,
    preco REAL,
    notas TEXT,
    observado_em TEXT,
    origem TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_concorrentes_observacoes ON concorrentes_observacoes(concorrente_id,id);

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

CREATE TABLE IF NOT EXISTS modelos_campanha (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    briefing TEXT NOT NULL,
    criado_em TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS briefings_campanha (
    campanha_id INTEGER PRIMARY KEY REFERENCES campanhas(id) ON DELETE CASCADE,
    modelo_id INTEGER REFERENCES modelos_campanha(id) ON DELETE SET NULL,
    briefing TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS conteudos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    campanha_id INTEGER REFERENCES campanhas(id) ON DELETE SET NULL,
    produto_id INTEGER REFERENCES produtos(id) ON DELETE SET NULL,
    tipo TEXT,
    formato TEXT,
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

# Colunas que a ficha do produto ganhou na versão 1.2 (baseada na ficha do
# Assistente de Vendas).
COLUNAS_PRODUTO = {
    "sku": "TEXT",
    "tipo": "TEXT DEFAULT 'produto'",
    "marca": "TEXT",
    "preco_promocional": "REAL DEFAULT 0",
    "estoque": "INTEGER DEFAULT 0",
    "link_compra": "TEXT",
    "sites": "TEXT",
    "fotos": "TEXT",
    "va_id": "INTEGER",
    "origem": "TEXT DEFAULT 'local'",
    "atualizado_em": "TEXT",
}

# Produtos de exemplo da versão 1.0: saem de cena quando o banco é atualizado.
EXEMPLOS_V1 = ("Artezão", "Origami", "NexSQL", "CIS")


def _colunas(tabela: str) -> set[str]:
    with conectar() as conexao:
        return {linha["name"] for linha in conexao.execute(f"PRAGMA table_info({tabela})")}


def _migrar() -> None:
    """Atualiza um banco da versão 1.0 sem perder o que o Douglas cadastrou."""
    existentes = _colunas("produtos")
    with conectar() as conexao:
        for nome, tipo in COLUNAS_PRODUTO.items():
            if nome not in existentes:
                conexao.execute(f"ALTER TABLE produtos ADD COLUMN {nome} {tipo}")
        if "conteudos" in {linha["name"] for linha in conexao.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}:
            if "formato" not in _colunas("conteudos"):
                conexao.execute("ALTER TABLE conteudos ADD COLUMN formato TEXT")
        # `url` da versão 1.0 vira o link de compra do produto.
        if "url" in existentes:
            conexao.execute("UPDATE produtos SET link_compra = url "
                            "WHERE (link_compra IS NULL OR link_compra = '') AND url IS NOT NULL AND url <> ''")
            try:
                conexao.execute("ALTER TABLE produtos DROP COLUMN url")
            except sqlite3.OperationalError:
                pass
        # Produto não tem repositório: o GitHub nunca fez parte da ficha.
        if "repositorio" in existentes:
            try:
                conexao.execute("ALTER TABLE produtos DROP COLUMN repositorio")
            except sqlite3.OperationalError:
                pass
        conexao.commit()

    if config_obter("esquema_versao", 1) < ESQUEMA_VERSAO:
        _limpar_exemplos_v1()
        _limpar_github()
        config_definir("esquema_versao", ESQUEMA_VERSAO)


def _limpar_exemplos_v1() -> None:
    """Remove só os quatro exemplos que eu mesmo semeei na versão 1.0."""
    marcas = ",".join("?" * len(EXEMPLOS_V1))
    linhas = consultar(
        f"SELECT id FROM produtos WHERE nome IN ({marcas}) AND (origem IS NULL OR origem = 'local')",
        EXEMPLOS_V1,
    )
    for linha in linhas:
        identificador = linha["id"]
        atualizar("DELETE FROM agenda WHERE conteudo_id IN "
                  "(SELECT id FROM conteudos WHERE produto_id = ?)", (identificador,))
        atualizar("DELETE FROM publicacoes WHERE conteudo_id IN "
                  "(SELECT id FROM conteudos WHERE produto_id = ?)", (identificador,))
        atualizar("DELETE FROM conteudos WHERE produto_id = ?", (identificador,))
        atualizar("DELETE FROM campanhas WHERE produto_id = ?", (identificador,))
        atualizar("DELETE FROM leads WHERE produto_id = ?", (identificador,))
        atualizar("DELETE FROM produtos WHERE id = ?", (identificador,))


def _limpar_github() -> None:
    """Tira o GitHub dos canais: ele não é plataforma de anúncio de produto."""
    atualizar("DELETE FROM metricas WHERE canal = 'GitHub'")
    atualizar("DELETE FROM desempenho_horario WHERE canal = 'GitHub'")
    for nome in ("Lançamento no GitHub", "Divulgação em comunidades"):
        atualizar("DELETE FROM estrategias WHERE nome = ?", (nome,))
    for titulo in ("Publicar em tópicos de ferramentas offline",
                   "Cadastrar como alternativa gratuita ao Canva",
                   "Artigo técnico sobre geração sem IA"):
        atualizar("DELETE FROM oportunidades WHERE titulo = ?", (titulo,))
    atualizar("DELETE FROM mencoes WHERE fonte = 'GitHub'")
    atualizar("DELETE FROM conteudos WHERE canal = 'GitHub'")


def _data(deslocamento: int) -> str:
    return (date.today() - timedelta(days=deslocamento)).isoformat()


def _semear_exemplo() -> None:
    if escalar("SELECT COUNT(*) FROM campanhas") > 0 or config_obter("dados_exemplo", False):
        return
    config_definir("dados_exemplo", True)
    aleatorio = random.Random(42)
    agora_txt = agora()

    # Produtos de vitrine (fictícios, como no modo aula): o catálogo de verdade
    # vem do Assistente de Vendas.
    produtos = [
        ("Capa de celular transparente", "CAPA-TRANS-01", "Acessório", "Genérico", 39.9, 29.9, 120,
         "https://shopee.com.br/", "Shopee", "capa,celular,proteção",
         "Capa anti-impacto com borda reforçada e película inclusa."),
        ("Fone bluetooth esportivo", "FONE-BT-02", "Áudio", "SoundFit", 129.9, 99.9, 45,
         "https://shopee.com.br/", "Shopee,Mercado Livre", "fone,bluetooth,esporte",
         "Fone sem fio com gancho de orelha, 6 horas de bateria e microfone."),
        ("Organizador de gaveta", "ORG-GAV-03", "Casa", "Lar Fácil", 49.9, 0, 80,
         "https://shopee.com.br/", "Shopee", "organizador,casa,gaveta",
         "Divisórias ajustáveis que cabem em gaveta padrão."),
        ("Relógio smart fitness", "SMART-04", "Tecnologia", "Pulse", 199.9, 159.9, 18,
         "https://mercadolivre.com.br/", "Mercado Livre,Shopee", "relógio,smart,saúde",
         "Conta passos, mede batimentos e avisa as notificações do celular."),
    ]
    ids_produtos: list[int] = []
    for nome, sku, categoria, marca, preco, promo, estoque, link, sites, tags, descricao in produtos:
        ids_produtos.append(inserir(
            "INSERT INTO produtos (nome, sku, tipo, categoria, marca, descricao, publico, preco,"
            " preco_promocional, estoque, link_compra, sites, tags, fotos, origem, criado_em, atualizado_em)"
            " VALUES (?, ?, 'produto', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '[]', 'exemplo', ?, ?)",
            (nome, sku, categoria, marca, descricao, "quem compra online",
             preco, promo, estoque, link, sites, tags, agora_txt, agora_txt),
        ))

    for nome, url, preco in [
        ("Loja de acessórios do centro", "https://shopee.com.br/", 0.0),
        ("Importadora vizinha", "https://mercadolivre.com.br/", 0.0),
        ("Perfil de ofertas", "https://instagram.com/", 0.0),
    ]:
        inserir(
            "INSERT INTO concorrentes (nome, url, preco_ref, notas, atualizado_em) VALUES (?, ?, ?, ?, ?)",
            (nome, url, preco, "Referência de preço e de formato de anúncio.", agora_txt),
        )

    campanhas = [
        ("Ofertas da semana", ids_produtos[0], "vendas", "ativa", 2, 0.0, _data(5), _data(-9)),
        ("Kit casa organizada", ids_produtos[2] if len(ids_produtos) > 2 else ids_produtos[0],
         "vendas", "planejada", 1, 0.0, _data(1), _data(-15)),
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
            (nome, email, 1 if indice % 3 else 0, "site" if indice % 2 else "shopee", "cliente", agora_txt),
        )

    for indice in range(6):
        inserir(
            "INSERT INTO leads (contato_id, produto_id, etapa, pontuacao, ultima_interacao, criado_em)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (indice + 1, ids_produtos[indice % len(ids_produtos)],
             ["novo", "contatado", "interessado", "negociando"][indice % 4],
             35 + indice * 9, agora_txt, agora_txt),
        )

    canais = ["Instagram", "Facebook", "TikTok", "Shopee", "WhatsApp Business"]
    bases = {"Instagram": 900, "Facebook": 420, "TikTok": 1300, "Shopee": 700, "WhatsApp Business": 240}
    for dias in range(60):
        for canal in canais:
            alcance = int(bases[canal] * aleatorio.uniform(0.6, 1.6) * (1 + (60 - dias) / 400))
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
        ("Novo produto sincronizado", '{"campo": "evento", "op": "==", "valor": "produto_novo"}', "preparar_campanha", 1),
        ("Link de compra quebrado", '{"campo": "link_quebrado", "op": "==", "valor": true}', "suspender_divulgacao", 1),
        ("Anúncio repetido", '{"campo": "similaridade", "op": ">=", "valor": 0.8}', "bloquear_publicacao", 1),
        ("Formato com poucos resultados", '{"campo": "ctr", "op": "<", "valor": 0.01}', "testar_alternativa", 3),
        ("Formato com bons resultados", '{"campo": "ctr", "op": ">=", "valor": 0.04}', "priorizar_formato", 3),
        ("Cota gratuita esgotada", '{"campo": "cota", "op": ">=", "valor": 1}', "adiar_tarefa", 2),
        ("API começou a cobrar", '{"campo": "custo_api", "op": ">", "valor": 0}', "bloquear_integracao", 1),
        ("Produto sem foto", '{"campo": "imagens", "op": "<=", "valor": 0}', "solicitar_material", 4),
        ("Contato retirou autorização", '{"campo": "consentimento", "op": "==", "valor": false}', "remover_email", 1),
        ("Plataforma alterou regras", '{"campo": "regras_plataforma", "op": "==", "valor": "mudou"}', "suspender_automacao", 1),
    ]
    for nome, condicao, acao, prioridade in regras:
        inserir(
            "INSERT INTO regras (nome, condicao, acao, prioridade, ativa, criado_em) VALUES (?, ?, ?, ?, 1, ?)",
            (nome, condicao, acao, prioridade, agora_txt),
        )

    estrategias = [
        ("Vídeo curto mostrando o produto em uso", "Antes e depois em 15 segundos, com a chamada e o link.", "TikTok,Instagram,YouTube", 90, 85, 68, 70, 100),
        ("Carrossel com prova e oferta", "Cinco cartões: problema, produto, prova, preço e chamada.", "Instagram,Facebook", 88, 75, 62, 85, 100),
        ("Oferta relâmpago no status", "Aviso curto para quem já comprou ou perguntou.", "WhatsApp Business,Telegram", 82, 45, 74, 90, 100),
        ("Foto de loja padronizada", "Fundo limpo, medida e selo, igual em todos os anúncios.", "Shopee,Mercado Livre", 86, 70, 80, 75, 100),
        ("Resposta a perguntas frequentes", "Transformar dúvidas reais em vídeos curtos.", "Instagram,TikTok", 78, 60, 55, 65, 100),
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
            "Formato do anúncio — capa de celular",
            1,
            "ctr",
            json.dumps([
                {"nome": "Feed quadrado", "exposicao": 1500, "cliques": 52, "conversoes": 3},
                {"nome": "Story e Reels", "exposicao": 1500, "cliques": 96, "conversoes": 7},
                {"nome": "Carrossel", "exposicao": 1500, "cliques": 88, "conversoes": 6},
                {"nome": "Foto de loja", "exposicao": 1500, "cliques": 40, "conversoes": 2},
                {"nome": "Vídeo horizontal", "exposicao": 1500, "cliques": 61, "conversoes": 4},
            ], ensure_ascii=False),
            "concluido",
            agora_txt,
        ),
    )

    for dias, categoria, descricao, valor in [
        (25, "domínio", "Renovação do domínio da loja", 40.0),
        (18, "energia", "Energia elétrica do mês", 120.0),
        (9, "internet", "Internet residencial", 99.9),
        (3, "equipamento", "Cabo HDMI", 34.9),
    ]:
        inserir(
            "INSERT INTO despesas (data, categoria, descricao, valor, tipo) VALUES (?, ?, ?, ?, 'despesa')",
            (_data(dias), categoria, descricao, valor),
        )

    for fonte, texto, sentimento, score in [
        ("Instagram", "Chegou rapidinho, a capa é firme mesmo!", "positivo", 0.8),
        ("Shopee", "O fone é bom, mas a embalagem veio amassada.", "neutro", 0.1),
        ("TikTok", "Vi o vídeo e comprei na hora.", "positivo", 0.7),
        ("WhatsApp Business", "Ainda não recebi o código de rastreio.", "negativo", -0.6),
        ("Facebook", "Alguém sabe se o organizador cabe em gaveta funda?", "neutro", 0.0),
    ]:
        inserir(
            "INSERT INTO mencoes (fonte, texto, sentimento, score, criado_em) VALUES (?, ?, ?, ?, ?)",
            (fonte, texto, sentimento, score, agora_txt),
        )

    for fonte, titulo, url, relevancia, esforco in [
        ("Shopee Live", "Fazer uma live de 20 minutos com os campeões de venda", "https://shopee.com.br/", 85, 3),
        ("Instagram", "Publicar três Reels por semana com o mesmo produto", "https://instagram.com/", 80, 2),
        ("WhatsApp", "Lista de transmissão só para quem autorizou", "https://web.whatsapp.com/", 75, 2),
        ("Mercado Livre", "Ajustar título e foto de capa do anúncio", "https://mercadolivre.com.br/", 70, 2),
        ("TikTok", "Testar áudio em alta com o produto em uso", "https://tiktok.com/", 65, 3),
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
        ("esquema_versao", ESQUEMA_VERSAO),
    ]:
        config_definir(chave, valor)


def inicializar(com_exemplo: bool = True) -> None:
    config.garantir_pastas()
    with conectar() as conexao:
        conexao.executescript(ESQUEMA)
        conexao.commit()
    _migrar()
    if com_exemplo:
        try:
            _semear_exemplo()
        except sqlite3.Error as erro:
            # Nunca impedir a abertura do programa por causa de dados de exemplo.
            try:
                registrar_evento("alerta", "banco", f"Dados de exemplo não carregados: {erro}")
            except sqlite3.Error:
                pass
    from . import produtos as _produtos  # campos de marketing do Marketron
    _produtos.migrar()
