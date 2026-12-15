import unittest
from PIL import Image, ImageDraw
from marketron.motores.m05_designer import _bloco, diagnostico_visual, montar_anuncio, auditar_contraste, cores_anuncio, ESTILOS_ANUNCIO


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

    def test_contraste_preto_branco(self):
        cores = {"texto":"#FFFFFF", "destaque":"#777777", "painel":"#000000",
                 "texto_botao":"#FFFFFF", "botao":"#FFFFFF"}
        r = auditar_contraste(cores)
        self.assertEqual(r[0]["razao"], 21)
        self.assertTrue(r[0]["adequado"])
        self.assertEqual(r[2]["razao"], 1)
        self.assertFalse(r[2]["adequado"])
        self.assertEqual(diagnostico_visual([], True, True, r)["estado"], "revisar")

    def test_paletas_personalizadas(self):
        for fundo, destaque in (("#FFFFFF","#EEEEEE"), ("#000000","#111111"), ("#888888","#999999")):
            cores = cores_anuncio({"paleta_anuncio":{"fundo":fundo,"destaque":destaque}})
            self.assertTrue(all(c["adequado"] for c in auditar_contraste(cores)))

    def test_paletas_predefinidas_tem_diagnostico(self):
        for estilo in ESTILOS_ANUNCIO:
            with self.subTest(estilo=estilo):
                r = auditar_contraste(cores_anuncio({"estilo_anuncio":estilo}))
                self.assertEqual(len(r),3)
                self.assertTrue(all(1 <= c["razao"] <= 21 for c in r))
