"""Servidor local: API JSON + interface, servida só em 127.0.0.1."""
from __future__ import annotations

import base64
import io
import json
import mimetypes
import re
import shutil
import sqlite3
import threading
import urllib.parse
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from .. import config
from ..core import aprovacao as modulo_aprovacao
import time

from ..core import db, regras
from ..core.guarda import Guarda
from ..integracoes import catalogo, va
from ..motores import fichas, obter


def _numero(valor, padrao=0):
    try:
        return int(float(valor))
    except (TypeError, ValueError):
        return padrao


def _decimal(valor, padrao=0.0):
    try:
        return float(valor)
    except (TypeError, ValueError):
        return padrao


def _texto(valor, padrao=""):
    return str(valor).strip() if valor not in (None, "") else padrao


def _lista(valor: Any) -> list[str]:
    if valor in (None, "", []):
        return []
    if isinstance(valor, list):
        return [str(item).strip() for item in valor if str(item).strip()]
    texto = str(valor).strip()
    if texto.startswith("["):
        try:
            dados = json.loads(texto)
            if isinstance(dados, list):
                return [str(item).strip() for item in dados if str(item).strip()]
        except json.JSONDecodeError:
            pass
    separador = ";" if ";" in texto else ","
    return [parte.strip() for parte in texto.split(separador) if parte.strip()]


def _fotos_do_produto(linha: dict) -> list[str]:
    return _lista(linha.get("fotos"))


