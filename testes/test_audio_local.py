"""Regressões de trilha local e composição audiovisual."""
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch
from PIL import Image

from marketron import config
from marketron.motores.audio_local import criar_trilha, TAXA
from marketron.motores.m06_videomaker import Videomaker


class TesteTrilhaLocal(unittest.TestCase):
    def test_pcm_reproduzivel_e_estilos_distintos(self):
        with tempfile.TemporaryDirectory() as tmp:
            pasta = Path(tmp)
            a = criar_trilha(pasta / "a.wav", "suave", 0.5)
            b = criar_trilha(pasta / "b.wav", "suave", 0.5)
            c = criar_trilha(pasta / "c.wav", "dinamica", 0.5)
            self.assertEqual(a.read_bytes(), b.read_bytes())
            self.assertNotEqual(a.read_bytes(), c.read_bytes())
            with wave.open(str(a), "rb") as arquivo:
                self.assertEqual(arquivo.getframerate(), TAXA)
                self.assertEqual(arquivo.getnchannels(), 1)
                self.assertEqual(arquivo.getsampwidth(), 2)
                self.assertEqual(arquivo.getnframes(), TAXA // 2)
                self.assertNotEqual(arquivo.readframes(TAXA), bytes(TAXA))

    def test_rejeita_estilo_e_duracao_invalidos(self):
        with tempfile.TemporaryDirectory() as tmp:
            arquivo = Path(tmp) / "trilha.wav"
            for estilo, duracao in [("externa", 1), ("suave", 100), ("suave", float("nan"))]:
                with self.assertRaises(ValueError):
                    criar_trilha(arquivo, estilo, duracao)
            self.assertFalse(arquivo.exists())

    def test_sem_ffmpeg_preserva_trilha_e_quadros(self):
        produto = {"id": 1, "nome": "Copo", "fotos": "[]"}
        with tempfile.TemporaryDirectory() as tmp, patch.object(config, "DIR_SAIDAS", Path(tmp)), \
             patch("marketron.motores.m06_videomaker.db") as banco, \
             patch("marketron.motores.m06_videomaker.montar_anuncio", side_effect=lambda *args, **kwargs: Image.new("RGB", (10, 10))), \
             patch("marketron.motores.m06_videomaker._achar_ffmpeg", return_value=None):
            banco.um.return_value = produto
            saida = Videomaker().executar({"produto_id": 1, "trilha": "suave"})
            self.assertIsNone(saida["video"])
            self.assertTrue(Path(saida["trilha"]).is_file())
            self.assertFalse(saida["audio_no_video"])
            self.assertEqual(len(saida["quadros"]), 3)
            banco.inserir.assert_not_called()

    def test_comando_mux_inclui_audio(self):
        produto = {"id": 1, "nome": "Copo", "fotos": "[]"}
        with tempfile.TemporaryDirectory() as tmp, patch.object(config, "DIR_SAIDAS", Path(tmp)), \
             patch("marketron.motores.m06_videomaker.db") as banco, \
             patch("marketron.motores.m06_videomaker.montar_anuncio", side_effect=lambda *args, **kwargs: Image.new("RGB", (10, 10))), \
             patch("marketron.motores.m06_videomaker._achar_ffmpeg", return_value="ffmpeg"), \
             patch("marketron.motores.m06_videomaker.subprocess.run") as executar:
            banco.um.return_value = produto
            def renderizar(comando, **kwargs):
                self.assertIn("1:a:0", comando)
                self.assertIn("aac", comando)
                Path(comando[-1]).write_bytes(b"fixture")
                return type("Resultado", (), {"returncode": 0})()
            executar.side_effect = renderizar
            saida = Videomaker().executar({"produto_id": 1, "trilha": "dinamica"})
            self.assertTrue(saida["audio_no_video"])
            banco.inserir.assert_called_once()
