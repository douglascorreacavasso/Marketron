import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from marketron.core import db, concorrencia_historico as h


class TesteHistoricoConcorrencia(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)/"teste.db"
        def conectar():
            c = sqlite3.connect(self.path)
            c.row_factory = sqlite3.Row
            c.execute("PRAGMA foreign_keys=ON")
            return c
        self.conectar=conectar
        with conectar() as con:
            con.executescript(db.ESQUEMA)
        p=patch.object(db,"conectar",side_effect=conectar)
        p.start()
        self.addCleanup(p.stop)

    def test_criar_e_registrar(self):
        ref=h.cadastrar({"nome":"Copo A","preco_ref":100})["id"]
        h.registrar(ref,{"preco_ref":80,"notas":"mesma unidade"})
        r=h.historico(ref)
        self.assertEqual(r["variacao_pct"],-20)
        self.assertEqual([o["preco"] for o in r["observacoes"]],[80,100])
        self.assertEqual(r["referencia"]["preco_ref"],80)

    def test_legado_preservado_sem_inventar_variacao(self):
        ref=db.inserir("INSERT INTO concorrentes(nome,preco_ref,atualizado_em) VALUES (?,?,?)",
                       ("Antigo",20,"2020-01-01"))
        self.assertEqual(h.historico(ref)["observacoes"][0]["origem"],"legado_nao_verificado")
        h.registrar(ref,{"preco_ref":30})
        r=h.historico(ref)
        self.assertEqual(r["observacoes"][1]["preco"],20)
        self.assertIsNone(r["variacao_pct"])
        h.registrar(ref,{"preco_ref":33})
        self.assertEqual(h.historico(ref)["variacao_pct"],10)

    def test_preco_ausente_nao_vira_zero(self):
        ref=h.cadastrar({"nome":"X","preco_ref":20})["id"]
        h.registrar(ref,{"preco_ref":None})
        h.registrar(ref,{"preco_ref":30})
        self.assertIsNone(h.historico(ref)["variacao_pct"])

    def test_invalidos_sem_escrita(self):
        ref=h.cadastrar({"nome":"X","preco_ref":10})["id"]
        for p in (0,-1,True,float("nan"),"20",10**500):
            with self.assertRaises(ValueError):
                h.registrar(ref,{"preco_ref":p})
        with self.assertRaises(ValueError):
            h.registrar(999,{"preco_ref":5})
        self.assertEqual(len(h.historico(ref)["observacoes"]),1)

    def test_referencias_isoladas(self):
        a=h.cadastrar({"nome":"A","preco_ref":10})["id"]
        b=h.cadastrar({"nome":"B","preco_ref":20})["id"]
        h.registrar(a,{"preco_ref":15})
        self.assertEqual(h.historico(b)["referencia"]["preco_ref"],20)
        self.assertEqual(len(h.historico(b)["observacoes"]),1)
