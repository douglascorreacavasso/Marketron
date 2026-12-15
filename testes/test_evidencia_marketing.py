import sqlite3
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
from marketron.motores.evidencia_marketing import avaliar_amostra
from marketron.motores.m17_otimizador import recomendar, Otimizador
from marketron.motores.m03_estrategia import Estrategia


class TesteEvidencia(unittest.TestCase):
    def test_amostras(self):
        for alcance, dias, esperado in [(499,3,False),(500,2,False),(500,3,True),(0,4,False)]:
            d=avaliar_amostra({"canal":"Instagram","alcance":alcance,"cliques":10,"dias":dias})
            self.assertEqual(d["amostra_suficiente"], esperado)

    def test_recomendacao_nao_confunde_amostra_pequena(self):
        dados=[avaliar_amostra({"canal":c,"alcance":n,"cliques":k,"dias":3})
               for c,n,k in [("A",1000,10),("B",1000,100),("C",10,10)]]
        centro, decisoes=recomendar(dados)
        self.assertEqual(centro,5.5)
        self.assertTrue(decisoes[0]["acao"].startswith("reduzir"))
        self.assertTrue(decisoes[1]["acao"].startswith("priorizar"))
        self.assertEqual(decisoes[2]["acao"],"coletar mais dados")
        self.assertIsNone(recomendar(dados[:1])[0])

    def test_otimizador_sem_aplicar(self):
        with patch("marketron.motores.m17_otimizador.metricas_recentes",return_value=[]), \
             patch("marketron.motores.m17_otimizador.db") as banco:
            r=Otimizador().executar({})
            self.assertTrue(r["somente_recomendacoes"])
            banco.conectar.assert_not_called()
            with self.assertRaises(ValueError):
                Otimizador().executar({"aplicar_ajustes":True})

    def test_planejamento_previa_sem_gravar(self):
        with patch("marketron.motores.m03_estrategia.metricas_recentes",return_value=[]), \
             patch("marketron.motores.m03_estrategia.db") as banco:
            banco.um.side_effect=[{"id":1,"nome":"Copo"}]+[None]*6
            r=Estrategia().executar({"produto_id":1,"canais":["YouTube"],"somente_previa":True})
            self.assertEqual(len(r["plano"]),6)
            self.assertTrue(all(d["formato"] in ("Shorts","Tutorial em vídeo") for d in r["plano"]))
            self.assertTrue(all(d["base"]=="teste_exploratorio" for d in r["plano"]))
            banco.conectar.assert_not_called()

    def test_agenda_repetida_e_escopo(self):
        with tempfile.TemporaryDirectory() as tmp:
            caminho=Path(tmp)/"teste.db"
            def conectar():
                con=sqlite3.connect(caminho)
                con.row_factory=sqlite3.Row
                return con
            with conectar() as con:
                con.executescript("""
                CREATE TABLE campanhas(id INTEGER PRIMARY KEY, nome TEXT, produto_id INTEGER, objetivo TEXT,
                    status TEXT, orcamento REAL, inicio TEXT, criado_em TEXT);
                CREATE TABLE agenda(id INTEGER PRIMARY KEY, campanha_id INTEGER, canal TEXT, quando TEXT,
                    status TEXT, criado_em TEXT);
                """)
            with patch("marketron.motores.m03_estrategia.metricas_recentes",return_value=[]), \
                 patch("marketron.motores.m03_estrategia.db") as banco:
                banco.um.side_effect=lambda sql,*a: {"id":1,"nome":"Copo"} if "produtos" in sql else None
                banco.conectar.side_effect=conectar
                banco.agora.return_value="2026-01-01T00:00:00"
                motor=Estrategia()
                a=motor.executar({"produto_id":1,"canais":["YouTube"]})
                b=motor.executar({"produto_id":1,"canais":["YouTube"]})
                self.assertEqual(a["campanha_id"],b["campanha_id"])
                self.assertEqual(a["agenda_criada"],6)
                self.assertEqual(b["agenda_criada"],0)
            with conectar() as con:
                con.execute("INSERT INTO campanhas(id,produto_id) VALUES (2,2)")
                con.execute("INSERT INTO agenda(campanha_id,canal,quando,status) VALUES (2,'YouTube','2099-01-01','planejado')")
            dados=[avaliar_amostra({"canal":c,"alcance":1000,"cliques":k,"dias":3})
                   for c,k in [("YouTube",10),("Instagram",100)]]
            with patch("marketron.motores.m17_otimizador.metricas_recentes",return_value=dados), \
                 patch("marketron.motores.m17_otimizador.db") as banco:
                banco.um.return_value={"id":a["campanha_id"],"produto_id":1}
                banco.conectar.side_effect=conectar
                r=Otimizador().executar({"campanha_id":a["campanha_id"],"aplicar_ajustes":True})
                self.assertEqual(r["agenda_em_revisao"],6)
            with conectar() as con:
                self.assertEqual(con.execute("SELECT status FROM agenda WHERE campanha_id=2").fetchone()[0],"planejado")
