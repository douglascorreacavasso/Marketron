import base64
import io
import unittest
import wave
from array import array
from marketron.motores.audio_mix import ler_narracao, mixar_audio


class TesteMixagem(unittest.TestCase):
    def test_narracao_silencio_e_duracao(self):
        voz = array("h", [12000] * 4410)
        dados = mixar_audio("sem", 0.5, 100, voz, 50)
        with wave.open(io.BytesIO(dados), "rb") as wav:
            self.assertEqual(wav.getnframes(), 22050)
            pcm = array("h", wav.readframes(22050))
            self.assertEqual(pcm[0], 6000)
            self.assertEqual(pcm[-1], 0)

    def test_mix_sem_saturacao(self):
        voz = array("h", [32767] * 22050)
        dados = mixar_audio("dinamica", 0.5, 100, voz)
        with wave.open(io.BytesIO(dados), "rb") as wav:
            self.assertEqual(wav.getnframes(), 22050)

    def test_importacao_e_rejeicao(self):
        dados = mixar_audio("sem", 0.5, 100, array("h", [1000] * 22050))
        ref = "data:audio/wav;base64," + base64.b64encode(dados).decode("ascii")
        self.assertEqual(len(ler_narracao(ref, 0.5)), 22050)
        with self.assertRaises(ValueError):
            ler_narracao(ref, 0.1)
        with self.assertRaises(ValueError):
            ler_narracao("data:audio/wav;base64,%%%", 0.5)
