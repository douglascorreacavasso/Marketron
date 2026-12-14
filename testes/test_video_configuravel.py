"""Opções e geração de vídeo: regressão local sem distribuição."""
import unittest
from marketron.motores.m06_videomaker import opcoes_video, duracoes_cenas, filtro_video, roteiro_video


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
