"""Equivalência entre a trilha em memória e a exportada."""
import io
import tempfile
import unittest
import wave
from pathlib import Path
from marketron.motores.audio_local import criar_trilha, trilha_em_memoria


class TesteAudioMemoria(unittest.TestCase):
    def test_mesmos_bytes_e_duracao(self):
        for estilo in ("suave", "dinamica"):
            with self.subTest(estilo=estilo), tempfile.TemporaryDirectory() as pasta:
                caminho = Path(pasta) / "trilha.wav"
                criar_trilha(caminho, estilo, 0.5)
                dados = trilha_em_memoria(estilo, 0.5)
                self.assertEqual(dados, caminho.read_bytes())
                with wave.open(io.BytesIO(dados)) as wav:
                    self.assertEqual(wav.getnframes(), 22050)
                    self.assertEqual(wav.getsampwidth(), 2)
                    self.assertEqual(wav.getnchannels(), 1)
