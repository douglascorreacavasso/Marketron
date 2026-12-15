import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from marketron.motores.m21_orquestrador import Orquestrador, preparar_pipeline


def motor(nome, status="ok", saida=None, automatico=True):
    return SimpleNamespace(nome=nome, automatico=automatico,
                           rodar=Mock(return_value={"status":status,"saida":saida or {}}))


class TestePipeline(unittest.TestCase):
    def test_rejeita_recursao_repeticao_desconhecido(self):
        m=motor("Radar")
        for etapas in (["M21"],["M01","m01"],["M99"],[], "M01"):
            with self.subTest(etapas=etapas), self.assertRaises(ValueError):
                preparar_pipeline(etapas, lambda k: m if k=="M01" else None)
        m.rodar.assert_not_called()

    def test_previa_nao_executa_motores(self):
        m=motor("Radar")
        with patch("marketron.motores.obter",return_value=m), \
             patch("marketron.motores.m21_orquestrador.db"):
            r=Orquestrador().executar({"motores":["M01"],"somente_previa_pipeline":True})
            self.assertEqual(r["estado_pipeline"],"previa")
            self.assertEqual(r["resultados"],[])
            m.rodar.assert_not_called()

    def test_falha_interrompe_e_preserva_resultados(self):
        a,b,c=motor("Radar"),motor("Estratégia","erro"),motor("Designer")
        with patch("marketron.motores.obter",side_effect={"M01":a,"M03":b,"M05":c}.get), \
             patch("marketron.motores.m21_orquestrador.db"), \
             patch("marketron.motores.m21_orquestrador.Guarda.ativo",return_value=True):
            r=Orquestrador().executar({"motores":["M01","M03","M05"]})
        self.assertEqual(r["estado_pipeline"],"falhou")
        self.assertEqual([e["estado"] for e in r["plano"]],["concluido","falhou","nao_executado"])
        self.assertEqual(Orquestrador().status_saida(r),"erro")
        c.rodar.assert_not_called()

    def test_pausa_entre_etapas(self):
        a,b=motor("Radar"),motor("Designer")
        with patch("marketron.motores.obter",side_effect={"M01":a,"M05":b}.get), \
             patch("marketron.motores.m21_orquestrador.db"), \
             patch("marketron.motores.m21_orquestrador.Guarda.ativo",side_effect=[True,False]):
            r=Orquestrador().executar({"motores":["M01","M05"]})
        self.assertEqual(r["estado_pipeline"],"pausado")
        b.rodar.assert_not_called()

    def test_ignora_manual_e_detecta_pacotes_parciais(self):
        a,b,c=motor("Manual",automatico=False),motor("Publicador",saida={"falhas":[{"id":1}]}),motor("Estatístico")
        with patch("marketron.motores.obter",side_effect={"M06":a,"M09":b,"M16":c}.get), \
             patch("marketron.motores.m21_orquestrador.db"), \
             patch("marketron.motores.m21_orquestrador.Guarda.ativo",return_value=True):
            r=Orquestrador().executar({"motores":["M06","M09","M16"],"apenas_automaticos":True})
        self.assertEqual([e["estado"] for e in r["plano"]],["ignorado","falhou","nao_executado"])
        a.rodar.assert_not_called()
        c.rodar.assert_not_called()
