import base64
import io
import unittest
import wave
from array import array
from marketron.motores.audio_mix import ler_narracao, mixar_audio, misturar_pcm, opcoes_narracao, preparar_narracao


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

    def test_posicao_da_voz(self):
        dados = mixar_audio("sem", 0.5, 100, array("h", [1000] * 4410), 100, 0.2)
        with wave.open(io.BytesIO(dados)) as wav:
            pcm = array("h", wav.readframes(wav.getnframes()))
        self.assertEqual(len(pcm), 22050)
        self.assertFalse(any(pcm[:8820]))
        self.assertEqual(pcm[8820:13230], array("h", [1000] * 4410))
        self.assertFalse(any(pcm[13230:]))

    def test_ducking_ataque_e_retorno(self):
        musica = array("h", [1000]) * 88200
        voz = array("h", [5000]) * 22050
        mix = misturar_pcm(musica, voz, 22050, 1, 60)
        self.assertEqual(mix[0], 1000)
        self.assertLess(mix[40000] - 5000, 450)
        self.assertGreater(mix[-1], 980)
        self.assertEqual(misturar_pcm(musica, voz, 22050, 0, 60), array("i", musica))

    def test_offset_e_reducao_invalidos(self):
        for op in ({"inicio_voz": -1}, {"inicio_voz": 6.4}, {"inicio_voz": 0.05},
                   {"inicio_voz": float("nan")}, {"reducao_musica": 81}, {"reducao_musica": True}):
            with self.subTest(op=op), self.assertRaises(ValueError):
                opcoes_narracao(op, 6.4)
        with self.assertRaises(ValueError):
            mixar_audio("sem", 0.5, 100, array("h", [1000] * 22050), 100, 0.1)

    def test_recorte_nao_destrutivo(self):
        dados = mixar_audio("sem", 1, 100, array("h", [1000] * 44100))
        ref = "data:audio/wav;base64," + base64.b64encode(dados).decode("ascii")
        contexto = {"narracao_wav": ref, "recorte_inicio_voz": .2, "recorte_fim_voz": .5}
        trecho, meta = preparar_narracao(contexto, .5, .1)
        self.assertEqual(len(trecho), 13230)
        self.assertEqual((trecho[0], trecho[1000], trecho[-1]), (0,1000,0))
        self.assertEqual(meta, {"recorte_inicio_voz": .2, "recorte_fim_voz": .5})
        self.assertEqual(len(ler_narracao(ref, 1)), 44100)
        with self.assertRaises(ValueError):
            preparar_narracao(contexto, .3, .1)
        for inicio, fim in ((.5,.2), (0,1.01), (.001,.5), (True,.5)):
            with self.subTest(inicio=inicio, fim=fim), self.assertRaises(ValueError):
                preparar_narracao(dict(contexto, recorte_inicio_voz=inicio, recorte_fim_voz=fim), 1, 0)

    def test_recorte_integral_preserva_amostras(self):
        dados = mixar_audio("sem", .5, 100, array("h", [1000] * 22050))
        ref = "data:audio/wav;base64," + base64.b64encode(dados).decode("ascii")
        trecho, _ = preparar_narracao({"narracao_wav":ref}, .5, 0)
        self.assertEqual(trecho, ler_narracao(ref,.5))
