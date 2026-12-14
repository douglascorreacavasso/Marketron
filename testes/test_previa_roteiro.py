"""Regressão da prévia de roteiro, sem gravação ou FFmpeg."""
import unittest
from unittest.mock import patch
from PIL import Image
from marketron.core.servidor import Aplicacao


class TestePreviaRoteiro(unittest.TestCase):
    def test_previa_usa_cenas_e_semente_do_video(self):
        with patch("marketron.core.servidor.db") as banco, \
             patch("marketron.motores.m05_designer.montar_anuncio",
                   side_effect=lambda *a: Image.new("RGB", (1080, 1920))) as render:
            banco.um.return_value = {"id": 2, "nome": "Produto", "fotos": '["2/a.jpg"]'}
            app = Aplicacao.__new__(Aplicacao)
            r = app.previa_roteiro_video({"produto_id": 2, "duracao_video": 6.4,
                "cenas_video": [{"duracao": 3, "cta": "A", "foto": "2/a.jpg"},
                                {"duracao": 3.4, "cta": "B"}]})
            self.assertTrue(r["ok"])
            self.assertFalse(r["audio"])
            self.assertEqual([q["inicio"] for q in r["quadros"]], [0, 3])
            self.assertEqual([q["duracao"] for q in r["quadros"]], [3, 3.4])
            self.assertEqual(render.call_args_list[0].args[2:], (37, 0))
            self.assertEqual(render.call_args_list[0].args[0]["cta"], "A")
            self.assertEqual(render.call_args_list[0].args[0]["fotos_lista"], ["2/a.jpg"])
            banco.inserir.assert_not_called()
            banco.atualizar.assert_not_called()

    def test_rejeita_foto_alheia_antes_de_renderizar(self):
        with patch("marketron.core.servidor.db") as banco, \
             patch("marketron.motores.m05_designer.montar_anuncio") as render:
            banco.um.return_value = {"id": 2, "nome": "Produto", "fotos": "[]"}
            r = Aplicacao.__new__(Aplicacao).previa_roteiro_video({"produto_id": 2,
                "cenas_video": [{"duracao": 3, "foto": "3/a.jpg"}, {"duracao": 3.4}]})
            self.assertIn("erro", r)
            render.assert_not_called()

    def test_previa_trilha_sem_gravacao(self):
        import base64
        import io
        import wave
        with patch("marketron.core.servidor.db") as banco, \
             patch("marketron.motores.m05_designer.montar_anuncio",
                   side_effect=lambda *a: Image.new("RGB", (108, 192))):
            banco.um.return_value = {"id": 2, "nome": "Produto", "fotos": "[]"}
            r = Aplicacao.__new__(Aplicacao).previa_roteiro_video({"produto_id": 2, "trilha": "suave"})
            self.assertTrue(r["audio"])
            with wave.open(io.BytesIO(base64.b64decode(r["trilha_audio"].split(",")[1]))) as wav:
                self.assertEqual(wav.getnchannels(), 1)
                self.assertEqual(wav.getnframes(), round(wav.getframerate() * 6.4))
            banco.inserir.assert_not_called()
            banco.atualizar.assert_not_called()

    def test_trilha_invalida(self):
        r = Aplicacao.__new__(Aplicacao).previa_roteiro_video({"trilha": "inexistente"})
        self.assertIn("erro", r)

    def test_previa_volume_zero(self):
        import base64
        import io
        import wave
        with patch("marketron.core.servidor.db") as banco, \
             patch("marketron.motores.m05_designer.montar_anuncio",
                   side_effect=lambda *a: Image.new("RGB", (108, 192))):
            banco.um.return_value = {"id": 2, "nome": "Produto", "fotos": "[]"}
            r = Aplicacao.__new__(Aplicacao).previa_roteiro_video(
                {"produto_id": 2, "trilha": "suave", "volume_trilha": 0})
            self.assertTrue(r["audio"])
            self.assertEqual(r["volume_trilha"], 0)
            with wave.open(io.BytesIO(base64.b64decode(r["trilha_audio"].split(",")[1]))) as wav:
                self.assertEqual(wav.getnframes(), round(44100 * 6.4))
                self.assertFalse(any(wav.readframes(wav.getnframes())))
