"""Servidor local: API JSON + interface, servida só em 127.0.0.1."""
from __future__ import annotations

import json
import mimetypes
import re
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .. import config
from ..core import db, regras
from ..core.guarda import Guarda
from ..motores import fichas, obter, todos


def _numero(valor, padrao=0):
    try:
        return int(valor)
    except (TypeError, ValueError):
        return padrao


def _texto(valor, padrao=""):
    return str(valor) if valor not in (None, "") else padrao


class Aplicacao:
    """Regras de negócio atrás da API; cada rota é uma função curta."""

    def __init__(self) -> None:
        db.inicializar()

    # ---------------------------------------------------------------- painel
    def inicio(self) -> dict:
        produtos = db.escalar("SELECT COUNT(*) FROM produtos")
        campanhas = db.escalar("SELECT COUNT(*) FROM campanhas WHERE status = 'ativa'")
        alcance = db.escalar(
            "SELECT COALESCE(SUM(alcance), 0) FROM metricas WHERE data >= date('now', '-30 day')"
        )
        cliques = db.escalar(
            "SELECT COALESCE(SUM(cliques), 0) FROM metricas WHERE data >= date('now', '-30 day')"
        )
        conversoes = db.escalar(
            "SELECT COALESCE(SUM(conversoes), 0) FROM metricas WHERE data >= date('now', '-30 day')"
        )
        por_canal = db.consultar(
            "SELECT canal, SUM(alcance) AS alcance, SUM(cliques) AS cliques FROM metricas "
            "WHERE data >= date('now', '-30 day') GROUP BY canal ORDER BY alcance DESC"
        )
        fila = db.consultar(
            "SELECT a.id, a.canal, a.quando, a.status, "
            "COALESCE(c.titulo, 'Planejamento de ' || a.canal) AS titulo FROM agenda a "
            "LEFT JOIN conteudos c ON c.id = a.conteudo_id ORDER BY datetime(a.quando) LIMIT 8"
        )
        execucoes = db.consultar(
            "SELECT motor, status, resumo, fim FROM motor_execucoes ORDER BY id DESC LIMIT 12"
        )
        return {
            "produtos": produtos,
            "campanhas_ativas": campanhas,
            "alcance_30d": alcance,
            "cliques_30d": cliques,
            "conversoes_30d": conversoes,
            "publicidade": 0.0,
            "canais": por_canal,
            "fila": fila,
            "execucoes": execucoes,
            "pausado": Guarda.pausado(),
            "modo_gratuito": Guarda.modo_gratuito(),
            "orcamento_mensal": Guarda.orcamento_mensal(),
            "nivel_automacao": db.config_obter("nivel_automacao", 1),
            "eventos": db.consultar("SELECT * FROM eventos ORDER BY id DESC LIMIT 10"),
        }

    # -------------------------------------------------------------- produtos
    def listar_produtos(self) -> dict:
        return {"produtos": db.consultar("SELECT * FROM produtos ORDER BY nome")}

    def salvar_produto(self, dados: dict) -> dict:
        identificador = _numero(dados.get("id"))
        campos = (
            _texto(dados.get("nome")), _texto(dados.get("categoria")),
            _texto(dados.get("descricao")), _texto(dados.get("publico")),
            float(dados.get("preco") or 0), _texto(dados.get("url")),
            _texto(dados.get("repositorio")), _texto(dados.get("tags")),
        )
        if not campos[0]:
            return {"erro": "Informe o nome do produto."}
        if identificador:
            db.atualizar(
                "UPDATE produtos SET nome=?, categoria=?, descricao=?, publico=?, preco=?, url=?, repositorio=?, tags=? WHERE id=?",
                campos + (identificador,),
            )
            return {"ok": True, "id": identificador}
        novo = db.inserir(
            "INSERT INTO produtos (nome, categoria, descricao, publico, preco, url, repositorio, tags, criado_em)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            campos + (db.agora(),),
        )
        return {"ok": True, "id": novo}

    def excluir_produto(self, identificador: int) -> dict:
        db.atualizar("DELETE FROM produtos WHERE id = ?", (identificador,))
        return {"ok": True}

    # ------------------------------------------------------------- campanhas
    def listar_campanhas(self) -> dict:
        return {"campanhas": db.consultar(
            "SELECT c.*, p.nome AS produto FROM campanhas c LEFT JOIN produtos p ON p.id = c.produto_id "
            "ORDER BY c.id DESC"
        )}

    def salvar_campanha(self, dados: dict) -> dict:
        identificador = _numero(dados.get("id"))
        valores = (
            _texto(dados.get("nome"), "Nova campanha"), _numero(dados.get("produto_id")) or None,
            _texto(dados.get("objetivo"), "alcance"), _texto(dados.get("status"), "planejada"),
            _numero(dados.get("nivel_automacao"), 1), float(dados.get("orcamento") or 0),
            _texto(dados.get("inicio")), _texto(dados.get("fim")),
        )
        if identificador:
            db.atualizar(
                "UPDATE campanhas SET nome=?, produto_id=?, objetivo=?, status=?, nivel_automacao=?, orcamento=?, inicio=?, fim=? WHERE id=?",
                valores + (identificador,),
            )
            return {"ok": True, "id": identificador}
        novo = db.inserir(
            "INSERT INTO campanhas (nome, produto_id, objetivo, status, nivel_automacao, orcamento, inicio, fim, criado_em)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            valores + (db.agora(),),
        )
        return {"ok": True, "id": novo}

    # -------------------------------------------------------------- conteúdo
    def listar_conteudos(self) -> dict:
        return {"conteudos": db.consultar(
            "SELECT c.*, p.nome AS produto FROM conteudos c LEFT JOIN produtos p ON p.id = c.produto_id "
            "ORDER BY c.id DESC LIMIT 60"
        )}

    def abrir_conteudo(self, identificador: int) -> dict:
        conteudo = db.um("SELECT * FROM conteudos WHERE id = ?", (identificador,))
        return {"conteudo": conteudo} if conteudo else {"erro": "Conteúdo não encontrado."}

    def aprovar_conteudo(self, identificador: int) -> dict:
        db.atualizar("UPDATE conteudos SET status = 'aprovado' WHERE id = ?", (identificador,))
        return {"ok": True}

    def estudio(self, dados: dict) -> dict:
        """Gera texto, arte e vídeo para um produto, em sequência."""
        produto_id = _numero(dados.get("produto_id")) or None
        tipos = dados.get("tipos") or ["post", "carrossel", "email"]
        contexto = {"produto_id": produto_id, "tipos": tipos, "quantidade": 1}
        resultados = {}
        redator = obter("M04")
        designer = obter("M05")
        videomaker = obter("M06")
        if redator:
            resultados["redator"] = redator.rodar(contexto)
        if designer and dados.get("com_arte", True):
            resultados["designer"] = designer.rodar(contexto)
        if videomaker and dados.get("com_video"):
            resultados["videomaker"] = videomaker.rodar(contexto)
        return {"ok": True, "resultados": resultados}

    # ------------------------------------------------------------- motores
    def listar_motores(self) -> dict:
        estado = {}
        for linha in db.consultar(
            "SELECT motor, status, resumo, fim FROM motor_execucoes ORDER BY id DESC"
        ):
            if linha["motor"] not in estado:
                estado[linha["motor"]] = linha
        return {"motores": [dict(ficha, ultima=estado.get(ficha["id"])) for ficha in fichas()]}

    def executar_motor(self, identificador: str, dados: dict) -> dict:
        motor = obter(identificador)
        if motor is None:
            return {"erro": f"Motor {identificador} não existe."}
        return motor.rodar(dados)

    # -------------------------------------------------------------- agenda
    def listar_estrategias(self) -> dict:
        return {"estrategias": db.consultar("SELECT * FROM estrategias ORDER BY pontuacao DESC")}

    def listar_agenda(self) -> dict:
        return {"agenda": db.consultar(
            "SELECT a.*, c.titulo, c.tipo FROM agenda a LEFT JOIN conteudos c ON c.id = a.conteudo_id "
            "ORDER BY datetime(a.quando) LIMIT 80"
        )}

    def criar_agenda(self, dados: dict) -> dict:
        quando = _texto(dados.get("quando"))
        if not quando:
            return {"erro": "Informe data e hora."}
        novo = db.inserir(
            "INSERT INTO agenda (campanha_id, conteudo_id, canal, quando, status, criado_em)"
            " VALUES (?, ?, ?, ?, 'planejado', ?)",
            (_numero(dados.get("campanha_id")) or None, _numero(dados.get("conteudo_id")) or None,
             _texto(dados.get("canal"), "Instagram"), quando, db.agora()),
        )
        return {"ok": True, "id": novo}

    # ------------------------------------------------------------- relatórios
    def relatorios(self) -> dict:
        return {
            "estatistico": db.um("SELECT saida FROM motor_execucoes WHERE motor='M16' ORDER BY id DESC LIMIT 1"),
            "radar": db.um("SELECT saida FROM motor_execucoes WHERE motor='M01' ORDER BY id DESC LIMIT 1"),
            "funil": db.um("SELECT saida FROM motor_execucoes WHERE motor='M14' ORDER BY id DESC LIMIT 1"),
            "fiscal": db.um("SELECT saida FROM motor_execucoes WHERE motor='M18' ORDER BY id DESC LIMIT 1"),
            "crm": db.um("SELECT saida FROM motor_execucoes WHERE motor='M13' ORDER BY id DESC LIMIT 1"),
            "ab": db.um("SELECT saida FROM motor_execucoes WHERE motor='M15' ORDER BY id DESC LIMIT 1"),
            "seo": db.um("SELECT saida FROM motor_execucoes WHERE motor='M10' ORDER BY id DESC LIMIT 1"),
            "eventos": db.consultar("SELECT * FROM eventos ORDER BY id DESC LIMIT 30"),
        }

    # -------------------------------------------------------------- regras
    def listar_regras(self) -> dict:
        return {"regras": db.consultar("SELECT * FROM regras ORDER BY prioridade, id")}

    def salvar_regra(self, dados: dict) -> dict:
        identificador = regras.salvar(
            _numero(dados.get("id")) or None,
            _texto(dados.get("nome"), "Nova regra"),
            json.dumps(dados.get("condicao") or {"campo": "ctr", "op": "<", "valor": 0.01},
                       ensure_ascii=False),
            _texto(dados.get("acao"), "testar_alternativa"),
            _numero(dados.get("prioridade"), 5),
            bool(dados.get("ativa", True)),
        )
        return {"ok": True, "id": identificador}

    def alternar_regra(self, identificador: int) -> dict:
        regras.alternar(identificador)
        return {"ok": True}

    # ------------------------------------------------------------- controle
    def parar(self) -> dict:
        Guarda.pausar("Interrupção geral acionada pela interface")
        return {"ok": True, "pausado": True}

    def retomar(self) -> dict:
        Guarda.retomar()
        return {"ok": True, "pausado": False}

    def obter_config(self) -> dict:
        return {
            "modo_gratuito": Guarda.modo_gratuito(),
            "orcamento_mensal": Guarda.orcamento_mensal(),
            "nivel_automacao": db.config_obter("nivel_automacao", 1),
            "modo_automatico": db.config_obter("modo_automatico", False),
            "pausado": Guarda.pausado(),
            "versao": config.VERSAO,
            "canais": config.CANAIS,
        }

    def salvar_config(self, dados: dict) -> dict:
        if "modo_gratuito" in dados:
            db.config_definir("modo_gratuito", bool(dados["modo_gratuito"]))
        if "orcamento_mensal" in dados:
            db.config_definir("orcamento_mensal", float(dados["orcamento_mensal"] or 0))
        if "nivel_automacao" in dados:
            db.config_definir("nivel_automacao", _numero(dados["nivel_automacao"], 1))
        if "modo_automatico" in dados:
            db.config_definir("modo_automatico", bool(dados["modo_automatico"]))
        return self.obter_config()

    # ------------------------------------------------------------- despacho
    def despachar(self, metodo: str, caminho: str, dados: dict) -> tuple[int, dict]:
        ident = r"(?P<id>\d+)"
        rotas = [
            ("GET", r"/api/inicio$", lambda m: self.inicio()),
            ("GET", r"/api/produtos$", lambda m: self.listar_produtos()),
            ("POST", r"/api/produtos$", lambda m: self.salvar_produto(dados)),
            ("DELETE", rf"/api/produtos/{ident}$", lambda m: self.excluir_produto(int(m["id"]))),
            ("GET", r"/api/campanhas$", lambda m: self.listar_campanhas()),
            ("POST", r"/api/campanhas$", lambda m: self.salvar_campanha(dados)),
            ("GET", r"/api/conteudos$", lambda m: self.listar_conteudos()),
            ("GET", rf"/api/conteudos/{ident}$", lambda m: self.abrir_conteudo(int(m["id"]))),
            ("POST", rf"/api/conteudos/{ident}/aprovar$", lambda m: self.aprovar_conteudo(int(m["id"]))),
            ("POST", r"/api/estudio$", lambda m: self.estudio(dados)),
            ("GET", r"/api/motores$", lambda m: self.listar_motores()),
            ("POST", r"/api/motores/(?P<id>M\d\d)/executar$",
             lambda m: self.executar_motor(m["id"], dados)),
            ("GET", r"/api/estrategias$", lambda m: self.listar_estrategias()),
            ("GET", r"/api/agenda$", lambda m: self.listar_agenda()),
            ("POST", r"/api/agenda$", lambda m: self.criar_agenda(dados)),
            ("GET", r"/api/relatorios$", lambda m: self.relatorios()),
            ("GET", r"/api/regras$", lambda m: self.listar_regras()),
            ("POST", r"/api/regras$", lambda m: self.salvar_regra(dados)),
            ("POST", rf"/api/regras/{ident}/alternar$", lambda m: self.alternar_regra(int(m["id"]))),
            ("POST", r"/api/parar$", lambda m: self.parar()),
            ("POST", r"/api/retomar$", lambda m: self.retomar()),
            ("GET", r"/api/config$", lambda m: self.obter_config()),
            ("POST", r"/api/config$", lambda m: self.salvar_config(dados)),
        ]
        for verbo, padrao, funcao in rotas:
            encontrado = re.match(padrao, caminho)
            if encontrado and verbo == metodo:
                try:
                    return 200, funcao(encontrado.groupdict())
                except Exception as erro:  # noqa: BLE001
                    db.registrar_evento("erro", "servidor", f"{caminho}: {erro}")
                    return 500, {"erro": str(erro)}
        return 404, {"erro": f"Rota inexistente: {metodo} {caminho}"}


