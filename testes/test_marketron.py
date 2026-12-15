"""Testes do Marketron — rodam com `python -m unittest discover -s testes`."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "programa"))

_TEMPORARIO = tempfile.mkdtemp(prefix="marketron_teste_")
os.environ["MARKETRON_DADOS"] = str(Path(_TEMPORARIO) / "dados")
os.environ["MARKETRON_SAIDAS"] = str(Path(_TEMPORARIO) / "saidas")

from marketron import config  # noqa: E402
from marketron.core import db, regras  # noqa: E402
import json  # noqa: E402
from marketron.core.guarda import Guarda  # noqa: E402
from marketron.core.util import similaridade, teste_ab, tf_idf  # noqa: E402
from marketron.motores import obter, todos  # noqa: E402


class TesteBase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db.inicializar()
        if db.escalar("SELECT COUNT(*) FROM produtos") == 0:
            db.inserir(
                "INSERT INTO produtos (nome, categoria, descricao, publico, preco, url, imagens, tags, "
                "status, origem, criado_em) VALUES (?, ?, ?, ?, 0, '', '[]', 'teste', 'ativo', 'local', ?)",
                ("Produto de teste", "Teste", "Produto usado pela suíte automatizada.",
                 "quem testa o programa", db.agora()),
            )


class TesteBanco(TesteBase):
    def test_produtos_disponiveis(self):
        self.assertGreaterEqual(db.escalar("SELECT COUNT(*) FROM produtos"), 1)

    def test_configuracao_persistente(self):
        db.config_definir("teste_chave", {"a": 1})
        self.assertEqual(db.config_obter("teste_chave"), {"a": 1})

    def test_existem_21_motores(self):
        self.assertEqual(len(todos()), 21)

    def test_motores_tem_identificadores_unicos(self):
        identificadores = [motor.identificador for motor in todos()]
        self.assertEqual(len(identificadores), len(set(identificadores)))
        self.assertIn("M01", identificadores)
        self.assertIn("M21", identificadores)
        self.assertNotIn("M22", identificadores)


class TesteUtilidades(unittest.TestCase):
    def test_similaridade(self):
        self.assertGreater(similaridade("o programa abre rápido", "o programa abre bem rápido"), 0.7)
        self.assertLess(similaridade("texto sobre artesanato", "vídeo sobre planilhas"), 0.2)

    def test_teste_ab_significante(self):
        resultado = teste_ab(1000, 30, 1000, 60)
        self.assertLess(resultado["p"], 0.05)
        self.assertGreater(resultado["diferenca"], 0)

    def test_tf_idf_ordenado(self):
        termos = tf_idf(["artesanato digital", "artesanato local", "planilha"])
        palavras = [termo for termo, _ in termos[:5]]
        self.assertIn("artesanato", palavras)


class TesteGuarda(TesteBase):
    def test_modo_gratuito_bloqueia_gasto(self):
        db.config_definir("modo_gratuito", True)
        permitido, motivo = Guarda.pode_gastar(10.0, "teste")
        self.assertFalse(permitido)
        self.assertIn("gratuito", motivo.lower())

    def test_pausar_e_retomar(self):
        Guarda.pausar("teste")
        self.assertTrue(Guarda.pausado())
        self.assertFalse(Guarda.ativo())
        Guarda.retomar()
        self.assertTrue(Guarda.ativo())


class TesteRegras(TesteBase):
    def test_regra_dispara_acao(self):
        resultados = regras.executar({"ctr": 0.005})
        acoes = [r["acao"] for r in resultados]
        self.assertIn("testar_alternativa", acoes)

    def test_regra_nao_dispara_fora_da_condicao(self):
        resultados = regras.executar({"ctr": 0.09})
        acoes = [r["acao"] for r in resultados]
        self.assertNotIn("testar_alternativa", acoes)


class TesteMotores(TesteBase):
    def setUp(self):
        Guarda.retomar()
        produto = db.um("SELECT * FROM produtos ORDER BY id LIMIT 1")
        self.produto_id = produto["id"]

    def test_redator_gera_texto(self):
        resultado = obter("M04").rodar({"produto_id": self.produto_id, "tipos": ["post"]})
        self.assertEqual(resultado["status"], "ok")
        self.assertGreaterEqual(len(resultado["saida"]["conteudos"]), 1)

    def test_designer_gera_arquivo(self):
        resultado = obter("M05").rodar({"produto_id": self.produto_id})
        self.assertEqual(resultado["status"], "ok")
        arquivos = [Path(p["arquivo"]) for p in resultado["saida"]["pecas"]]
        self.assertTrue(all(arquivo.exists() for arquivo in arquivos))
        self.assertTrue(all(arquivo.stat().st_size > 5000 for arquivo in arquivos))

    def test_estrategia_cria_plano(self):
        resultado = obter("M03").rodar({"produto_id": self.produto_id})
        self.assertEqual(resultado["status"], "ok")
        self.assertGreaterEqual(len(resultado["saida"]["plano"]), 1)

    def test_seo_audita_vitrine(self):
        vitrine = obter("M20").rodar({})
        self.assertEqual(vitrine["status"], "ok")
        resultado = obter("M10").rodar({})
        self.assertEqual(resultado["status"], "ok")
        self.assertGreaterEqual(len(resultado["saida"]["auditorias"]), 1)

    def test_agenda_respeita_limite(self):
        resultado = obter("M08").rodar({"limite": 3})
        self.assertEqual(resultado["status"], "ok")
        self.assertLessEqual(len(resultado["saida"].get("agendados", [])), 3)

    def test_pausa_impede_execucao(self):
        Guarda.pausar("teste de pausa")
        resultado = obter("M04").rodar({})
        self.assertEqual(resultado["status"], "pausado")
        Guarda.retomar()

    def test_orquestrador_roda_pipeline(self):
        resultado = obter("M21").rodar({"motores": ["M01", "M16"]})
        self.assertEqual(resultado["status"], "ok")
        self.assertEqual(len(resultado["saida"]["resultados"]), 2)


class TesteProdutos(TesteBase):
    def test_produto_nao_tem_repositorio(self):
        colunas = {linha["name"] for linha in db.consultar("PRAGMA table_info(produtos)")}
        self.assertNotIn("repositorio", colunas)
        self.assertIn("link_compra", colunas)
        self.assertIn("fotos", colunas)
        self.assertIn("preco_promocional", colunas)

    def test_salvar_produto_com_foto(self):
        import base64
        import io

        from PIL import Image

        from marketron.core.servidor import Aplicacao

        buffer = io.BytesIO()
        Image.new("RGB", (600, 600), (20, 90, 200)).save(buffer, "PNG")
        dados = "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()
        app = Aplicacao()
        foto = app.salvar_foto({"dados": dados, "nome": "teste.png"})
        self.assertTrue(foto.get("ok"), foto)
        salvo = app.salvar_produto({"nome": "Produto de teste", "preco": 10, "fotos": [foto["foto"]]})
        self.assertTrue(salvo.get("ok"), salvo)
        produto = db.um("SELECT * FROM produtos WHERE id = ?", (salvo["id"],))
        self.assertTrue(produto["fotos"])
        caminho = config.DIR_FOTOS / json.loads(produto["fotos"])[0]
        self.assertTrue(caminho.is_file())
        self.assertGreater(caminho.stat().st_size, 1000)

    def test_importar_do_assistente_de_vendas(self):
        import sqlite3

        from marketron.core.servidor import Aplicacao

        banco = Path(config.DIR_DADOS) / "va_teste.sqlite"
        conexao = sqlite3.connect(banco)
        conexao.execute(
            "CREATE TABLE produtos (id INTEGER PRIMARY KEY, sku TEXT, titulo TEXT, tipo TEXT, "
            "categoria TEXT, marca TEXT, descricao TEXT, preco REAL, preco_promo REAL, estoque INTEGER, "
            "fotos TEXT, video TEXT, gif TEXT, link_compra TEXT, sites TEXT, status TEXT)"
        )
        conexao.execute(
            "INSERT INTO produtos VALUES (7, 'SKU-7', 'Fone do VA', 'produto', 'Áudio', 'Marca X', "
            "'Fone com estojo.', 79.9, 59.9, 5, '[]', '', '', 'https://loja/7', "
            "'[\"Shopee\"]', 'ativo')"
        )
        conexao.commit()
        conexao.close()
        resultado = Aplicacao().importar_va({"caminho": str(banco)})
        self.assertTrue(resultado.get("ok"), resultado)
        produto = db.um("SELECT * FROM produtos WHERE va_id = 7")
        self.assertIsNotNone(produto)
        self.assertEqual(produto["nome"], "Fone do VA")
        self.assertEqual(produto["origem"], "va")

    def test_anuncio_em_varios_formatos(self):
        produto = db.um("SELECT * FROM produtos ORDER BY id LIMIT 1")
        resultado = obter("M05").rodar({"produto_id": produto["id"],
                                        "formatos": ["feed", "story", "loja"]})
        self.assertEqual(resultado["status"], "ok")
        formatos = {peca["formato"] for peca in resultado["saida"]["pecas"]}
        self.assertEqual(formatos, {"feed", "story", "loja"})
        for peca in resultado["saida"]["pecas"]:
            self.assertTrue(Path(peca["arquivo"]).is_file())


class TestePaginaDoNavegador(TesteBase):
    def test_le_nome_e_preco_do_texto_copiado(self):
        from marketron.integracoes import catalogo

        texto = ("Capa de Almofada Azul\nR$ 39,90\n12 vendidos\n"
                 "Organizador de Gaveta KIT 3\nR$ 27,50\nCupom R$ 5,00\n")
        resultado = catalogo.importar_pagina(texto)
        self.assertTrue(resultado.get("ok"))
        self.assertEqual(resultado["criados"], 2)
        self.assertTrue(db.um("SELECT id FROM produtos WHERE nome = ?",
                              ("Capa de Almofada Azul",)))
        self.assertTrue(db.um("SELECT id FROM produtos WHERE nome = ?",
                              ("Organizador de Gaveta KIT 3",)))
        self.assertFalse(db.um("SELECT id FROM produtos WHERE nome LIKE 'Cupom%'"))

    def test_junta_nome_com_link_quando_a_lista_vem_igual(self):
        from marketron.integracoes import catalogo

        texto = ("https://shopee.com.br/Capa-Azul-i.111.222\nCapa Azul\nR$ 39,90\n"
                 "https://shopee.com.br/Fone-Bluetooth-i.333.444\nFone Bluetooth\nR$ 89,90\n")
        resultado = catalogo.importar_pagina(texto)
        self.assertTrue(resultado.get("ok"))
        self.assertEqual(resultado["links"], 2)
        self.assertEqual(resultado["itens"], 2)
        linha = db.um("SELECT nome, preco, link_compra FROM produtos WHERE nome = ?", ("Capa Azul",))
        self.assertIsNotNone(linha)
        self.assertEqual(linha["link_compra"], "https://shopee.com.br/Capa-Azul-i.111.222")
        self.assertAlmostEqual(float(linha["preco"]), 39.9, places=2)

    def test_pagina_vazia_pede_para_copiar(self):
        from marketron.integracoes import catalogo

        self.assertIn("erro", catalogo.importar_pagina("   "))


class TesteCartoesDaPagina(TesteBase):
    HTML = (
        '<div class="card"><a href="https://shopee.com.br/Capa-Azul-i.111.222">'
        '<img data-src="https://down-br.img.susercontent.com/file/abc111" alt="Capa Azul"></a>'
        '<div>R$ 39,90</div></div>'
        '<div class="card"><a href="https://shopee.com.br/Fone-i.333.444">'
        '<img src="https://down-br.img.susercontent.com/file/abc222" alt="Fone Bluetooth"></a>'
        '<div>R$ 1.299,00</div></div>'
    )

    def test_le_link_nome_preco_e_foto(self):
        from marketron.integracoes import catalogo

        cartoes = catalogo.cartoes_da_pagina(self.HTML)
        self.assertEqual(len(cartoes), 2)
        self.assertEqual(cartoes[0]["nome"], "Capa Azul")
        self.assertAlmostEqual(cartoes[0]["preco"], 39.9, places=2)
        self.assertEqual(cartoes[0]["imagem"], "https://down-br.img.susercontent.com/file/abc111")
        self.assertEqual(cartoes[1]["link"], "https://shopee.com.br/Fone-i.333.444")
        self.assertAlmostEqual(cartoes[1]["preco"], 1299.0, places=2)

    def test_pagina_sem_cartao_devolve_vazio(self):
        from marketron.integracoes import catalogo

        self.assertEqual(catalogo.cartoes_da_pagina("<html><body>nada</body></html>"), [])


class TesteColetaDosLinks(TesteBase):
    def test_coletar_pagina_abre_cada_link(self):
        from marketron.integracoes import catalogo

        links = ["https://shopee.com.br/Produto-A-i.900.901",
                 "https://shopee.com.br/Produto-B-i.900.902"]
        resultado = catalogo.coletar_pagina(links, ["Produto A"], [10.0])
        self.assertTrue(resultado.get("ok"))
        self.assertEqual(resultado["criados"], 2)
        for link in links:
            self.assertTrue(db.um("SELECT id FROM produtos WHERE link_compra = ?", (link,)))
        linha = db.um("SELECT nome, preco FROM produtos WHERE link_compra = ?", (links[0],))
        self.assertEqual(linha["nome"], "Produto A")
        self.assertAlmostEqual(float(linha["preco"]), 10.0, places=2)

    def test_pagina_com_link_roda_em_segundo_plano(self):
        import time
        from unittest.mock import patch

        from marketron.core.servidor import Aplicacao
        from marketron.integracoes import catalogo

        with patch.object(catalogo, "coletar", side_effect=OSError("sem rede")):
            app = Aplicacao()
            status, corpo = app.despachar(
                "POST", "/api/catalogo/pagina",
                {"texto": "https://shopee.com.br/Capa-X-i.777.888\nCapa X\nR$ 12,00"})
            self.assertEqual(status, 200)
            self.assertEqual(corpo.get("estado"), "lendo")
            for _ in range(40):
                time.sleep(0.05)
                _, estado = app.despachar("GET", "/api/catalogo/pagina", {})
                if estado.get("estado") != "lendo":
                    break
        self.assertEqual(estado.get("estado"), "pronto")
        self.assertEqual(estado.get("criados"), 1)
        linha = db.um("SELECT nome, preco FROM produtos WHERE link_compra = ?",
                      ("https://shopee.com.br/Capa-X-i.777.888",))
        self.assertIsNotNone(linha)
        self.assertEqual(linha["nome"], "Capa X")

    def test_seletor_de_arquivo_sem_janela_avisa(self):
        from marketron.core.servidor import Aplicacao

        status, corpo = Aplicacao().despachar("POST", "/api/loja/arquivo", {})
        self.assertEqual(status, 200)
        self.assertIn("erro", corpo)


class TesteDeteccaoDeLoja(TesteBase):
    def test_reconhece_plataformas(self):
        from marketron.integracoes import catalogo

        self.assertEqual(catalogo.detectar_plataforma("shopee.com.br"), "Shopee")
        self.assertEqual(catalogo.detectar_plataforma("lista.mercadolivre.com.br"), "Mercado Livre")
        self.assertEqual(catalogo.detectar_plataforma("loja.com", "cdn.shopify.com"), "Shopify")
        self.assertEqual(catalogo.detectar_plataforma("loja.com", "wp-content/plugins/woocommerce"), "WooCommerce")

    def test_cadeia_cai_no_shopify_quando_os_outros_falham(self):
        from unittest.mock import patch

        from marketron.integracoes import catalogo

        resposta = json.dumps({"products": [
            {"title": "Capa Azul", "handle": "capa-azul",
             "variants": [{"price": "39.90"}], "images": [{"src": "https://cdn/img.jpg"}]},
            {"title": "Fone TWS", "handle": "fone-tws",
             "variants": [{"price": "129.90"}], "images": []},
        ]})

        def buscar(url, tempo=12, limite=900000):
            if "/products.json" in url:
                return resposta
            raise OSError("sem página")

        with patch.object(catalogo, "_buscar", side_effect=buscar):
            resultado = catalogo.coletar_loja_auto("https://loja-teste.com")
        self.assertTrue(resultado.get("ok"))
        self.assertEqual(resultado["plataforma"], "Shopify")
        self.assertEqual(len(resultado["itens"]), 2)
        self.assertAlmostEqual(resultado["itens"][0]["preco"], 39.9, places=2)
        self.assertEqual(resultado["itens"][0]["link"], "https://loja-teste.com/products/capa-azul")
        self.assertTrue(any(t["caminho"] == "Shopify" for t in resultado["tentativas"]))

    def test_loja_bloqueada_explica_o_que_tentou(self):
        from unittest.mock import patch

        from marketron.integracoes import catalogo

        with patch.object(catalogo, "_buscar", side_effect=OSError("bloqueado")):
            resultado = catalogo.coletar_loja_auto("https://shopee.com.br/minha-loja")
        self.assertFalse(resultado.get("ok"))
        self.assertIn("dica", resultado)
        self.assertGreaterEqual(len(resultado["tentativas"]), 3)

    def test_resolver_codigos_de_anuncio(self):
        from marketron.integracoes import catalogo

        self.assertEqual(catalogo.resolver_anuncio("https://shopee.com.br/x-i.1.2")[0]["url"],
                         "https://shopee.com.br/x-i.1.2")
        self.assertEqual(catalogo.resolver_anuncio("i.123.456")[0]["url"],
                         "https://shopee.com.br/i.123.456")
        ml = catalogo.resolver_anuncio("MLB3456789012")[0]["url"]
        self.assertEqual(ml, "https://www.mercadolivre.com.br/p/MLB3456789012")
        self.assertEqual(len(catalogo.resolver_anuncio("123 456")), 2)
        self.assertEqual(catalogo.resolver_anuncio(""), [])

    def test_salvar_itens_cria_produto_com_link(self):
        from unittest.mock import patch

        from marketron.integracoes import catalogo

        with patch.object(catalogo, "_baixar_imagem", return_value=""):
            resultado = catalogo.salvar_itens([
                {"nome": "Produto da Loja X", "preco": 19.9,
                 "link": "https://loja-x.com/products/produto", "imagem": ""},
            ])
        self.assertEqual(resultado["criados"], 1)
        self.assertTrue(db.um("SELECT id FROM produtos WHERE link_compra = ?",
                              ("https://loja-x.com/products/produto",)))


class TesteServidor(TesteBase):
    def test_rotas_principais(self):
        from marketron.core.servidor import Aplicacao

        aplicacao = Aplicacao()
        for rota in ["/api/inicio", "/api/produtos", "/api/campanhas", "/api/motores",
                     "/api/integracoes",
                     "/api/agenda", "/api/regras", "/api/config", "/api/relatorios",
                     "/api/estrategias"]:
            status, corpo = aplicacao.despachar("GET", rota, {})
            self.assertEqual(status, 200, rota)
            self.assertIsInstance(corpo, dict)

    def test_loja_shopee_abre_no_navegador(self):
        from unittest.mock import patch

        from marketron.core.servidor import Aplicacao

        with patch("webbrowser.open", return_value=True) as abrir:
            status, corpo = Aplicacao().despachar(
                "POST", "/api/loja/navegador", {"url": "shopee.com.br/douglascorracavasso"})
        self.assertEqual(status, 200)
        self.assertTrue(corpo.get("ok"))
        self.assertEqual(corpo.get("url"), "https://shopee.com.br/douglascorracavasso")
        self.assertEqual(abrir.call_count, 1)

    def test_loja_shopee_na_janela_abre_navegador_de_verdade(self):
        from unittest.mock import patch

        from marketron.core.servidor import Aplicacao

        with patch("webbrowser.open", return_value=True) as abrir:
            status, corpo = Aplicacao().despachar(
                "POST", "/api/loja/janela", {"url": "https://shopee.com.br/douglascorracavasso"})
        self.assertEqual(status, 200)
        self.assertTrue(corpo.get("ok"))
        self.assertEqual(corpo.get("modo"), "navegador")
        self.assertEqual(abrir.call_count, 1)

    def test_navegador_indisponivel_avisa(self):
        from unittest.mock import patch

        from marketron.core.servidor import Aplicacao

        with patch("webbrowser.open", return_value=False):
            status, corpo = Aplicacao().despachar(
                "POST", "/api/loja/navegador", {"url": "shopee.com.br/douglascorracavasso"})
        self.assertEqual(status, 200)
        self.assertIn("erro", corpo)
        self.assertIn("shopee.com.br/douglascorracavasso", corpo.get("dica", ""))

    def test_rota_inexistente(self):
        from marketron.core.servidor import Aplicacao

        status, _ = Aplicacao().despachar("GET", "/api/nao-existe", {})
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
