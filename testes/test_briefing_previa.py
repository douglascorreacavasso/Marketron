"""Testes de briefing e prévia: sem rede e sem publicação."""
import base64
import io
import unittest
from unittest.mock import patch
from PIL import Image
from marketron.motores.m05_designer import aplicar_briefing, _caber
from marketron.core.servidor import Aplicacao


class TesteBriefing(unittest.TestCase):
    def test_preserva_ficha(self):
        original = {"nome": "Caneca", "slogan": "Original", "preco": 12}
        resultado = aplicar_briefing(original, {"slogan": "Nova campanha", "cta": "Veja",
                                                 "composicao": "foto", "exibir_preco": False})
        self.assertEqual(original["slogan"], "Original")
        self.assertEqual(resultado["slogan"], "Nova campanha")
        self.assertEqual(resultado["preco"], 12)
        self.assertFalse(resultado["exibir_preco"])
        with self.assertRaises(ValueError):
            aplicar_briefing(original, {"cta": "X" * 61})

    def test_alfa_preservado(self):
        foto = Image.new("RGBA", (2, 2), (255, 0, 0, 128))
        self.assertEqual(_caber(foto, (4, 4)).getpixel((1, 1)), (255, 0, 0, 128))

    def test_previa_sem_gravar(self):
        with patch("marketron.core.servidor.db") as banco, \
             patch("marketron.motores.m05_designer.montar_anuncio",
                   return_value=Image.new("RGB", (1080, 1920))) as render:
            banco.um.return_value = {"id": 2, "nome": "Caneca", "fotos": "[]"}
            resposta = Aplicacao.__new__(Aplicacao).previa_anuncio(
                {"produto_id": 2, "formato": "story", "cta": "Veja"})
            self.assertTrue(resposta["ok"])
            self.assertEqual((resposta["largura"], resposta["altura"]), (1080, 1920))
            self.assertEqual(render.call_args.args[0]["cta"], "Veja")
            imagem = Image.open(io.BytesIO(base64.b64decode(resposta["imagem"].split(",")[1])))
            self.assertLessEqual(imagem.height, 960)
            banco.inserir.assert_not_called()
            banco.atualizar.assert_not_called()

    def test_comparar_variantes_sem_gravar(self):
        with patch("marketron.core.servidor.db") as banco, \
             patch("marketron.motores.m05_designer.montar_anuncio",
                   side_effect=lambda *args: Image.new("RGB", (1080, 1350))) as render:
            banco.um.return_value = {"id": 2, "nome": "Caneca", "fotos": "[]"}
            app = Aplicacao.__new__(Aplicacao)
            r = app.previa_anuncio({"produto_id": 2, "formato": "carrossel",
                                    "comparar": True, "variantes": 1})
            self.assertEqual([p["variante"] for p in r["previas"]], [1, 2, 3])
            self.assertEqual([c.args[3] for c in render.call_args_list], [0, 1, 2])
            render.reset_mock()
            r = app.previa_anuncio({"produto_id": 2, "formato": "feed",
                                    "comparar": True, "variantes": 2})
            self.assertEqual(len(r["previas"]), 2)
            self.assertEqual(render.call_count, 2)
            r = app.previa_anuncio({"produto_id": 2, "formato": "feed",
                                    "comparar": True, "variantes": 999})
            self.assertIn("erro", r)
            self.assertEqual(render.call_count, 2)
            banco.inserir.assert_not_called()
            banco.atualizar.assert_not_called()