class Aplicacao:
    """Regras de negócio atrás da API; cada rota é uma função curta."""

    def __init__(self) -> None:
        db.inicializar()

    # ---------------------------------------------------------------- painel
    def inicio(self) -> dict:
        produtos = db.escalar("SELECT COUNT(*) FROM produtos")
        campanhas = db.escalar("SELECT COUNT(*) FROM campanhas WHERE status = 'ativa'")
        alcance = db.escalar(
            "SELECT COALESCE(SUM(alcance), 0) FROM metricas WHERE data >= date('now', '-30 day')"
        )
        cliques = db.escalar(
            "SELECT COALESCE(SUM(cliques), 0) FROM metricas WHERE data >= date('now', '-30 day')"
        )
        conversoes = db.escalar(
            "SELECT COALESCE(SUM(conversoes), 0) FROM metricas WHERE data >= date('now', '-30 day')"
        )
        por_canal = db.consultar(
            "SELECT canal, SUM(alcance) AS alcance, SUM(cliques) AS cliques FROM metricas "
            "WHERE data >= date('now', '-30 day') GROUP BY canal ORDER BY alcance DESC"
        )
        fila = db.consultar(
            "SELECT a.id, a.canal, a.quando, a.status, "
            "COALESCE(c.titulo, 'Planejamento de ' || a.canal) AS titulo FROM agenda a "
            "LEFT JOIN conteudos c ON c.id = a.conteudo_id ORDER BY datetime(a.quando) LIMIT 8"
        )
        execucoes = db.consultar(
            "SELECT motor, status, resumo, fim FROM motor_execucoes ORDER BY id DESC LIMIT 12"
        )
        return {
            "produtos": produtos,
            "campanhas_ativas": campanhas,
            "alcance_30d": alcance,
            "cliques_30d": cliques,
            "conversoes_30d": conversoes,
            "publicidade": 0.0,
            "canais": por_canal,
            "fila": fila,
            "execucoes": execucoes,
            "pausado": Guarda.pausado(),
            "modo_gratuito": Guarda.modo_gratuito(),
            "orcamento_mensal": Guarda.orcamento_mensal(),
            "nivel_automacao": db.config_obter("nivel_automacao", 1),
            "eventos": db.consultar("SELECT * FROM eventos ORDER BY id DESC LIMIT 10"),
            "va": va.resumo(),
        }

    # -------------------------------------------------------------- produtos
    def listar_produtos(self) -> dict:
        produtos = db.consultar("SELECT * FROM produtos ORDER BY nome")
        for produto in produtos:
            produto["fotos"] = _fotos_do_produto(produto)
            produto["preco_exibir"] = (
                float(produto.get("preco_promocional") or 0)
                or float(produto.get("preco") or 0)
            )
            produto["capa"] = produto["fotos"][0] if produto["fotos"] else None
        return {"produtos": produtos, "va": va.resumo()}

    def salvar_produto(self, dados: dict) -> dict:
        identificador = _numero(dados.get("id"))
        nome = _texto(dados.get("nome"))
        if not nome:
            return {"erro": "Informe o nome do produto."}
        fotos = _lista(dados.get("fotos"))
        valores = (
            nome,
            _texto(dados.get("sku")),
            _texto(dados.get("tipo"), "produto"),
            _texto(dados.get("categoria")),
            _texto(dados.get("marca")),
            _texto(dados.get("descricao")),
            _texto(dados.get("publico")),
            _decimal(dados.get("preco")),
            _decimal(dados.get("preco_promocional")),
            _numero(dados.get("estoque")),
            _texto(dados.get("link_compra")),
            ",".join(_lista(dados.get("sites"))),
            _texto(dados.get("tags")),
        )
        if identificador:
            db.atualizar(
                "UPDATE produtos SET nome=?, sku=?, tipo=?, categoria=?, marca=?, descricao=?,"
                " publico=?, preco=?, preco_promocional=?, estoque=?, link_compra=?, sites=?,"
                " tags=?, fotos=?, atualizado_em=? WHERE id=?",
                valores + (json.dumps(fotos, ensure_ascii=False), db.agora(), identificador),
            )
            self._fixar_fotos(identificador, fotos)
            return {"ok": True, "id": identificador}
        novo = db.inserir(
            "INSERT INTO produtos (nome, sku, tipo, categoria, marca, descricao, publico, preco,"
            " preco_promocional, estoque, link_compra, sites, tags, fotos, origem, criado_em, atualizado_em)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'local', ?, ?)",
            valores + (json.dumps(fotos, ensure_ascii=False), db.agora(), db.agora()),
        )
        self._fixar_fotos(novo, fotos)
        return {"ok": True, "id": novo}

    def _fixar_fotos(self, produto_id: int, fotos: list[str]) -> None:
        """Move as fotos enviadas antes do cadastro para a pasta do produto."""
        destino = config.DIR_FOTOS / str(produto_id)
        destino.mkdir(parents=True, exist_ok=True)
        finais: list[str] = []
        for foto in fotos:
            relativo = Path(foto)
            partes = relativo.parts
            if len(partes) == 2 and partes[0].startswith("r"):
                origem = config.DIR_FOTOS / partes[0] / partes[1]
                if origem.exists():
                    shutil.move(str(origem), str(destino / partes[1]))
                    finais.append(f"{produto_id}/{partes[1]}")
                    continue
            if len(partes) == 2 and partes[0] == str(produto_id):
                finais.append(foto)
        rascunho = config.DIR_FOTOS / "rascunho"
        if rascunho.exists():
            for pasta in rascunho.iterdir():
                if pasta.is_dir() and not any(pasta.iterdir()):
                    pasta.rmdir()
        if finais:
            db.atualizar("UPDATE produtos SET fotos = ? WHERE id = ?",
                         (json.dumps(finais, ensure_ascii=False), produto_id))

    def salvar_foto(self, dados: dict) -> dict:
        """Recebe a foto em base64 (arrastada ou escolhida na ficha) e guarda em disco."""
        bruto = dados.get("dados") or ""
        if "," in bruto and bruto.strip().lower().startswith("data:"):
            bruto = bruto.split(",", 1)[1]
        try:
            conteudo = base64.b64decode(bruto, validate=False)
        except (ValueError, TypeError):
            return {"erro": "Arquivo de imagem inválido."}
        if len(conteudo) > 24 * 1024 * 1024:
            return {"erro": "Imagem muito grande (limite de 24 MB)."}
        produto_id = _numero(dados.get("produto_id"))
        token = str(produto_id) if produto_id else _texto(dados.get("rascunho")) or f"r{uuid.uuid4().hex[:10]}"
        pasta = config.DIR_FOTOS / token
        pasta.mkdir(parents=True, exist_ok=True)
        nome = f"{uuid.uuid4().hex[:10]}.jpg"
        destino = pasta / nome
        try:
            from PIL import Image

            imagem = Image.open(io.BytesIO(conteudo)).convert("RGB")
            imagem.thumbnail((1600, 1600))
            imagem.save(destino, "JPEG", quality=88, optimize=True)
        except Exception:  # noqa: BLE001 - se o Pillow não abrir, guarda o original
            extensao = (Path(_texto(dados.get("nome"), "foto.png")).suffix or ".png").lower()
            if extensao not in (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"):
                extensao = ".png"
            destino = pasta / f"{uuid.uuid4().hex[:10]}{extensao}"
            destino.write_bytes(conteudo)
        return {"ok": True, "foto": f"{token}/{destino.name}", "token": token}

    def excluir_produto(self, identificador: int) -> dict:
        produto = db.um("SELECT nome FROM produtos WHERE id = ?", (identificador,))
        db.atualizar("DELETE FROM produtos WHERE id = ?", (identificador,))
        pasta = config.DIR_FOTOS / str(identificador)
        if pasta.exists():
            shutil.rmtree(pasta, ignore_errors=True)
        if produto:
            db.registrar_evento("info", "catálogo", f"Produto removido: {produto['nome']}")
        return {"ok": True}

    def importar_va(self, dados: dict) -> dict:
        """Traz o catálogo do Assistente de Vendas sem tocar no banco dele."""
        caminho = _texto(dados.get("caminho"))
        if caminho:
            db.config_definir("va_banco", caminho)
        itens = va.produtos(caminho or None)
        if not itens:
            return {"ok": False, "erro": va.mensagem_indisponivel(),
                    "caminho": str(va.caminho_banco() or caminho or "")}
        criados = atualizados = fotos_copiadas = 0
        for item in itens:
            existente = db.um("SELECT id, fotos, publico FROM produtos WHERE va_id = ?", (item["va_id"],))
            fotos = self._copiar_fotos_va(item, existente["id"] if existente else None)
            fotos_copiadas += len(fotos)
            publico = (existente.get("publico") if existente else "") or "quem compra online"
            if existente:
                atuais = _lista(existente.get("fotos"))
                finais = fotos or atuais
                db.atualizar(
                    "UPDATE produtos SET nome=?, sku=?, tipo=?, categoria=?, marca=?, descricao=?,"
                    " publico=?, preco=?, preco_promocional=?, estoque=?, link_compra=?, sites=?,"
                    " fotos=?, origem='va', atualizado_em=? WHERE id=?",
                    (item["nome"], item["sku"], item["tipo"] or "produto", item["categoria"],
                     item["marca"], item["descricao"], publico, item["preco"],
                     item["preco_promo"], item["estoque"], item["link_compra"],
                     ",".join(item["sites"]), json.dumps(finais, ensure_ascii=False),
                     db.agora(), existente["id"]),
                )
                atualizados += 1
                continue
            novo = db.inserir(
                "INSERT INTO produtos (nome, sku, tipo, categoria, marca, descricao, publico, preco,"
                " preco_promocional, estoque, link_compra, sites, tags, fotos, va_id, origem,"
                " criado_em, atualizado_em) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '', ?, ?, 'va', ?, ?)",
                (item["nome"], item["sku"], item["tipo"] or "produto", item["categoria"],
                 item["marca"], item["descricao"], publico, item["preco"], item["preco_promo"],
                 item["estoque"], item["link_compra"], ",".join(item["sites"]),
                 json.dumps(fotos, ensure_ascii=False), item["va_id"], db.agora(), db.agora()),
            )
            self._fixar_fotos(novo, fotos)
            criados += 1

        db.registrar_evento(
            "info", "assistente de vendas",
            f"Catálogo sincronizado: {criados} novos, {atualizados} atualizados, {fotos_copiadas} fotos.",
        )
        return {"ok": True, "criados": criados, "atualizados": atualizados,
                "fotos": fotos_copiadas, "total": len(itens),
                "caminho": str(va.caminho_banco() or caminho or "")}

    def _copiar_fotos_va(self, item: dict, produto_id: int | None) -> list[str]:
        if not item.get("fotos"):
            return []
        origem = Path(item.get("pasta_va") or ".")
        token = str(produto_id) if produto_id else f"r{uuid.uuid4().hex[:10]}"
        pasta = config.DIR_FOTOS / token
        pasta.mkdir(parents=True, exist_ok=True)
        copiadas: list[str] = []
        for foto in item["fotos"]:
            candidato = Path(foto)
            if not candidato.is_absolute():
                candidato = origem / foto
            if not candidato.is_file():
                continue
            nome = f"{uuid.uuid4().hex[:10]}{candidato.suffix.lower() or '.jpg'}"
            try:
                shutil.copy2(candidato, pasta / nome)
            except OSError:
                continue
            copiadas.append(f"{token}/{nome}")
        return copiadas

    # -------------------------------------------------------------- fotos
    def foto(self, relativo: str) -> Path | None:
        destino = (config.DIR_FOTOS / relativo).resolve()
        try:
            destino.relative_to(config.DIR_FOTOS.resolve())
        except ValueError:
            return None
        return destino if destino.is_file() else None

    # ------------------------------------------------------------- campanhas
    def listar_campanhas(self) -> dict:
        return {"campanhas": db.consultar(
            "SELECT c.*, p.nome AS produto, b.modelo_id, (b.campanha_id IS NOT NULL) AS tem_briefing "
            "FROM campanhas c LEFT JOIN produtos p ON p.id = c.produto_id "
            "LEFT JOIN briefings_campanha b ON b.campanha_id=c.id ORDER BY c.id DESC"
        )}

    def listar_modelos_campanha(self) -> dict:
        from . import modelos_campanha
        return {"modelos": modelos_campanha.listar()}

    def criar_modelo_campanha(self, dados: dict) -> dict:
        from . import modelos_campanha
        try:
            return modelos_campanha.criar(dados)
        except ValueError as erro:
            return {"erro": str(erro)}

    def aplicar_modelo_campanha(self, identificador: int, dados: dict) -> dict:
        from . import modelos_campanha
        try:
            return modelos_campanha.aplicar(identificador, dados)
        except ValueError as erro:
            return {"erro": str(erro)}

    def salvar_campanha(self, dados: dict) -> dict:
        identificador = _numero(dados.get("id"))
        valores = (
            _texto(dados.get("nome"), "Nova campanha"), _numero(dados.get("produto_id")) or None,
            _texto(dados.get("objetivo"), "alcance"), _texto(dados.get("status"), "planejada"),
            _numero(dados.get("nivel_automacao"), 1), _decimal(dados.get("orcamento")),
            _texto(dados.get("inicio")), _texto(dados.get("fim")),
        )
        if identificador:
            db.atualizar(
                "UPDATE campanhas SET nome=?, produto_id=?, objetivo=?, status=?, nivel_automacao=?, orcamento=?, inicio=?, fim=? WHERE id=?",
                valores + (identificador,),
            )
            return {"ok": True, "id": identificador}
        novo = db.inserir(
            "INSERT INTO campanhas (nome, produto_id, objetivo, status, nivel_automacao, orcamento, inicio, fim, criado_em)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            valores + (db.agora(),),
        )
        return {"ok": True, "id": novo}

    # -------------------------------------------------------------- conteúdo
    def listar_conteudos(self) -> dict:
        return {"conteudos": db.consultar(
            "SELECT c.*, p.nome AS produto FROM conteudos c LEFT JOIN produtos p ON p.id = c.produto_id "
            "ORDER BY c.id DESC LIMIT 60"
        )}

    def abrir_conteudo(self, identificador: int) -> dict:
        conteudo = db.um("SELECT * FROM conteudos WHERE id = ?", (identificador,))
        return {"conteudo": conteudo} if conteudo else {"erro": "Conteúdo não encontrado."}

    def aprovar_conteudo(self, identificador: int) -> dict:
        return modulo_aprovacao.registrar(identificador, "ok")

    def coletar_anuncio(self, dados: dict) -> dict:
        texto = dados.get("url") or dados.get("codigo") or ""
        candidatos = catalogo.resolver_anuncio(texto)
        if not candidatos:
            return {"erro": "Não entendi o código do anúncio.",
                    "dica": "Cole o link completo do anúncio (https://…) ou o código i.123.456."}
        tentativas: list[str] = []
        for candidato in candidatos:
            try:
                resultado = catalogo.coletar(candidato["url"], dados)
            except Exception as erro:  # noqa: BLE001 - tenta o próximo formato
                resultado = {"erro": str(erro)}
            if resultado.get("ok"):
                resultado["produtos"] = self.listar_produtos().get("produtos", [])
                resultado["tentativas"] = tentativas + [f"{candidato['rotulo']}: funcionou"]
                resultado["resumo"] = (f"Anúncio lido por {candidato['rotulo']}: "
                                       f"“{resultado.get('titulo', '')}”.")
                return resultado
            tentativas.append(f"{candidato['rotulo']}: {resultado.get('erro') or 'nada'}")
        return {"erro": "Não consegui ler esse anúncio em nenhum formato.",
                "dica": ("Tentei " + " | ".join(tentativas) +
                         ". Abra o anúncio no navegador e cole o link completo."),
                "tentativas": tentativas}

    def estado_loja(self) -> dict:
        estado = getattr(Aplicacao, "loja_estado", None) or {"estado": "parado"}
        if estado.get("estado") == "pronto":
            estado = dict(estado)
            estado["produtos"] = self.listar_produtos().get("produtos", [])
        return estado

    def coletar_loja(self, dados: dict) -> dict:
        """Detecta a plataforma e tenta os caminhos em cadeia, em segundo plano."""
        url = dados.get("url") or ""
        if not url.strip():
            return {"erro": "Informe o link da loja."}
        if getattr(Aplicacao, "loja_estado", {}).get("estado") == "lendo":
            return {"ok": True, "estado": "lendo", "resumo": "Ainda lendo a loja…"}
        Aplicacao.loja_estado = {"estado": "lendo", "fase": "detectando", "feitos": 0,
                                 "total": 0, "criados": 0, "inicio": db.agora()}

        def progresso(feitos: int, total: int, criados: int, repetidos: int) -> None:
            estado = dict(Aplicacao.loja_estado)
            estado.update({"feitos": feitos, "total": total, "criados": criados,
                           "repetidos": repetidos})
            Aplicacao.loja_estado = estado

        def rodar() -> None:
            try:
                leitura = catalogo.coletar_loja_auto(url, limite=int(dados.get("limite") or 200))
                if not leitura.get("ok"):
                    Aplicacao.loja_estado = {"estado": "erro", **leitura}
                    return
                Aplicacao.loja_estado = {**Aplicacao.loja_estado, "fase": "salvando",
                                         "plataforma": leitura.get("plataforma"),
                                         "caminho": leitura.get("caminho"),
                                         "tentativas": leitura.get("tentativas"),
                                         "total": len(leitura["itens"])}
                salvo = catalogo.salvar_itens(leitura["itens"], progresso=progresso)
                Aplicacao.loja_estado = {
                    "estado": "pronto", **salvo,
                    "plataforma": leitura.get("plataforma"), "caminho": leitura.get("caminho"),
                    "tentativas": leitura.get("tentativas"), "total": len(leitura["itens"]),
                    "feitos": len(leitura["itens"]),
                    "resumo": (f"{salvo.get('criados', 0)} produto(s) da loja "
                               f"({leitura.get('plataforma')} · {leitura.get('caminho')}); "
                               f"{salvo.get('repetidos', 0)} já existiam."),
                }
            except Exception as erro:  # noqa: BLE001 - nunca deixa a tela girando
                Aplicacao.loja_estado = {"estado": "erro", "erro": f"A coleta parou: {erro}"}

        threading.Thread(target=rodar, daemon=True).start()
        return {"ok": True, "estado": "lendo",
                "resumo": "Detectando a plataforma e tentando os caminhos da loja…"}

    def coletar_links(self, dados: dict) -> dict:
        lista = dados.get("urls") or []
        if isinstance(lista, str):
            lista = [linha for linha in lista.splitlines() if linha.strip()]
        resultado = catalogo.coletar_links([str(item) for item in lista])
        resultado["produtos"] = self.listar_produtos().get("produtos", [])
        return resultado

    def importar_tabela(self, dados: dict) -> dict:
        resultado = catalogo.importar_tabela(dados.get("tabela") or "")
        if resultado.get("ok"):
            resultado["produtos"] = self.listar_produtos().get("produtos", [])
        return resultado

    def estado_pagina(self) -> dict:
        estado = getattr(Aplicacao, "pagina_estado", None) or {"estado": "parado"}
        if estado.get("estado") == "pronto":
            estado = dict(estado)
            estado["produtos"] = self.listar_produtos().get("produtos", [])
        return estado

    def importar_pagina(self, dados: dict) -> dict:
        """Importa da página do navegador; com links, coleta cada um sem abrir janela."""
        texto = dados.get("texto") or ""
        links = catalogo.links_da_pagina(texto)
        if links:
            if getattr(Aplicacao, "pagina_estado", {}).get("estado") == "lendo":
                return {"ok": True, "estado": "lendo",
                        "resumo": "Ainda abrindo os links dos produtos…"}
            itens = catalogo.itens_da_pagina(texto)
            Aplicacao.pagina_estado = {"estado": "lendo", "total": len(links), "feitos": 0,
                                       "criados": 0, "repetidos": 0, "inicio": db.agora()}

            def progresso(feitos: int, total: int, criados: int, repetidos: int) -> None:
                Aplicacao.pagina_estado = {"estado": "lendo", "total": total, "feitos": feitos,
                                           "criados": criados, "repetidos": repetidos,
                                           "inicio": Aplicacao.pagina_estado.get("inicio")}

            def rodar() -> None:
                try:
                    resultado = catalogo.coletar_pagina(
                        links, [nome for nome, _ in itens], [preco for _, preco in itens],
                        progresso=progresso)
                except Exception as erro:  # noqa: BLE001 - nunca deixa a tela girando
                    resultado = {"erro": f"A coleta parou: {erro}"}
                final = dict(resultado)
                final["estado"] = "pronto" if resultado.get("ok") else "erro"
                final["total"] = len(links)
                final["feitos"] = Aplicacao.pagina_estado.get("feitos", 0)
                Aplicacao.pagina_estado = final

            threading.Thread(target=rodar, daemon=True).start()
            return {"ok": True, "estado": "lendo", "total": len(links), "links": len(links),
                    "itens": len(itens),
                    "resumo": (f"Abri {len(links)} link(s) de produto para ler os dados, "
                               "sem mostrar nada na tela…")}
        resultado = catalogo.importar_pagina(texto)
        if resultado.get("ok"):
            resultado["produtos"] = self.listar_produtos().get("produtos", [])
        return resultado

    def pagina_recente(self, dados: dict) -> dict:
        """Usa o HTML mais recente que o navegador salvou (Ctrl+S), sem seletor de arquivo."""
        caminho = catalogo.pagina_salva_recente(int(dados.get("minutos") or 90))
        if not caminho:
            return {"erro": "Não achei uma página salva agora.",
                    "dica": "No navegador, abra a loja e salve com Ctrl+S (vai para Downloads)."}
        try:
            html = Path(caminho).read_text(encoding="utf-8", errors="ignore")
        except OSError as erro:
            return {"erro": f"Não consegui ler {Path(caminho).name} ({erro})."}
        resultado = self.importar_pagina({"texto": html})
        resultado["arquivo"] = Path(caminho).name
        return resultado

    def abrir_arquivo_loja(self, dados: dict) -> dict:
        """Deixa escolher a página da loja salva pelo navegador (Ctrl+S) e lê os links."""
        try:
            import webview  # type: ignore

            janelas = getattr(webview, "windows", None) or []
            if not janelas:
                raise RuntimeError("a janela do programa não está aberta")
            escolhido = janelas[0].create_file_dialog(
                webview.OPEN_DIALOG, allow_multiple=False,
                file_types=("Página salva (*.html;*.htm)", "Todos os arquivos (*.*)"))
        except Exception as erro:  # noqa: BLE001
            return {"erro": "Não consegui abrir o seletor de arquivo.",
                    "dica": f"Cole a página no campo ao lado. ({erro})"}
        if not escolhido:
            return {"ok": True, "resumo": "Nenhum arquivo escolhido."}
        caminho = escolhido[0] if isinstance(escolhido, (list, tuple)) else str(escolhido)
        try:
            html = Path(caminho).read_text(encoding="utf-8", errors="ignore")
        except OSError as erro:
            return {"erro": f"Não consegui ler o arquivo ({erro})."}
        return self.importar_pagina({"texto": html})

    @staticmethod
    def abrir_no_navegador(url: str) -> bool:
        """Abre a URL numa aba do navegador de verdade do usuário."""
        try:
            import webbrowser

            return bool(webbrowser.open(url, new=2))
        except Exception:  # noqa: BLE001 - sem navegador padrão, cai no aviso
            return False

    def abrir_navegador_loja(self, dados: dict) -> dict:
        """Abre a loja no navegador do sistema — onde o login do Google funciona."""
        url = catalogo.normalizar(dados.get("url") or "")
        if not url:
            return {"erro": "Informe o link da loja."}
        if not self.abrir_no_navegador(url):
            return {"erro": "Não consegui abrir o navegador.",
                    "dica": f"Abra o link na mão: {url}"}
        return {"ok": True, "modo": "navegador", "url": url,
                "resumo": "Abri a loja numa aba do seu navegador."}

    def abrir_janela_loja(self, dados: dict) -> dict:
        url = catalogo.normalizar(dados.get("url") or "")
        if not url:
            return {"erro": "Informe o link da loja."}
        if "shopee" in url.lower():
            if self.abrir_no_navegador(url):
                return {
                    "ok": True,
                    "modo": "navegador",
                    "url": url,
                    "resumo": ("Abri a loja numa aba do seu navegador — é lá que o login do Google "
                               "funciona. Depois: Meus Produtos → Exportar e cole a tabela aqui, "
                               "ou copie os links dos produtos."),
                }
            return {
                "erro": "A Shopee não aceita login dentro do programa.",
                "dica": ("Abra a loja no navegador (o login do Google só funciona lá), exporte em "
                         "Meus Produtos → Exportar e cole a tabela aqui, ou cole os links dos produtos."),
                "modo": "bloqueada",
            }
        try:
            import webview  # type: ignore
        except ImportError:
            return {"erro": "A janela de login só existe na versão desktop do Marketron.",
                    "dica": "Abra pelo Marketron.exe ou cole os links dos produtos."}
        try:
            janela = webview.create_window("Loja — faça login e capture", url,
                                           width=1120, height=820)
            Aplicacao.janela_loja = janela
            Aplicacao.loja_url = url
            return {"ok": True, "resumo": "Janela aberta: faça login na loja e clique em Capturar produtos."}
        except Exception as erro:  # noqa: BLE001
            return {"erro": f"Não foi possível abrir a janela ({erro}).",
                    "dica": "Cole os links dos produtos na lista."}

    def capturar_loja(self, dados: dict) -> dict:
        """Inicia a leitura em segundo plano (nunca segura a requisição)."""
        janela = getattr(Aplicacao, "janela_loja", None)
        if janela is None:
            return {"erro": "Abra a janela da loja primeiro."}
        if getattr(Aplicacao, "captura_estado", {}).get("estado") == "lendo":
            return {"ok": True, "estado": "lendo", "resumo": "Ainda lendo a página…"}
        Aplicacao.captura_estado = {"estado": "lendo", "inicio": db.agora()}

        def ler() -> None:
            roteiro = r"""(() => {
              const textoCorpo = (document.body ? document.body.innerText : '') || '';
              const alvo = textoCorpo.toLowerCase();
              let clicouPortugues = false;
              const candidatos = document.querySelectorAll('button, [role="button"], a, div, span');
              for (const el of candidatos) {
                const t = (el.innerText || '').trim().toLowerCase();
                if (!clicouPortugues && (t === 'português' || t === 'portugues' ||
                    t.startsWith('português (br)') || t.startsWith('portugues (br)'))) {
                  el.click();
                  clicouPortugues = true;
                  break;
                }
              }
              window.scrollBy(0, window.innerHeight);
              const links = new Set();
              document.querySelectorAll('a[href]').forEach(a => {
                const h = a.href || '';
                if (/-i\.\d+\.\d+/.test(h) || /\/product\/\d+/.test(h) || /MLB-?\d+/.test(h)) {
                  links.add(h.split('?')[0]);
                }
              });
              return JSON.stringify({
                href: location.href,
                titulo: document.title,
                pronto: document.readyState,
                clicou: clicouPortugues,
                texto: textoCorpo.slice(0, 400),
                links: [...links].slice(0, 80)
              });
            })()"""
            url = getattr(Aplicacao, "loja_url", "")
            for tentativa in range(10):
                try:
                    bruto = janela.evaluate_js(roteiro)
                    dados_js = json.loads(bruto or "{}")
                except Exception as erro:  # noqa: BLE001
                    dados_js = {"erro": str(erro)}
                href = str(dados_js.get("href") or "")
                if href in ("", "about:blank") and url:
                    try:
                        janela.load_url(url)
                    except Exception:  # noqa: BLE001
                        pass
                links = [str(link) for link in dados_js.get("links", [])]
                if links:
                    resultado = catalogo.coletar_links(links)
                    Aplicacao.captura_estado = {
                        "estado": "pronto",
                        "links": len(links),
                        "criados": resultado.get("criados", 0),
                        "repetidos": resultado.get("repetidos", 0),
                        "resumo": resultado.get("resumo", ""),
                        "produtos": self.listar_produtos().get("produtos", []),
                    }
                    return
                time.sleep(1.4)

            Aplicacao.captura_estado = {
                "estado": "vazio",
                "titulo": dados_js.get("titulo", ""),
                "url": dados_js.get("href", ""),
                "texto": dados_js.get("texto", ""),
                "resumo": "A página abriu, mas nenhum link de produto foi encontrado.",
                "dica": ("Se apareceu o aviso de idioma, escolha Português e clique em Capturar de novo. "
                         "Role a página até os cards dos produtos aparecerem."),
            }

        threading.Thread(target=ler, daemon=True).start()
        return {"ok": True, "estado": "lendo", "resumo": "Lendo a página da loja…"}

    def estado_captura(self) -> dict:
        estado = getattr(Aplicacao, "captura_estado", None) or {"estado": "parado"}
        return estado

    def decidir_conteudo(self, identificador: int, dados: dict) -> dict:
        decisao = str(dados.get("decisao", "")).lower()
        if decisao not in ("ok", "gostei", "aprovado", "ajuste"):
            return {"erro": "Decisão inválida."}
        return modulo_aprovacao.registrar(
            identificador,
            "ok" if decisao in ("ok", "gostei", "aprovado") else "ajuste",
            dados.get("nota") or "",
            dados.get("canais"),
        )

    def aprendizado(self) -> dict:
        return {"preferencias": modulo_aprovacao.preferencias(),
                "ultimas": db.consultar(
                    "SELECT a.*, c.titulo FROM aprovacoes a LEFT JOIN conteudos c ON c.id = a.conteudo_id "
                    "ORDER BY a.id DESC LIMIT 12")}

    def aprendizado_layout(self, dados: dict) -> dict:
        """Explicit local evaluation, never sends, schedules or approves drafts."""
        from .experiencia import rede_local
        from .layout_learning import LayoutLearning, auditar, contexto
        from ..motores.m05_designer import aplicar_briefing, montar_anuncio
        if dados.get("medir") is not True:
            return {"erro": "Confirme somente as três renderizações técnicas locais com medir=true."}
        produto_id = _numero(dados.get("produto_id"))
        produto = db.um("SELECT * FROM produtos WHERE id = ?", (produto_id,))
        formato = dados.get("formato") or "feed"
        if not produto or not isinstance(formato,str) or formato not in config.FORMATOS_ANUNCIO:
            return {"erro": "Produto ou formato inválido."}
        produto["fotos_lista"] = _lista(produto.get("fotos"))
        try:
            produto=aplicar_briefing(produto,dados)
            store=LayoutLearning(rede_local())
            ctx=contexto(produto,formato)
            advice=store.recommend(produto_id,ctx,produto["composicao"])
            result=auditar(produto,formato,montar_anuncio)
            event=store.record(produto_id,ctx,result)
            return {"ok":True,"auditoria":result,"sugestao_previa":advice,"experiencia_id":event,
                    "politica":"somente_auditoria_tecnica_local","enviado":False}
        except ValueError as exc:
            return {"erro":str(exc)}

    def previa_anuncio(self, dados: dict) -> dict:
        """Renderiza em memória, sem inserir rascunhos ou criar fila."""
        from ..motores.m05_designer import aplicar_briefing, montar_anuncio
        produto_id = _numero(dados.get("produto_id"))
        produto = db.um("SELECT * FROM produtos WHERE id = ?", (produto_id,))
        if not produto:
            return {"erro": "Escolha um produto existente."}
        formato = dados.get("formato") or "feed"
        if not isinstance(formato, str) or formato not in config.FORMATOS_ANUNCIO:
            return {"erro": "Formato inválido."}
        variante = _numero(dados.get("variante", 0))
        if variante not in (0, 1, 2):
            return {"erro": "Variante inválida."}
        produto["fotos_lista"] = _lista(produto.get("fotos"))
        try:
            produto = aplicar_briefing(produto, dados)
        except ValueError as erro:
            return {"erro": str(erro)}
        comparar = dados.get("comparar", False) is True
        quantidade = dados.get("variantes", 1)
        if comparar and (type(quantidade) is not int or quantidade not in (1, 2, 3)):
            return {"erro": "Escolha de 1 a 3 variantes."}
        indices = range(3 if formato == "carrossel" else quantidade) if comparar else (variante,)
        previas = []
        for indice in indices:
            imagem = montar_anuncio(produto, formato, int(produto["id"] or 1) * 13 + 7, indice)
            dimensoes = imagem.size
            auditoria = imagem.info.get("auditoria_visual")
            try:
                imagem.thumbnail((768, 960))
                with io.BytesIO() as buffer:
                    imagem.convert("RGB").save(buffer, "JPEG", quality=88)
                    codificado = base64.b64encode(buffer.getvalue()).decode("ascii")
            finally:
                imagem.close()
            previas.append({"imagem": "data:image/jpeg;base64," + codificado,
                            "largura": dimensoes[0], "altura": dimensoes[1],
                            "formato": formato, "variante": indice + 1, "auditoria_visual": auditoria})
        if comparar:
            return {"ok": True, "formato": formato, "previas": previas}
        return {"ok": True, **previas[0]}

    def previa_roteiro_video(self, dados: dict) -> dict:
        """Gera cartões e trilha opcional em memória, com o briefing do M06."""
        from ..motores.m05_designer import aplicar_briefing, montar_anuncio
        from ..motores.m06_videomaker import opcoes_video, roteiro_video, preparar_cena
        from ..motores.audio_local import ESTILOS, validar_volume
        from ..motores.audio_mix import preparar_narracao, mixar_audio, opcoes_narracao, ler_musica_importada
        from ..motores.audio_audit import auditar_audio
        estilo_trilha = dados.get("trilha") or "sem"
        if not isinstance(estilo_trilha, str) or (estilo_trilha not in ("sem", "importada") and estilo_trilha not in ESTILOS):
            return {"erro": "Escolha uma trilha disponível."}
        produto = db.um("SELECT * FROM produtos WHERE id = ?", (_numero(dados.get("produto_id")),))
        if not produto:
            return {"erro": "Escolha um produto existente."}
        try:
            opcoes = opcoes_video(dados)
            duracao = opcoes["duracao_video"]
            cenas = opcoes.get("cenas_video") or roteiro_video(duracao)
            volume_voz = validar_volume(dados.get("volume_voz", 100))
            voz_opcoes = opcoes_narracao(dados, duracao)
            narracao, recorte_voz = preparar_narracao(dados, duracao, voz_opcoes["inicio_voz"])
            formato = opcoes["formato_video"]
            produto = dict(produto)
            produto["fotos_lista"] = _lista(produto.get("fotos"))
            produto = aplicar_briefing(produto, dados)
            produtos_cenas = [preparar_cena(produto, cena) for cena in cenas]
            semente = int(produto["id"] or 1) * 17 + 3
            quadros = []
            inicio = 0
            for indice, (cena, dados_cena) in enumerate(zip(cenas, produtos_cenas)):
                imagem = montar_anuncio(dados_cena, formato, semente, indice)
                auditoria = imagem.info.get("auditoria_visual")
                try:
                    imagem.thumbnail((480, 720))
                    with io.BytesIO() as buffer:
                        imagem.convert("RGB").save(buffer, "JPEG", quality=82)
                        codigo = base64.b64encode(buffer.getvalue()).decode("ascii")
                finally:
                    imagem.close()
                quadros.append({"imagem": "data:image/jpeg;base64," + codigo,
                                "inicio": inicio / 10, "duracao": cena["duracao"],
                                "cena": indice + 1, "auditoria_visual": auditoria})
                inicio += round(cena["duracao"] * 10)
            musica = ler_musica_importada(dados.get("musica_wav"), estilo_trilha, dados.get("inicio_musica", 0))
            wav = mixar_audio(estilo_trilha, duracao, opcoes.get("volume_trilha", 100),
                              narracao, volume_voz, musica_importada=musica, **voz_opcoes)
            auditoria_audio = auditar_audio(wav)
            trilha = "data:audio/wav;base64," + base64.b64encode(wav).decode("ascii") if wav is not None else None
        except (ValueError, OSError) as erro:
            return {"erro": str(erro)}
        return {"ok": True, "quadros": quadros, "duracao": duracao,
                "formato": formato, "movimento": opcoes["movimento_video"],
                "transicao": opcoes.get("transicao_video", "corte"),
                "duracao_transicao": opcoes.get("duracao_transicao", 0.4),
                "audio": bool(trilha), "trilha_audio": trilha,
                "auditoria_audio": auditoria_audio,
                "estilo_trilha": estilo_trilha,
                "volume_trilha": opcoes.get("volume_trilha", 100) if estilo_trilha != "sem" else 0,
                "narracao": narracao is not None, "volume_voz": volume_voz if narracao is not None else 0,
                **voz_opcoes, **recorte_voz}

    def estudio(self, dados: dict) -> dict:
        """Monta o anúncio do produto: texto, imagem em cada formato e vídeo."""
        produto_id = _numero(dados.get("produto_id")) or None
        if not produto_id or not db.um("SELECT id FROM produtos WHERE id = ?", (produto_id,)):
            return {"erro": "Escolha um produto existente do anúncio."}
        from ..motores.audio_local import ESTILOS, validar_volume
        from ..motores.audio_mix import preparar_narracao, opcoes_narracao, ler_musica_importada
        trilha = dados.get("trilha") or "sem"
        if not isinstance(trilha, str) or (trilha not in ("sem", "importada") and trilha not in ESTILOS):
            return {"erro": "Escolha uma trilha disponível."}
        from ..motores.m05_designer import aplicar_briefing
        from ..motores.m06_videomaker import opcoes_video
        try:
            video_opcoes = opcoes_video(dados) if dados.get("com_video") else {}
            if video_opcoes:
                validar_volume(dados.get("volume_voz", 100))
                voz_opcoes = opcoes_narracao(dados, video_opcoes["duracao_video"])
                preparar_narracao(dados, video_opcoes["duracao_video"], voz_opcoes["inicio_voz"])
                ler_musica_importada(dados.get("musica_wav"), trilha, dados.get("inicio_musica", 0))
            briefing = aplicar_briefing(db.um("SELECT * FROM produtos WHERE id = ?", (produto_id,)) or {}, dados)
        except ValueError as erro:
            return {"erro": str(erro)}
        variantes = _numero(dados.get("variantes", 1))
        if variantes not in (1, 2, 3):
            return {"erro": "Escolha de 1 a 3 variantes."}
        formatos = list(dict.fromkeys(chave for chave in _lista(dados.get("formatos"))
                    if chave in config.FORMATOS_ANUNCIO)) or ["feed"]
        canais = _lista(dados.get("canais")) or None
        contexto = {"produto_id": produto_id, "formatos": formatos,
                    "tipos": ["post"], "canais": canais, "quantidade": 1,
                    "trilha": trilha, "variantes": variantes, **video_opcoes,
                    **{k: briefing[k] for k in ("estilo_anuncio", "composicao", "exibir_preco", "slogan", "cta", "paleta_anuncio")}}
        resultados = {}
        redator = obter("M04")
        designer = obter("M05")
        videomaker = obter("M06")
        if redator:
            resultados["texto"] = redator.rodar(contexto)
        if designer and dados.get("com_imagem", True):
            resultados["imagens"] = designer.rodar(contexto)
        if videomaker and dados.get("com_video"):
            resultados["video"] = videomaker.rodar({**contexto,
                "narracao_wav": dados.get("narracao_wav"), "volume_voz": dados.get("volume_voz", 100),
                "musica_wav": dados.get("musica_wav"), "inicio_musica": dados.get("inicio_musica", 0),
                "recorte_inicio_voz": dados.get("recorte_inicio_voz", 0),
                "recorte_fim_voz": dados.get("recorte_fim_voz"),
                **voz_opcoes})
        avisos = []
        for nome, resultado in resultados.items():
            if resultado.get("status") != "ok":
                avisos.append(f"{nome}: {resultado.get('resumo', 'Não concluído')}")
            elif nome == "video" and not (resultado.get("saida") or {}).get("video"):
                avisos.append((resultado.get("saida") or {}).get("erro_render") or "MP4 não produzido.")
        return {"ok": not avisos, "resultados": resultados, "formatos": formatos, "avisos": avisos}

    # ------------------------------------------------------------- motores
    def listar_concorrentes(self) -> dict:
        return {"concorrentes": db.consultar("SELECT * FROM concorrentes ORDER BY nome,id")}

    def cadastrar_referencia_concorrente(self, dados: dict) -> dict:
        from . import concorrencia_historico
        try:
            return concorrencia_historico.cadastrar(dados)
        except ValueError as erro:
            return {"erro": str(erro)}

    def historico_concorrente(self, referencia: int) -> dict:
        from . import concorrencia_historico
        try:
            return concorrencia_historico.historico(referencia)
        except ValueError as erro:
            return {"erro": str(erro)}

    def registrar_observacao_concorrente(self, referencia: int, dados: dict) -> dict:
        from . import concorrencia_historico
        try:
            return concorrencia_historico.registrar(referencia, dados)
        except ValueError as erro:
            return {"erro": str(erro)}

    def listar_motores(self) -> dict:
        estado = {}
        for linha in db.consultar(
            "SELECT motor, status, resumo, fim FROM motor_execucoes ORDER BY id DESC"
        ):
            if linha["motor"] not in estado:
                estado[linha["motor"]] = linha
        return {"motores": [dict(ficha, ultima=estado.get(ficha["id"])) for ficha in fichas()]}

    def executar_motor(self, identificador: str, dados: dict) -> dict:
        motor = obter(identificador)
        if motor is None:
            return {"erro": f"Motor {identificador} não existe."}
        return motor.rodar(dados)

    # ---------------------------------------------------------- integrações
    def integracoes(self) -> dict:
        pecas = []
        for peca in config.PECAS:
            caminhos = [caminho for caminho in peca["candidatos"] if Path(caminho).exists()]
            item = dict(peca)
            item.pop("candidatos", None)
            item["instalado"] = bool(caminhos)
            item["caminho"] = caminhos[0] if caminhos else ""
            if peca["chave"] == "VA":
                resumo = va.resumo()
                item["banco"] = resumo["caminho"]
                item["produtos"] = resumo["total"]
                item["instalado"] = bool(resumo["disponivel"] or caminhos)
            pecas.append(item)
        return {"pecas": pecas, "va": va.resumo()}

    def ponte_especialistas(self, dados: dict) -> dict:
        from .fluxo_especialistas import preparar_pela_interface
        try:
            resultado = preparar_pela_interface(dados)
        except (ValueError, TypeError, OverflowError, RecursionError) as erro:
            return {"ok": False, "erro": str(erro)}
        # A revisão é uma consulta; apenas a preparação de pedidos registra uso.
        retorno = {"ok": True, "resultado": resultado}
        if dados.get("acao") in ("solicitar-criativo", "solicitar-publicacao"):
            try:
                from .experiencia import rede_local
                retorno["experiencia_id"] = rede_local().observar("ponte:"+dados["acao"],
                    {"operacao": dados["acao"]}, resultado, origem="local")
            except Exception:
                retorno["aviso_experiencia"] = "Pedido preparado; memória indisponível."
        return retorno

    # -------------------------------------------------------------- agenda
    def listar_estrategias(self) -> dict:
        return {"estrategias": db.consultar("SELECT * FROM estrategias ORDER BY pontuacao DESC")}

    def listar_agenda(self) -> dict:
        return {"agenda": db.consultar(
            "SELECT a.*, c.titulo, c.tipo FROM agenda a LEFT JOIN conteudos c ON c.id = a.conteudo_id "
            "ORDER BY datetime(a.quando) LIMIT 80"
        )}

    def criar_agenda(self, dados: dict) -> dict:
        quando = _texto(dados.get("quando"))
        if not quando:
            return {"erro": "Informe data e hora."}
        novo = db.inserir(
            "INSERT INTO agenda (campanha_id, conteudo_id, canal, quando, status, criado_em)"
            " VALUES (?, ?, ?, ?, 'planejado', ?)",
            (_numero(dados.get("campanha_id")) or None, _numero(dados.get("conteudo_id")) or None,
             _texto(dados.get("canal"), "Instagram"), quando, db.agora()),
        )
        return {"ok": True, "id": novo}

    # ------------------------------------------------------------- relatórios
    def relatorios(self) -> dict:
        return {
            "estatistico": db.um("SELECT saida FROM motor_execucoes WHERE motor='M16' ORDER BY id DESC LIMIT 1"),
            "radar": db.um("SELECT saida FROM motor_execucoes WHERE motor='M01' ORDER BY id DESC LIMIT 1"),
            "funil": db.um("SELECT saida FROM motor_execucoes WHERE motor='M14' ORDER BY id DESC LIMIT 1"),
            "fiscal": db.um("SELECT saida FROM motor_execucoes WHERE motor='M18' ORDER BY id DESC LIMIT 1"),
            "crm": db.um("SELECT saida FROM motor_execucoes WHERE motor='M13' ORDER BY id DESC LIMIT 1"),
            "ab": db.um("SELECT saida FROM motor_execucoes WHERE motor='M15' ORDER BY id DESC LIMIT 1"),
            "seo": db.um("SELECT saida FROM motor_execucoes WHERE motor='M10' ORDER BY id DESC LIMIT 1"),
            "eventos": db.consultar("SELECT * FROM eventos ORDER BY id DESC LIMIT 30"),
        }

    # -------------------------------------------------------------- regras
    def listar_regras(self) -> dict:
        return {"regras": db.consultar("SELECT * FROM regras ORDER BY prioridade, id")}

    def salvar_regra(self, dados: dict) -> dict:
        identificador = regras.salvar(
            _numero(dados.get("id")) or None,
            _texto(dados.get("nome"), "Nova regra"),
            json.dumps(dados.get("condicao") or {"campo": "ctr", "op": "<", "valor": 0.01},
                       ensure_ascii=False),
            _texto(dados.get("acao"), "testar_alternativa"),
            _numero(dados.get("prioridade"), 5),
            bool(dados.get("ativa", True)),
        )
        return {"ok": True, "id": identificador}

    def alternar_regra(self, identificador: int) -> dict:
        regras.alternar(identificador)
        return {"ok": True}

    # ------------------------------------------------------------- controle
    def parar(self) -> dict:
        Guarda.pausar("Interrupção geral acionada pela interface")
        return {"ok": True, "pausado": True}

    def retomar(self) -> dict:
        Guarda.retomar()
        return {"ok": True, "pausado": False}

    def obter_config(self) -> dict:
        return {
            "modo_gratuito": Guarda.modo_gratuito(),
            "orcamento_mensal": Guarda.orcamento_mensal(),
            "nivel_automacao": db.config_obter("nivel_automacao", 1),
            "modo_automatico": db.config_obter("modo_automatico", False),
            "pausado": Guarda.pausado(),
            "versao": config.VERSAO,
            "canais": config.CANAIS,
            "formatos": config.FORMATOS_ANUNCIO,
            "sites": config.SITES_PRODUTO,
            "va_banco": db.config_obter("va_banco", ""),
            "va": va.resumo(),
        }

    def salvar_config(self, dados: dict) -> dict:
        if "modo_gratuito" in dados:
            db.config_definir("modo_gratuito", bool(dados["modo_gratuito"]))
        if "orcamento_mensal" in dados:
            db.config_definir("orcamento_mensal", _decimal(dados["orcamento_mensal"]))
        if "nivel_automacao" in dados:
            db.config_definir("nivel_automacao", _numero(dados["nivel_automacao"], 1))
        if "modo_automatico" in dados:
            db.config_definir("modo_automatico", bool(dados["modo_automatico"]))
        if "va_banco" in dados:
            db.config_definir("va_banco", _texto(dados["va_banco"]))
        return self.obter_config()

    # ------------------------------------------------------------- despacho
    def despachar(self, metodo: str, caminho: str, dados: dict) -> tuple[int, dict]:
        ident = r"(?P<id>\d+)"
        rotas = [
            ("GET", r"/api/inicio$", lambda m: self.inicio()),
            ("GET", r"/api/produtos$", lambda m: self.listar_produtos()),
            ("POST", r"/api/produtos$", lambda m: self.salvar_produto(dados)),
            ("DELETE", rf"/api/produtos/{ident}$", lambda m: self.excluir_produto(int(m["id"]))),
            ("POST", r"/api/produtos/foto$", lambda m: self.salvar_foto(dados)),
            ("POST", r"/api/produtos/importar-va$", lambda m: self.importar_va(dados)),
            ("GET", r"/api/integracoes$", lambda m: self.integracoes()),
            ("POST", r"/api/integracoes/especialistas$", lambda m: self.ponte_especialistas(dados)),
            ("GET", r"/api/campanhas$", lambda m: self.listar_campanhas()),
            ("POST", r"/api/campanhas$", lambda m: self.salvar_campanha(dados)),
            ("GET", r"/api/modelos-campanha$", lambda m: self.listar_modelos_campanha()),
            ("POST", r"/api/modelos-campanha$", lambda m: self.criar_modelo_campanha(dados)),
            ("POST", rf"/api/modelos-campanha/{ident}/aplicar$", lambda m: self.aplicar_modelo_campanha(int(m["id"]),dados)),
            ("GET", r"/api/conteudos$", lambda m: self.listar_conteudos()),
            ("GET", rf"/api/conteudos/{ident}$", lambda m: self.abrir_conteudo(int(m["id"]))),
            ("POST", rf"/api/conteudos/{ident}/aprovar$", lambda m: self.aprovar_conteudo(int(m["id"]))),
            ("POST", rf"/api/conteudos/{ident}/decisao$",
             lambda m: self.decidir_conteudo(int(m["id"]), dados)),
            ("POST", r"/api/catalogo/coletar$", lambda m: self.coletar_anuncio(dados)),
            ("POST", r"/api/catalogo/loja$", lambda m: self.coletar_loja(dados)),
            ("GET", r"/api/catalogo/loja$", lambda m: self.estado_loja()),
            ("POST", r"/api/catalogo/links$", lambda m: self.coletar_links(dados)),
            ("POST", r"/api/catalogo/tabela$", lambda m: self.importar_tabela(dados)),
            ("POST", r"/api/catalogo/pagina$", lambda m: self.importar_pagina(dados)),
            ("GET", r"/api/catalogo/pagina$", lambda m: self.estado_pagina()),
            ("POST", r"/api/loja/arquivo$", lambda m: self.abrir_arquivo_loja(dados)),
            ("POST", r"/api/loja/pagina-recente$", lambda m: self.pagina_recente(dados)),
            ("POST", r"/api/loja/janela$", lambda m: self.abrir_janela_loja(dados)),
            ("POST", r"/api/loja/navegador$", lambda m: self.abrir_navegador_loja(dados)),
            ("POST", r"/api/loja/capturar$", lambda m: self.capturar_loja(dados)),
            ("GET", r"/api/loja/captura$", lambda m: self.estado_captura()),
            ("GET", r"/api/aprendizado$", lambda m: self.aprendizado()),
            ("POST", r"/api/estudio$", lambda m: self.estudio(dados)),
            ("POST", r"/api/estudio/aprender-layout$", lambda m: self.aprendizado_layout(dados)),
            ("POST", r"/api/estudio/previa$", lambda m: self.previa_anuncio(dados)),
            ("POST", r"/api/estudio/previa-video$", lambda m: self.previa_roteiro_video(dados)),
            ("GET", r"/api/concorrentes$", lambda m: self.listar_concorrentes()),
            ("POST", r"/api/concorrentes$", lambda m: self.cadastrar_referencia_concorrente(dados)),
            ("GET", rf"/api/concorrentes/{ident}/historico$", lambda m: self.historico_concorrente(int(m["id"]))),
            ("POST", rf"/api/concorrentes/{ident}/historico$", lambda m: self.registrar_observacao_concorrente(int(m["id"]), dados)),
            ("GET", r"/api/motores$", lambda m: self.listar_motores()),
            ("POST", r"/api/motores/(?P<id>M\d\d)/executar$",
             lambda m: self.executar_motor(m["id"], dados)),
            ("GET", r"/api/estrategias$", lambda m: self.listar_estrategias()),
            ("GET", r"/api/agenda$", lambda m: self.listar_agenda()),
            ("POST", r"/api/agenda$", lambda m: self.criar_agenda(dados)),
            ("GET", r"/api/relatorios$", lambda m: self.relatorios()),
            ("GET", r"/api/regras$", lambda m: self.listar_regras()),
            ("POST", r"/api/regras$", lambda m: self.salvar_regra(dados)),
            ("POST", rf"/api/regras/{ident}/alternar$", lambda m: self.alternar_regra(int(m["id"]))),
            ("POST", r"/api/parar$", lambda m: self.parar()),
            ("POST", r"/api/retomar$", lambda m: self.retomar()),
            ("GET", r"/api/config$", lambda m: self.obter_config()),
            ("POST", r"/api/config$", lambda m: self.salvar_config(dados)),
        ]
        for verbo, padrao, funcao in rotas:
            encontrado = re.match(padrao, caminho)
            if encontrado and verbo == metodo:
                try:
                    return 200, funcao(encontrado.groupdict())
                except Exception as erro:  # noqa: BLE001
                    db.registrar_evento("erro", "servidor", f"{caminho}: {erro}")
                    return 500, {"erro": str(erro)}
        return 404, {"erro": f"Rota inexistente: {metodo} {caminho}"}


class Manipulador(BaseHTTPRequestHandler):
    servidor_aplicacao: Aplicacao
    server_version = "Marketron/1.2"

    def log_message(self, formato, *args):  # silencia o log do http.server
        return

    def _enviar(self, status: int, corpo: bytes, tipo: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def _json(self, status: int, dados: dict) -> None:
        self._enviar(status, json.dumps(dados, ensure_ascii=False, default=str).encode("utf-8"),
                     "application/json; charset=utf-8")

    def do_GET(self):  # noqa: N802
        caminho = urllib.parse.urlparse(self.path).path
        if caminho.startswith("/api/"):
            status, dados = self.servidor_aplicacao.despachar("GET", caminho, {})
            return self._json(status, dados)
        if caminho.startswith("/saida/"):
            return self._arquivo(config.DIR_SAIDAS, urllib.parse.unquote(caminho[len("/saida/"):]))
        if caminho.startswith("/foto/"):
            alvo = self.servidor_aplicacao.foto(urllib.parse.unquote(caminho[len("/foto/"):]))
            if alvo is None:
                return self._json(404, {"erro": "Foto não encontrada."})
            tipo = mimetypes.guess_type(str(alvo))[0] or "image/jpeg"
            return self._enviar(200, alvo.read_bytes(), tipo)
        if caminho.startswith("/identidade/"):
            nome = urllib.parse.unquote(caminho[len("/identidade/"):])
            if "/" in nome or "\\" in nome or nome.startswith("."):
                return self._json(403, {"erro": "Caminho inválido."})
            alvo = config.caminho_arte(nome)
            if alvo is None:
                return self._json(404, {"erro": "Arte não encontrada."})
            tipo = mimetypes.guess_type(str(alvo))[0] or "application/octet-stream"
            return self._enviar(200, alvo.read_bytes(), tipo)
        if caminho in ("/", ""):
            caminho = "/index.html"
        return self._arquivo(config.DIR_INTERFACE, caminho.lstrip("/"))

    def do_POST(self):  # noqa: N802
        caminho = urllib.parse.urlparse(self.path).path
        if caminho == "/api/estudio/aprender-layout":
            port = self.server.server_port
            hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
            origin = self.headers.get("Origin")
            if (self.headers.get("Host") not in hosts or
                (origin is not None and origin not in {"http://"+h for h in hosts})):
                return self._json(403, {"erro":"Origem local necessária."})
            if self.headers.get("Content-Type", "").split(";")[0].strip().lower() != "application/json":
                return self._json(415, {"erro":"Use application/json na auditoria local."})
        try:
            tamanho = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return self._json(400, {"erro": "Tamanho de requisição inválido."})
        if not 0 <= tamanho <= 40 * 1024 * 1024:
            self.close_connection = True
            return self._json(413, {"erro": "Requisição excede o limite de 40 MiB."})
        bruto = self.rfile.read(tamanho) if tamanho else b"{}"
        try:
            dados = json.loads(bruto or b"{}")
        except json.JSONDecodeError:
            dados = {}
        status, resposta = self.servidor_aplicacao.despachar("POST", caminho, dados)
        return self._json(status, resposta)

    def do_DELETE(self):  # noqa: N802
        caminho = urllib.parse.urlparse(self.path).path
        status, resposta = self.servidor_aplicacao.despachar("DELETE", caminho, {})
        return self._json(status, resposta)

    def _arquivo(self, raiz: Path, relativo: str) -> None:
        destino = (raiz / relativo).resolve()
        try:
            destino.relative_to(raiz.resolve())
        except ValueError:
            return self._json(403, {"erro": "Caminho inválido."})
        if not destino.is_file():
            return self._json(404, {"erro": "Arquivo não encontrado."})
        tipo = mimetypes.guess_type(str(destino))[0] or "application/octet-stream"
        return self._enviar(200, destino.read_bytes(), tipo)


def criar_servidor(porta: int = 8765) -> ThreadingHTTPServer:
    aplicacao = Aplicacao()
    manipulador = type("ManipuladorMarketron", (Manipulador,), {"servidor_aplicacao": aplicacao})
    servidor = ThreadingHTTPServer(("127.0.0.1", porta), manipulador)
    servidor.daemon_threads = True
    return servidor


def iniciar_em_segundo_plano(porta: int = 8765) -> tuple[ThreadingHTTPServer, threading.Thread]:
    servidor = criar_servidor(porta)
    linha = threading.Thread(target=servidor.serve_forever, daemon=True)
    linha.start()
    return servidor, linha
