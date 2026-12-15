import unittest
from unittest.mock import patch
from marketron.motores.m02_concorrencia import comparar, Concorrencia
from marketron.motores.m15_lab_ab import analisar_variantes, LaboratorioAB


def variante(nome,n,k):
    return {"nome":nome,"exposicao":n,"cliques":k}


class TesteConcorrenciaAB(unittest.TestCase):
    def test_mediana_sem_gratuidade_ficticia(self):
        refs=[{"id":i,"preco_ref":p} for i,p in enumerate([10,20,1000,0,None],1)]
        r=comparar({"id":1,"nome":"Copo","preco":20},refs)
        self.assertEqual(r["referencia_mediana"],20)
        self.assertEqual(r["quantidade_validas"],3)
        self.assertEqual(r["posicao"],"equivalente às referências")
        self.assertIsNone(comparar({"id":1,"nome":"Copo","preco":0},refs)["preco"])

    def test_concorrencia_exige_equivalencia(self):
        with patch("marketron.motores.m02_concorrencia.db") as banco:
            banco.consultar.return_value=[{"id":2,"nome":"B","preco_ref":12}]
            self.assertEqual(Concorrencia().executar({})["comparativo"],[])
            with self.assertRaises(ValueError):
                Concorrencia().executar({"produto_id":1,"concorrentes_ids":[2]})
            banco.um.return_value={"id":1,"nome":"A","preco":10}
            r=Concorrencia().executar({"produto_id":1,"concorrentes_ids":[2,2],"equivalencia_confirmada":True})
            self.assertEqual(r["concorrentes"],1)
            banco.atualizar.assert_not_called()

    def test_vencedor_claro(self):
        r=analisar_variantes([variante("A",2000,100),variante("B",2000,400),variante("C",2000,120)])
        self.assertEqual(r["vencedora"],"B")
        self.assertEqual(len(r["comparacoes"]),3)
        self.assertTrue(all(c["p_ajustado"]>=c["p_valor"] for c in r["comparacoes"]))

    def test_lider_nao_e_vencedor(self):
        r=analisar_variantes([variante("A",1000,20),variante("B",1000,100),variante("C",1000,101)])
        self.assertEqual(r["lider_observado"],"C")
        self.assertIsNone(r["vencedora"])
        r=analisar_variantes([variante("A",1000,10),variante("B",2,2)])
        self.assertIsNone(r["vencedora"])
        self.assertFalse(r["comparacoes"][0]["amostra_suficiente"])

    def test_contagens_e_empate(self):
        for v in (variante("B",10,11),variante("B",10,-1),variante("A",10,1),variante("B",True,1)):
            with self.assertRaises(ValueError):
                analisar_variantes([variante("A",100,10),v])
        self.assertIsNone(analisar_variantes([variante("A",1000,100),variante("B",1000,100)])["vencedora"])

    def test_ab_previa_nao_grava(self):
        import json
        with patch("marketron.motores.m15_lab_ab.db") as banco:
            banco.consultar.return_value=[{"id":1,"nome":"Teste","metrica":"ctr",
                "variantes":json.dumps([variante("A",1000,20),variante("B",1000,100)])}]
            r=LaboratorioAB().executar({"campanha_id":3,"somente_previa":True})
            self.assertEqual(r["analises"][0]["vencedora"],"B")
            banco.atualizar.assert_not_called()
            self.assertIn("campanha_id=?",banco.consultar.call_args.args[0])
