"""Regressões da preparação orgânica: sem API, rede ou publicação real."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from marketron import config
from marketron.motores.m03_estrategia import Estrategia
from marketron.motores.m08_agenda import Agenda
from marketron.motores.m09_publicador import Publicador


class TesteMarketingLocal(unittest.TestCase):
    def test_estrategia_sem_historico(self):
        with patch("marketron.motores.m03_estrategia.db") as banco:
            banco.um.side_effect = [{"nome": "Produto físico"}, None, None, None,
                                     None, None, None, None]
            banco.consultar.return_value = []
            plano = Estrategia().executar({"produto_id": 1, "canais": ["Instagram"]})["plano"]
            self.assertEqual(len(plano), 6)
            self.assertTrue(all(p["canal"] == "Instagram" and p["ctr_historico_pct"] is None
                                for p in plano))

    def test_agenda_sem_metricas(self):
        conteudo = {"id": 1, "campanha_id": None, "canal": None, "titulo": "Anúncio"}
        with patch("marketron.motores.m08_agenda.db") as banco:
            banco.consultar.side_effect = [[conteudo], [], [], [], []]
            resultado = Agenda().executar({})
            self.assertEqual(len(resultado["agendados"]), 1)
            self.assertIn(resultado["agendados"][0]["canal"], config.CANAIS)
            self.assertIn("status = 'aprovado'", banco.consultar.call_args_list[0].args[0])

    def test_pacote_com_video_real_e_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            fonte = raiz / "video.mp4"
            fonte.write_bytes(b"fixture de transporte, nao e video decodificavel")
            pasta = raiz / "pacote"
            pasta.mkdir()
            for nome in ("texto.txt", "instrucoes.txt"):
                (pasta / nome).write_text("teste", encoding="utf-8")
            dados = {"id": 1, "conteudo_id": 9, "canal": "YouTube", "tipo": "video",
                     "arquivo": str(fonte), "titulo": "Demonstração"}
            with patch.object(config, "DIR_SAIDAS", raiz):
                arquivo = Publicador._manifesto(dados, pasta)
                manifesto = json.loads(arquivo.read_text(encoding="utf-8"))
                self.assertFalse(manifesto["publicado"])
                self.assertEqual((pasta / "material.mp4").read_bytes(), fonte.read_bytes())
                item = next(x for x in manifesto["arquivos"] if x["arquivo"] == "material.mp4")
                self.assertEqual(item["sha256"], hashlib.sha256(fonte.read_bytes()).hexdigest())
                dados["arquivo"] = str(raiz / "inexistente.mp4")
                with self.assertRaises(ValueError):
                    Publicador._manifesto(dados, pasta)
                self.assertFalse(arquivo.exists())
