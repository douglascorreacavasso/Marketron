"""Opções e geração de vídeo: regressão local sem distribuição."""
import unittest
from marketron.motores.m06_videomaker import opcoes_video, duracoes_cenas, filtro_video, roteiro_video, preparar_cena, filtro_transicoes


class TesteVideoConfiguravel(unittest.TestCase):
    def test_padrao_compatibilidade(self):
        self.assertEqual(opcoes_video({}), {"formato_video": "story", "duracao_video": 6.4,
                                           "movimento_video": "estatico"})
        self.assertEqual(duracoes_cenas(6.4), (2., 2., 2.4))

    def test_duracoes_e_formatos(self):
        for duracao in (6.4, 9, 15, 30):
            self.assertAlmostEqual(sum(duracoes_cenas(duracao)), duracao)
            for formato in ("story", "horizontal"):
                self.assertEqual(opcoes_video({"formato_video": formato, "duracao_video": duracao})
                                 ["formato_video"], formato)

    def test_filtros(self):
        self.assertIn("s=1920x1080", filtro_video(1920, 1080, 6.4, "zoom"))
        self.assertIn("st=14.650", filtro_video(1080, 1920, 15, "fade"))
        self.assertIn("scale=1080:1920", filtro_video(1080, 1920, 9, "estatico"))

    def test_rejeita_parametros(self):
        for dados in ({"duracao_video": 500}, {"duracao_video": True},
                      {"formato_video": "inexistente"}, {"movimento_video": "arbitrario"}):
            with self.assertRaises(ValueError):
                opcoes_video(dados)

    def test_roteiro_personalizado(self):
        cenas = [{"duracao": 2, "cta": "  Veja   o produto "},
                 {"duracao": 3, "cta": "Detalhes"}, {"duracao": 4, "cta": ""}]
        opcoes = opcoes_video({"duracao_video": 9, "cenas_video": cenas})
        self.assertEqual([c["duracao"] for c in opcoes["cenas_video"]], [2, 3, 4])
        self.assertEqual(opcoes["cenas_video"][0]["cta"], "Veja o produto")
        self.assertEqual(cenas[0]["cta"], "  Veja   o produto ")

    def test_roteiro_rejeita_total_e_valores_invalidos(self):
        for cenas in (
            [{"duracao": 2}] * 3,
            [{"duracao": True}, {"duracao": 3}, {"duracao": 5}],
            [{"duracao": 3, "cta": "X" * 61}] * 3,
            [{"duracao": float("nan")}] * 3,
            [{"duracao": 2.05}, {"duracao": 3}, {"duracao": 3.95}],
            [{"duracao": 9}],
        ):
            with self.subTest(cenas=cenas), self.assertRaises(ValueError):
                roteiro_video(9, cenas)

    def test_roteiro_padrao(self):
        self.assertEqual([c["duracao"] for c in roteiro_video(6.4)], [2, 2, 2.4])

    def test_roteiro_quantidade_variavel(self):
        for n in range(2, 7):
            with self.subTest(n=n):
                cenas = [{"duracao": 30 / n, "cta": str(i)} for i in range(n)] if n != 4 else [
                    {"duracao": 7.5, "cta": str(i)} for i in range(n)]
                resultado = roteiro_video(30, cenas)
                self.assertEqual(len(resultado), n)
                self.assertEqual([c["cta"] for c in resultado], [str(i) for i in range(n)])

    def test_roteiro_ordem_preservada_e_limites(self):
        cenas = [{"duracao": 3.4, "cta": "B"}, {"duracao": 3, "cta": "A"}]
        self.assertEqual([c["cta"] for c in roteiro_video(6.4, cenas)], ["B", "A"])
        with self.assertRaises(ValueError):
            roteiro_video(9, [{"duracao": 1}] * 7)

    def test_foto_explicita_preservada_na_ordem(self):
        cenas = [{"duracao": 3, "foto": "2/b.jpg"}, {"duracao": 3.4, "foto": "2/a.jpg"}]
        normalizadas = roteiro_video(6.4, cenas)
        self.assertEqual([c["foto"] for c in normalizadas], ["2/b.jpg", "2/a.jpg"])
        produto = {"fotos_lista": ["2/a.jpg", "2/b.jpg"], "cta": "Original"}
        dados = preparar_cena(produto, normalizadas[0])
        self.assertEqual(dados["fotos_lista"], ["2/b.jpg"])
        self.assertTrue(dados["foto_obrigatoria"])
        self.assertEqual(produto["fotos_lista"], ["2/a.jpg", "2/b.jpg"])
        self.assertEqual(preparar_cena(produto, {"foto": ""})["fotos_lista"], produto["fotos_lista"])

    def test_foto_de_outro_produto_rejeitada(self):
        with self.assertRaises(ValueError):
            preparar_cena({"fotos_lista": ["2/a.jpg"]}, {"foto": "3/a.jpg"})
        with self.assertRaises(ValueError):
            roteiro_video(6.4, [{"duracao": 3, "foto": []}, {"duracao": 3.4}])

    def test_transicao_preserva_cortes_e_limites(self):
        self.assertEqual(filtro_transicoes([2, 2, 2.4], "corte"), "")
        filtro = filtro_transicoes([2, 2, 2.4], "escurecer")
        self.assertEqual(filtro.count("fade=t="), 4)
        self.assertIn("between(t,1.800,2.000)", filtro)
        self.assertIn("between(t,4.000,4.200)", filtro)
        self.assertEqual(opcoes_video({"transicao_video": "escurecer"})["transicao_video"], "escurecer")
        with self.assertRaises(ValueError):
            opcoes_video({"transicao_video": "arbitraria"})

    def test_cores_e_duracoes_transicao(self):
        for nome, cor in (("escurecer", "black"), ("clarear", "white")):
            for tempo in (0.2, 0.4, 0.6):
                with self.subTest(nome=nome, tempo=tempo):
                    filtro = filtro_transicoes([2, 2, 2.4], nome, tempo)
                    self.assertEqual(filtro.count("color=" + cor), 4)
                    self.assertIn(f"st={2 - tempo/2:.3f}:d={tempo/2:g}", filtro)
                    self.assertEqual(opcoes_video({"transicao_video": nome,
                        "duracao_transicao": tempo})["duracao_transicao"], tempo)
        for tempo in (0, 1, True, "0.4"):
            with self.assertRaises(ValueError):
                opcoes_video({"duracao_transicao": tempo})
