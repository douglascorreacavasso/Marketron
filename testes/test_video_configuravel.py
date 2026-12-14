"""Opções e geração de vídeo: regressão local sem distribuição."""
import unittest
from marketron.motores.m06_videomaker import opcoes_video, duracoes_cenas, filtro_video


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
