import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from marketron.core import db, modelos_campanha as m
from marketron.motores.m03_estrategia import Estrategia


class TesteModelosCampanha(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path=Path(tmp.name)/"teste.db"
        def conectar():
            con=sqlite3.connect(path)
            con.row_factory=sqlite3.Row
            con.execute("PRAGMA foreign_keys=ON")
            return con
        with conectar() as con:
            con.executescript(db.ESQUEMA)
        p=patch.object(db,"conectar",side_effect=conectar)
        p.start()
        self.addCleanup(p.stop)
        self.produto=db.inserir("INSERT INTO produtos(nome) VALUES (?)",("Copo",))
        self.modelo={"nome":"Demonstração","publico":"Pessoas buscando copos","mensagem":"Mostrar o material",
                     "restricoes":"Não inventar resistência","canais":["YouTube"],"frequencia":3,"objetivo":"alcance"}

    def test_modelo_reutilizavel_e_copia(self):
        modelo=m.criar(self.modelo)["id"]
        a=m.aplicar(modelo,{"produto_id":self.produto,"nome":"Campanha A"})["id"]
        b=m.aplicar(modelo,{"produto_id":self.produto,"nome":"Campanha B"})["id"]
        self.assertNotEqual(a,b)
        db.atualizar("DELETE FROM modelos_campanha WHERE id=?",(modelo,))
        self.assertEqual(m.briefing_da_campanha(a)["publico"],self.modelo["publico"])
        self.assertEqual(db.um("SELECT orcamento,nivel_automacao FROM campanhas WHERE id=?",(b,)),
                         {"orcamento":0.0,"nivel_automacao":1})

    def test_validacao(self):
        for alteracao in ({"canais":[]},{"canais":["YouTube","YouTube"]},{"frequencia":0},
                          {"frequencia":True},{"publico":""},{"objetivo":"inventado"}):
            with self.assertRaises(ValueError):
                m.criar(dict(self.modelo,**alteracao))
        self.assertEqual(m.listar(),[])

    def test_produto_inexistente_nao_cria(self):
        modelo=m.criar(self.modelo)["id"]
        with self.assertRaises(ValueError):
            m.aplicar(modelo,{"produto_id":999,"nome":"Inválida"})
        self.assertEqual(db.escalar("SELECT COUNT(*) FROM campanhas"),0)

    def test_plano_usa_frequencia_e_canais(self):
        modelo=m.criar(self.modelo)["id"]
        c=m.aplicar(modelo,{"produto_id":self.produto,"nome":"Campanha"})["id"]
        previa=Estrategia().executar({"campanha_id":c,"somente_previa":True})
        self.assertEqual(len(previa["plano"]),3)
        self.assertTrue(all(x["canal"]=="YouTube" for x in previa["plano"]))
        self.assertEqual(db.escalar("SELECT COUNT(*) FROM agenda"),0)
        self.assertEqual(Estrategia().executar({"campanha_id":c})["agenda_criada"],3)
        self.assertEqual(Estrategia().executar({"campanha_id":c})["agenda_criada"],0)

    def test_campanha_pausada_nao_agenda(self):
        modelo=m.criar(self.modelo)["id"]
        c=m.aplicar(modelo,{"produto_id":self.produto,"nome":"Campanha"})["id"]
        db.atualizar("UPDATE campanhas SET status='pausada' WHERE id=?",(c,))
        with self.assertRaises(ValueError):
            Estrategia().executar({"campanha_id":c})
        self.assertEqual(db.escalar("SELECT COUNT(*) FROM agenda"),0)