class Manipulador(BaseHTTPRequestHandler):
    servidor_aplicacao: Aplicacao
    server_version = "Marketron/1.0"

    def log_message(self, formato, *args):  # silencia o log do http.server
        return

    def _enviar(self, status: int, corpo: bytes, tipo: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def _json(self, status: int, dados: dict) -> None:
        self._enviar(status, json.dumps(dados, ensure_ascii=False, default=str).encode("utf-8"),
                     "application/json; charset=utf-8")

    def do_GET(self):  # noqa: N802
        caminho = urllib.parse.urlparse(self.path).path
        if caminho.startswith("/api/"):
            status, dados = self.servidor_aplicacao.despachar("GET", caminho, {})
            return self._json(status, dados)
        if caminho.startswith("/saida/"):
            return self._arquivo(config.DIR_SAIDAS, caminho[len("/saida/"):])
        if caminho in ("/", ""):
            caminho = "/index.html"
        return self._arquivo(config.DIR_INTERFACE, caminho.lstrip("/"))

    def do_POST(self):  # noqa: N802
        caminho = urllib.parse.urlparse(self.path).path
        tamanho = int(self.headers.get("Content-Length") or 0)
        bruto = self.rfile.read(tamanho) if tamanho else b"{}"
        try:
            dados = json.loads(bruto or b"{}")
        except json.JSONDecodeError:
            dados = {}
        status, resposta = self.servidor_aplicacao.despachar("POST", caminho, dados)
        return self._json(status, resposta)

    def do_DELETE(self):  # noqa: N802
        caminho = urllib.parse.urlparse(self.path).path
        status, resposta = self.servidor_aplicacao.despachar("DELETE", caminho, {})
        return self._json(status, resposta)

    def _arquivo(self, raiz: Path, relativo: str) -> None:
        destino = (raiz / relativo).resolve()
        try:
            destino.relative_to(raiz.resolve())
        except ValueError:
            return self._json(403, {"erro": "Caminho inválido."})
        if not destino.is_file():
            return self._json(404, {"erro": "Arquivo não encontrado."})
        tipo = mimetypes.guess_type(str(destino))[0] or "application/octet-stream"
        return self._enviar(200, destino.read_bytes(), tipo)


def criar_servidor(porta: int = 8765) -> ThreadingHTTPServer:
    aplicacao = Aplicacao()
    manipulador = type("ManipuladorMarketron", (Manipulador,), {"servidor_aplicacao": aplicacao})
    servidor = ThreadingHTTPServer(("127.0.0.1", porta), manipulador)
    servidor.daemon_threads = True
    return servidor


def iniciar_em_segundo_plano(porta: int = 8765) -> tuple[ThreadingHTTPServer, threading.Thread]:
    servidor = criar_servidor(porta)
    linha = threading.Thread(target=servidor.serve_forever, daemon=True)
    linha.start()
    return servidor, linha
