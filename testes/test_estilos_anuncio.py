"""Testes de composição visual local, sem rede nem IA."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image, ImageDraw
from marketron import config
from marketron.motores.m05_designer import (
    ESTILOS_ANUNCIO, _foto_do_produto, _texto_limitado, _fonte, montar_anuncio,
)


class TesteEstilosAnuncio(unittest.TestCase):
    def test_fotos_variantes(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            for nome, cor in (("a.png", "red"), ("b.png", "blue")):
                Image.new("RGB", (80, 40), cor).save(raiz / nome)
            with patch.object(config, "DIR_FOTOS", raiz):
                produto = {"fotos_lista": ["a.png", "b.png"]}
                self.assertEqual(_foto_do_produto(produto, 0).getpixel((0, 0))[:3], (255, 0, 0))
                self.assertEqual(_foto_do_produto(produto, 1).getpixel((0, 0))[:3], (0, 0, 255))

    def test_texto_longo_nao_ultrapassa_caixa(self):
        desenho = ImageDraw.Draw(Image.new("RGB", (200, 100)))
        fonte = _fonte(25)
        linhas = _texto_limitado(desenho, "X" * 250, fonte, 120, 2)
        self.assertEqual(len(linhas), 2)
        self.assertTrue(all(desenho.textlength(l, font=fonte) <= 120 for l in linhas))
        self.assertTrue(linhas[-1].endswith("…"))

    def test_estilos_e_formatos(self):
        for estilo in ESTILOS_ANUNCIO:
            for formato in ("feed", "story", "banner"):
                with self.subTest(estilo=estilo, formato=formato):
                    p = {"nome": "Produto " + "X" * 180, "estilo_anuncio": estilo,
                         "preco": 15, "exibir_preco": False}
                    imagem = montar_anuncio(p, formato, 42)
                    f = config.FORMATOS_ANUNCIO[formato]
                    self.assertEqual(imagem.size, (f["largura"], f["altura"]))
                    self.assertEqual(imagem.mode, "RGB")
