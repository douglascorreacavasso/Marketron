"""Regressões da aprovação e fila local, sem publicação externa."""
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from marketron.core import aprovacao, db


class TesteAprovacaoFila(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        arquivo = Path(self.tmp.name) / "teste.sqlite"
        def conectar():
            c = sqlite3.connect(arquivo, timeout=10)
            c.row_factory = sqlite3.Row
            return c
        self.patcher = patch.object(db, "conectar", conectar)
        self.patcher.start()
        self.addCleanup(self.patcher.stop)
        with conectar() as c:
            c.executescript(db.ESQUEMA)
        self.id = db.inserir("INSERT INTO conteudos(tipo, formato, titulo) VALUES (?,?,?)",
                             ("imagem", "feed", "Teste"))

    def test_aprovacao_repetida_nao_duplica_fila_nem_historico(self):
        a = aprovacao.registrar(self.id, "ok", canais=["Instagram", "Instagram"])
        b = aprovacao.registrar(self.id, "ok", canais=["Instagram"])
        self.assertEqual((a["criadas"], b["criadas"]), (1, 0))
        self.assertEqual(db.escalar("SELECT COUNT(*) FROM publicacoes"), 1)
        self.assertEqual(db.escalar("SELECT COUNT(*) FROM aprovacoes"), 1)

    def test_ajuste_cancela_pendentes_mas_preserva_publicadas(self):
        aprovacao.registrar(self.id, "ok", canais=["Instagram", "Facebook"])
        db.atualizar("UPDATE publicacoes SET status='publicado' WHERE canal='Facebook'")
        r = aprovacao.registrar(self.id, "ajuste", "Corrigir texto")
        self.assertEqual(r["canceladas"], 1)
        estados = {x["canal"]: x["status"] for x in db.consultar("SELECT canal,status FROM publicacoes")}
        self.assertEqual(estados, {"Instagram": "cancelado", "Facebook": "publicado"})
        novo = aprovacao.registrar(self.id, "ok", canais=["Instagram", "Facebook"])
        self.assertEqual(novo["criadas"], 1)

    def test_canal_invalido_nao_modifica_conteudo(self):
        self.assertIn("erro", aprovacao.registrar(self.id, "ok", canais=["desconhecido"]))
        self.assertEqual(db.um("SELECT status FROM conteudos WHERE id=?", (self.id,))["status"], "rascunho")
        self.assertEqual(db.escalar("SELECT COUNT(*) FROM publicacoes"), 0)
