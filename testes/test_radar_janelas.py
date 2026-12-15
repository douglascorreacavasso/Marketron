import unittest
from datetime import date, timedelta
from unittest.mock import patch
from marketron.motores.m01_radar import Radar, analisar_serie


HOJE = date(2026,12,15)
def serie(anterior, recente):
    return [{"data":(HOJE-timedelta(days=59-i)).isoformat(),"alcance":a,"cliques":a//10}
            for i,a in enumerate(anterior)] + [
            {"data":(HOJE-timedelta(days=29-i)).isoformat(),"alcance":a,"cliques":a//10}
            for i,a in enumerate(recente)]


class TesteRadar(unittest.TestCase):
    def test_janelas_e_media(self):
        r=analisar_serie(serie([100]*7,[120]*15),HOJE)
        self.assertEqual(r["crescimento_pct"],20)
        self.assertEqual(r["anterior"]["dias_observados"],7)
        self.assertEqual(r["recente"]["dias_observados"],15)
        self.assertEqual(r["classificacao"],"alta")
        self.assertEqual(r["ctr_pct"],10)

    def test_queda_e_dados_insuficientes(self):
        self.assertEqual(analisar_serie(serie([100]*7,[70]*7),HOJE)["classificacao"],"queda")
        r=analisar_serie(serie([100]*29,[0]*2),HOJE)
        self.assertIsNone(r["crescimento_pct"])
        self.assertEqual(r["classificacao"],"dados_insuficientes")

    def test_base_zero(self):
        r=analisar_serie(serie([0]*7,[100]*7),HOJE)
        self.assertIsNone(r["crescimento_pct"])
        self.assertEqual(r["classificacao"],"base_zero")

    def test_datas_invalidas_futuras_e_negativas(self):
        s=serie([100]*7,[100]*7)
        s += [{"data":"2026-12-16","alcance":100000,"cliques":100},
              {"data":"2026-12-14","alcance":-1,"cliques":1},
              {"data":"2026-12-13","alcance":float("nan"),"cliques":1}]
        self.assertEqual(analisar_serie(s,HOJE)["crescimento_pct"],0)

    def test_radar_escopo_e_sem_falsa_queda(self):
        with patch("marketron.motores.m01_radar.db") as banco, \
             patch("marketron.motores.m01_radar.date") as data:
            data.today.return_value=HOJE
            data.fromisoformat.side_effect=date.fromisoformat
            banco.consultar.side_effect=[[dict(x,canal="Instagram") for x in serie([100]*7,[120]*7)],[]]
            r=Radar().executar({"produto_id":3,"campanha_id":4,"somente_previa":True})
            self.assertNotIn("arquivo",r)
            self.assertIsNone(r["relatorio"]["canal_em_queda"])
            self.assertEqual(r["relatorio"]["melhor_canal"]["canal"],"Instagram")
            sql,args=banco.consultar.call_args_list[0].args
            self.assertIn("c.produto_id = ?",sql)
            self.assertIn("c.campanha_id = ?",sql)
            self.assertEqual(args[-2:],[3,4])
