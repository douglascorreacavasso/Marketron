import io
import unittest
import wave
from array import array
from marketron.motores.audio_audit import auditar_audio


def wav_amostras(amostras):
    with io.BytesIO() as buffer:
        with wave.open(buffer, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(44100)
            wav.writeframes(array("h", amostras).tobytes())
        return buffer.getvalue()


class TesteAuditoriaAudio(unittest.TestCase):
    def test_sem_faixa(self):
        self.assertEqual(auditar_audio(None)["estado"], "sem_audio")

    def test_silencio(self):
        r = auditar_audio(wav_amostras([0] * 4410))
        self.assertEqual(r["estado"], "revisar")
        self.assertIsNone(r["rms_dbfs"])
        self.assertEqual(r["silencio_percentual"], 100)

    def test_nivel_normal(self):
        r = auditar_audio(wav_amostras([8192, -8192] * 2205))
        self.assertEqual(r["estado"], "ok")
        self.assertAlmostEqual(r["pico_dbfs"], -12.04)
        self.assertAlmostEqual(r["rms_dbfs"], -12.04)
        self.assertEqual(r["duracao"], .1)

    def test_pico_e_limite(self):
        r = auditar_audio(wav_amostras([32767,-32768] * 2205))
        self.assertEqual(r["estado"], "revisar")
        self.assertEqual(r["amostras_no_limite"], 4410)

    def test_volume_baixo(self):
        r = auditar_audio(wav_amostras([100,-100] * 2205))
        self.assertEqual(r["estado"], "revisar")
        self.assertLess(r["rms_dbfs"], -35)

    def test_silencio_parcial(self):
        r = auditar_audio(wav_amostras([0] * 35280 + [8192] * 8820))
        self.assertEqual(r["silencio_percentual"], 80)
        self.assertEqual(r["estado"], "revisar")
