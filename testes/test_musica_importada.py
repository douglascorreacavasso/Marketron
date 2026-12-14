"""Importação musical local, corte e mixagem."""
import base64
import io
import unittest
import wave
from array import array
from marketron.motores.audio_mix import ler_musica_importada, ajustar_musica, mixar_audio
from marketron.motores.audio_local import TAXA


def referencia(segundos):
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(TAXA)
        w.writeframes(array("h", [10000]) .__mul__(round(TAXA * segundos)).tobytes())
    return "data:audio/wav;base64," + base64.b64encode(buffer.getvalue()).decode()


class TesteMusicaImportada(unittest.TestCase):
    def test_corte_e_silencio(self):
        pcm = ler_musica_importada(referencia(2), "importada", 1)
        self.assertEqual(len(pcm), TAXA)
        saida = ajustar_musica(pcm, 2, 50)
        self.assertEqual(len(saida), 2*TAXA)
        self.assertEqual(saida[0], 0)
        self.assertEqual(saida[TAXA//2], 5000)
        self.assertEqual(saida[TAXA-1], 0)
        self.assertEqual(saida[-1], 0)

    def test_mix_duracao_e_limites(self):
        pcm = ler_musica_importada(referencia(2), "importada")
        wav = mixar_audio("importada", 1, 100, musica_importada=pcm)
        with wave.open(io.BytesIO(wav), "rb") as w:
            self.assertEqual(w.getnframes(), TAXA)
        for inicio in (-1, 2, True):
            with self.assertRaises(ValueError):
                ler_musica_importada(referencia(2), "importada", inicio)
        with self.assertRaises(ValueError):
            mixar_audio("importada", 1)
