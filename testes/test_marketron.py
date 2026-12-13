"""Testes do Marketron — rodam com `python -m unittest discover -s testes`."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

_TEMPORARIO = tempfile.mkdtemp(prefix="marketron_teste_")
os.environ["MARKETRON_DADOS"] = str(Path(_TEMPORARIO) / "dados")
os.environ["MARKETRON_SAIDAS"] = str(Path(_TEMPORARIO) / "saidas")

from marketron import config  # noqa: E402
from marketron.core import db, regras  # noqa: E402
from marketron.core.guarda import Guarda  # noqa: E402
from marketron.core.util import similaridade, teste_ab, tf_idf  # noqa: E402
from marketron.motores import obter, todos  # noqa: E402


class TesteBase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db.inicializar()


class TesteBanco(TesteBase):
    def test_produtos_de_exemplo(self):
        self.assertGreaterEqual(db.escalar("SELECT COUNT(*) FROM produtos"), 4)

    def test_configuracao_persistente(self):
        db.config_definir("teste_chave", {"a": 1})
        self.assertEqual(db.config_obter("teste_chave"), {"a": 1})

    def test_existem_22_motores(self):
        self.assertEqual(len(todos()), 22)

    def test_motores_tem_identificadores_unicos(self):
        identificadores = [motor.identificador for motor in todos()]
        self.assertEqual(len(identificadores), len(set(identificadores)))
        self.assertIn("M01", identificadores)
        self.assertIn("M22", identificadores)


class TesteUtilidades(unittest.TestCase):
    def test_similaridade(self):
        self.assertGreater(similaridade("o programa abre rápido", "o programa abre bem rápido"), 0.7)
        self.assertLess(similaridade("texto sobre artesanato", "vídeo sobre planilhas"), 0.2)

    def test_teste_ab_significante(self):
        resultado = teste_ab(1000, 30, 1000, 60)
        self.assertLess(resultado["p"], 0.05)
        self.assertGreater(resultado["diferenca"], 0)

    def test_tf_idf_ordenado(self):
        termos = tf_idf(["artesanato digital", "artesanato local", "planilha"])
        palavras = [termo for termo, _ in termos[:5]]
        self.assertIn("artesanato", palavras)


class TesteGuarda(TesteBase):
    def test_modo_gratuito_bloqueia_gasto(self):
        db.config_definir("modo_gratuito", True)
        permitido, motivo = Guarda.pode_gastar(10.0, "teste")
        self.assertFalse(permitido)
        self.assertIn("gratuito", motivo.lower())

    def test_pausar_e_retomar(self):
        Guarda.pausar("teste")
        self.assertTrue(Guarda.pausado())
        self.assertFalse(Guarda.ativo())
        Guarda.retomar()
        self.assertTrue(Guarda.ativo())


class TesteRegras(TesteBase):
    def test_regra_dispara_acao(self):
        resultados = regras.executar({"ctr": 0.005})
        acoes = [r["acao"] for r in resultados]
        self.assertIn("testar_alternativa", acoes)

    def test_regra_nao_dispara_fora_da_condicao(self):
        resultados = regras.executar({"ctr": 0.09})
        acoes = [r["acao"] for r in resultados]
        self.assertNotIn("testar_alternativa", acoes)


class TesteMotores(TesteBase):
    def setUp(self):
        Guarda.retomar()
        produto = db.um("SELECT * FROM produtos ORDER BY id LIMIT 1")
        self.produto_id = produto["id"]

    def test_redator_gera_texto(self):
        resultado = obter("M04").rodar({"produto_id": self.produto_id, "tipos": ["post"]})
        self.assertEqual(resultado["status"], "ok")
        self.assertGreaterEqual(len(resultado["saida"]["conteudos"]), 1)

    def test_designer_gera_arquivo(self):
        resultado = obter("M05").rodar({"produto_id": self.produto_id})
        self.assertEqual(resultado["status"], "ok")
        arquivos = [Path(p["arquivo"]) for p in resultado["saida"]["pecas"]]
        self.assertTrue(all(arquivo.exists() for arquivo in arquivos))
        self.assertTrue(all(arquivo.stat().st_size > 5000 for arquivo in arquivos))

    def test_estrategia_cria_plano(self):
        resultado = obter("M03").rodar({"produto_id": self.produto_id})
        self.assertEqual(resultado["status"], "ok")
        self.assertGreaterEqual(len(resultado["saida"]["plano"]), 1)

    def test_seo_audita_vitrine(self):
        vitrine = obter("M20").rodar({})
        self.assertEqual(vitrine["status"], "ok")
        resultado = obter("M10").rodar({})
        self.assertEqual(resultado["status"], "ok")
        self.assertGreaterEqual(len(resultado["saida"]["auditorias"]), 1)

    def test_agenda_respeita_limite(self):
        resultado = obter("M08").rodar({"limite": 3})
        self.assertEqual(resultado["status"], "ok")
        self.assertLessEqual(len(resultado["saida"].get("agendados", [])), 3)

    def test_pausa_impede_execucao(self):
        Guarda.pausar("teste de pausa")
        resultado = obter("M04").rodar({})
        self.assertEqual(resultado["status"], "pausado")
        Guarda.retomar()

    def test_orquestrador_roda_pipeline(self):
        resultado = obter("M22").rodar({"motores": ["M01", "M16"]})
        self.assertEqual(resultado["status"], "ok")
        self.assertEqual(len(resultado["saida"]["resultados"]), 2)


class TesteServidor(TesteBase):
    def test_rotas_principais(self):
        from marketron.core.servidor import Aplicacao

        aplicacao = Aplicacao()
        for rota in ["/api/inicio", "/api/produtos", "/api/campanhas", "/api/motores",
                     "/api/agenda", "/api/regras", "/api/config", "/api/relatorios",
                     "/api/estrategias"]:
            status, corpo = aplicacao.despachar("GET", rota, {})
            self.assertEqual(status, 200, rota)
            self.assertIsInstance(corpo, dict)

    def test_rota_inexistente(self):
        from marketron.core.servidor import Aplicacao

        status, _ = Aplicacao().despachar("GET", "/api/nao-existe", {})
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
