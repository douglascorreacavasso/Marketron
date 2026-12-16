import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from marketron.core import experiencia
from marketron.motores.base import Motor

class MotorExemplo(Motor):
    identificador="MTESTE"
    def executar(self,contexto=None):
        if contexto.get("falhar"):raise ValueError("privado")
        return {"resumo":"ok"}

class TesteExperiencia(unittest.TestCase):
    def test_registro_e_previa(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(experiencia.config,"DIR_DADOS",Path(tmp)):
            self.assertIsNone(experiencia.registrar_motor("M01",{"somente_previa":True},"ok",{}))
            self.assertFalse((Path(tmp)/"rede-especializada.sqlite").exists())
            eid=experiencia.registrar_motor("M01",{"texto":"privado"},"ok",{"resultado":1})
            experiencia.registrar_motor("M01",{},"erro",{})
            r=experiencia.rede_local()
            self.assertEqual(r.resumo()["experiencias"],2)
            self.assertTrue(r.avaliar(eid,-1))
            self.assertEqual(r.resumo()["feedbacks"][0]["peso"],-1)
            self.assertNotIn("privado",str(r.pacote()))
    def test_base_preserva_resultado(self):
        with patch("marketron.motores.base.Guarda.ativo",return_value=True),patch("marketron.motores.base.db"),patch("marketron.core.experiencia.registrar_motor",side_effect=OSError):
            r=MotorExemplo().rodar({})
            self.assertEqual(r["status"],"ok")
            self.assertIn("aviso_experiencia",r)
    def test_base_registra_falha(self):
        with patch("marketron.motores.base.Guarda.ativo",return_value=True),patch("marketron.motores.base.db"),patch("marketron.core.experiencia.registrar_motor",return_value="e1") as registro:
            r=MotorExemplo().rodar({"falhar":True})
            self.assertEqual(r["status"],"erro")
            self.assertEqual(r["experiencia_id"],"e1")
            self.assertEqual(registro.call_args.args[2],"erro")
