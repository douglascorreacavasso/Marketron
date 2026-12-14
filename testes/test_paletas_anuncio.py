"""Testes de paleta e contraste comercial."""
import unittest
from marketron.motores.m05_designer import (
    aplicar_briefing, cores_anuncio, _contraste, validar_paleta, ESTILOS_ANUNCIO,
)


class TestePaleta(unittest.TestCase):
    def test_estilos_preservados(self):
        for estilo in ESTILOS_ANUNCIO:
            cores = cores_anuncio({"estilo_anuncio": estilo})
            self.assertGreaterEqual(_contraste(cores["texto_botao"], cores["botao"]), 4.5)

    def test_paleta_personalizada_contraste(self):
        for fundo in ("#FFFFFF", "#000000", "#777777", "#FCB000"):
            for destaque in ("#FFFFFF", "#000000", "#777777", "#FCB000"):
                briefing = aplicar_briefing({}, {"paleta_anuncio": {"fundo": fundo, "destaque": destaque}})
                c = cores_anuncio(briefing)
                self.assertEqual(c["botao"], destaque)
                self.assertGreaterEqual(_contraste(c["texto"], fundo), 4.5)
                self.assertGreaterEqual(_contraste(c["destaque"], fundo), 4.5)
                self.assertGreaterEqual(_contraste(c["texto_botao"], destaque), 4.5)

    def test_rejeita_valores_invalidos(self):
        for paleta in ("red", {"fundo": "red", "destaque": "#FFFFFF"},
                       {"fundo": "#000000"}, {"fundo": "#000000", "destaque": "#FFFFFF", "extra": "x"}):
            with self.assertRaises(ValueError):
                validar_paleta(paleta)

    def test_nao_modifica_ficha_nem_estilo_global(self):
        original = {"nome": "Copo"}
        briefing = aplicar_briefing(original, {"paleta_anuncio": {"fundo": "#abcdef", "destaque": "#fedcba"}})
        self.assertEqual(briefing["paleta_anuncio"]["fundo"], "#ABCDEF")
        self.assertNotIn("paleta_anuncio", original)
        self.assertNotIn("texto_botao", ESTILOS_ANUNCIO["neon"])
