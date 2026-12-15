import unittest
from PIL import Image, ImageDraw
from marketron.motores.m05_designer import _bloco, diagnostico_visual, montar_anuncio


class TesteAuditoriaVisual(unittest.TestCase):
    def test_texto_que_cabe(self):
        with Image.new("RGB", (400, 120), "black") as img:
            dados = []
            _bloco(ImageDraw.Draw(img), (0,0,390,100), "Produto", 32, "white", auditoria=dados)
            self.assertEqual(dados[0]["estado"], "ok")

    def test_abreviacao(self):
        with Image.new("RGB", (400,120), "black") as img:
            dados = []
            _bloco(ImageDraw.Draw(img), (0,0,100,100), "Palavra " * 80, 30, "white", 1, auditoria=dados)
            self.assertEqual(dados[0]["estado"], "abreviado")

    def test_caixa_invalida(self):
        with Image.new("RGB", (100,100)) as img:
            dados = []
            _bloco(ImageDraw.Draw(img), (0,0,0,0), "Preço", 30, "white", auditoria=dados)
            self.assertEqual(dados[0]["estado"], "omitido")
            self.assertEqual(diagnostico_visual(dados, True, True)["estado"], "revisar")

    def test_diagnostico_foto(self):
        self.assertEqual(diagnostico_visual([], False, True)["estado"], "revisar")
        self.assertEqual(diagnostico_visual([], True, True)["estado"], "ok")

    def test_peca_sem_foto(self):
        with montar_anuncio({"nome":"Produto","estilo_anuncio":"clean"}, "feed", 1) as img:
            a = img.info["auditoria_visual"]
            self.assertFalse(a["foto_presente"])
            self.assertEqual(a["estado"], "revisar")
            self.assertIn("Nome", [c["campo"] for c in a["campos"]])
