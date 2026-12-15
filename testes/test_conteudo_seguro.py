"""Regressões de conteúdo comercial e versionamento de mídia."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image

from marketron import config
from marketron.motores.m04_redator import Redator
from marketron.motores.m05_designer import Designer, _preco_do_produto
from marketron.motores.m06_videomaker import Videomaker


class TesteConteudoSeguro(unittest.TestCase):
    def test_redator_nao_inventa_beneficios(self):
        produto = {"id": 1, "nome": "Copo", "descricao": "Vidro azul.", "preco": 20}
        for i in range(20):
            texto = Redator()._gerar(produto, "post", i)["corpo"].lower()
            self.assertIn("vidro azul", texto)
            self.assertIn("20,00", texto)
            for alegacao in ("garantia", "frete", "nota fiscal", "estoque", "envio", "rastreio"):
                self.assertNotIn(alegacao, texto)

    def test_preco_promocional_invalido(self):
        self.assertEqual(_preco_do_produto({"preco": 20, "preco_promocional": 30}), (20, 20))

    def test_artes_nao_sobrescrevem_versoes(self):
        produto = {"id": 1, "nome": "Copo", "fotos": "[]"}
        with tempfile.TemporaryDirectory() as tmp, patch.object(config, "DIR_SAIDAS", Path(tmp)), \
             patch("marketron.motores.m05_designer.db") as banco, \
             patch("marketron.motores.m05_designer.montar_anuncio", side_effect=lambda *args, **kwargs: Image.new("RGB", (10, 10))):
            banco.um.return_value = produto.copy()
            primeira = Designer().executar({"produto_id": 1, "formatos": ["feed"]})
            segunda = Designer().executar({"produto_id": 1, "formatos": ["feed"]})
            self.assertNotEqual(primeira["pasta"], segunda["pasta"])
            self.assertTrue(Path(primeira["pecas"][0]["arquivo"]).exists())
            self.assertEqual(banco.inserir.call_count, 2)
            banco.atualizar.assert_not_called()

    def test_video_falha_nao_registra_mp4(self):
        produto = {"id": 1, "nome": "Copo", "fotos": "[]"}
        with tempfile.TemporaryDirectory() as tmp, patch.object(config, "DIR_SAIDAS", Path(tmp)), \
             patch("marketron.motores.m06_videomaker.db") as banco, \
             patch("marketron.motores.m06_videomaker.montar_anuncio", side_effect=lambda *args, **kwargs: Image.new("RGB", (10, 10))), \
             patch("marketron.motores.m06_videomaker._achar_ffmpeg", return_value="ffmpeg"), \
             patch("marketron.motores.m06_videomaker.subprocess.run") as executar:
            banco.um.return_value = produto.copy()
            def falhar(comando, **kwargs):
                Path(comando[-1]).write_bytes(b"x" * 30000)
                return type("Resultado", (), {"returncode": 1})()
            executar.side_effect = falhar
            saida = Videomaker().executar({"produto_id": 1})
            self.assertIsNone(saida["video"])
            self.assertTrue(saida["erro_render"])
            self.assertEqual(len(saida["quadros"]), 3)
            self.assertFalse(list(Path(saida["pasta"]).glob("*.mp4")))
            banco.inserir.assert_not_called()
