import unittest
from marketron.core.fluxo_especialistas import digest,solicitar_criativo,revisar_criativo,solicitar_publicacao,revisar_relatorio

def pacotes():
    r={"tipo":"ResearchPack","schema_version":"1.0","produto":{"id":"p","revisao":"r","nome":"Copo"},
       "receitas":[{"id":"faq","versao":"1","estado":"hipotese"}]}
    r["pack_id"]=digest(r)
    v={"titulo":"Copo","texto":"300 ml","estado":"rascunho"};v["id"]=digest(v)
    c={"tipo":"CreativePack","schema_version":"1.0","produto":{"id":"p","revisao":"r"},"research_pack_id":r["pack_id"],
       "receita_id":"faq","receita_versao":"1","variantes":[v],"estado":"rascunho"};c["pack_id"]=digest(c)
    return r,c,v

class TestPonte(unittest.TestCase):
    def test_fluxo(self):
        r,c,v=pacotes()
        self.assertEqual(solicitar_criativo(r,"faq")["tipo"],"criar_de_receita")
        self.assertEqual(revisar_criativo(r,c)["estado"],"aguarda_aprovacao")
        d={"variante_id":v["id"],"hash_aprovado":v["id"],"aprovado":True,"campanha":"c",
           "intencao_id":"i","destino":"Instagram","conta_ref":"loja","agendado_em":"2026-12-20T10:00:00-03:00"}
        self.assertEqual(solicitar_publicacao(r,c,d)["variante_id"],v["id"])
        d["aprovado"]=False
        with self.assertRaises(ValueError):solicitar_publicacao(r,c,d)
    def test_alteracao_e_vinculo(self):
        r,c,v=pacotes();c["produto"]["revisao"]="outra"
        with self.assertRaises(ValueError):revisar_criativo(r,c)
        del c["pack_id"];c["pack_id"]=digest(c)
        with self.assertRaises(ValueError):revisar_criativo(r,c)
    def test_relatorio(self):
        r,c,v=pacotes();a={"tipo":"AnalysisReport","schema_version":"1.0","produto_id":"p","variantes":[{"variante_id":v["id"]}]}
        a["report_id"]=digest(a)
        self.assertEqual(revisar_relatorio(c,a)["estado"],"relatorio_recebido")
        del a["report_id"];a["variantes"][0]["variante_id"]="outro";a["report_id"]=digest(a)
        with self.assertRaises(ValueError):revisar_relatorio(c,a)
