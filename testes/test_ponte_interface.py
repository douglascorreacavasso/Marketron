import unittest
from unittest.mock import patch
from marketron.core.servidor import Aplicacao
from marketron.core.fluxo_especialistas import digest

class TestePonteInterface(unittest.TestCase):
    def setUp(self):
        self.app=Aplicacao.__new__(Aplicacao)
        self.r={"tipo":"ResearchPack","schema_version":"1.0","produto":{"id":"p","revisao":"1"},
                "receitas":[{"id":"faq","versao":"1","estado":"hipotese"}]}
        self.r["pack_id"]=digest(self.r)
        v={"titulo":"Copo","texto":"300 ml","estado":"rascunho"}
        v["id"]=digest(v);self.v=v
        self.c={"tipo":"CreativePack","schema_version":"1.0","produto":{"id":"p","revisao":"1"},
                "research_pack_id":self.r["pack_id"],"receita_id":"faq","receita_versao":"1","variantes":[v],"estado":"rascunho"}
        self.c["pack_id"]=digest(self.c)
    def api(self,acao,**dados):
        code,r=self.app.despachar("POST","/api/integracoes/especialistas",
                                  {"acao":acao,"research":self.r,"creative":self.c,**dados})
        self.assertEqual(code,200);return r
    def test_revisao_sem_gravacao(self):
        with patch("marketron.core.experiencia.rede_local") as rede:
            r=self.api("revisar-criativo")
            self.assertTrue(r["ok"])
            self.assertEqual(r["resultado"]["estado"],"aguarda_aprovacao")
            rede.assert_not_called()
    def test_aprovacao_e_integridade(self):
        with patch("marketron.core.experiencia.rede_local") as rede:
            rede.return_value.observar.return_value="evento"
            self.assertFalse(self.api("solicitar-publicacao",decisao={"aprovado":False})["ok"])
            rede.assert_not_called()
            d={"variante_id":self.v["id"],"hash_aprovado":self.v["id"],"aprovado":True,
                "campanha":"c","intencao_id":"i","destino":"Instagram","conta_ref":"loja",
                "agendado_em":"2026-12-20T10:00:00-03:00"}
            r=self.api("solicitar-publicacao",decisao=d)
            self.assertTrue(r["ok"]);self.assertEqual(r["experiencia_id"],"evento")
            self.assertEqual(r["resultado"]["variante_id"],self.v["id"])
            self.c["variantes"][0]["texto"]="alterado"
            self.assertFalse(self.api("solicitar-publicacao",decisao=d)["ok"])
    def test_pedido_sem_memoria(self):
        with patch("marketron.core.experiencia.rede_local",side_effect=OSError):
            r=self.api("solicitar-criativo",receita="faq")
            self.assertTrue(r["ok"]);self.assertIn("aviso_experiencia",r)
            self.assertEqual(r["resultado"]["tipo"],"criar_de_receita")
    def test_acao_invalida(self):
        self.assertFalse(self.api("executar_programa")["ok"])
