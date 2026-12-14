"""Equivalência entre a trilha em memória e a exportada."""
import io
import tempfile
import unittest
import wave
from pathlib import Path
from marketron.motores.audio_local import criar_trilha, trilha_em_memoria, validar_volume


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

    def test_volume_linear_sem_mudar_duracao(self):
        import struct
        def amostras(volume):
            with wave.open(io.BytesIO(trilha_em_memoria("suave", 0.5, volume))) as wav:
                return struct.unpack("<" + "h" * wav.getnframes(), wav.readframes(wav.getnframes()))
        original, meio, mudo = amostras(100), amostras(50), amostras(0)
        self.assertEqual(len(original), len(meio))
        self.assertEqual(len(original), len(mudo))
        self.assertGreater(max(map(abs, original)), 0)
        self.assertTrue(all(abs(a / 2 - b) <= 1 for a, b in zip(original, meio)))
        self.assertTrue(all(v == 0 for v in mudo))

    def test_volume_invalido(self):
        for valor in (-1, 101, True, "50", 12.5, None):
            with self.subTest(valor=valor), self.assertRaises(ValueError):
                validar_volume(valor)
