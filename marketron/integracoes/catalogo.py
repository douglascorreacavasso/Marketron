"""Coleta o produto direto do anúncio: site próprio, Shopee ou Mercado Livre.

Lê a página pública, extrai título, descrição, preço e a primeira imagem, baixa
a imagem para a pasta de saídas e cria o produto com os campos de marketing
vazios para o Douglas revisar. Não usa API paga nem login.
"""
from __future__ import annotations

import html as html_lib
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from .. import config
from ..core import db, produtos
from ..core.util import slug

NAVEGADOR = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
             "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
LIMITE_BYTES = 900_000

ORIGENS = {
    "shopee.com.br": "Shopee",
    "mercadolivre.com.br": "Mercado Livre",
    "mercadolivre.com": "Mercado Livre",
    "instagram.com": "Instagram",
    "tiktok.com": "TikTok",
    "kwai.com": "Kwai",
}


def _origem(host: str) -> str:
    host = host.lower()
    for dominio, nome in ORIGENS.items():
        if host.endswith(dominio):
            return nome
    return "Site próprio"


def _meta(html: str, chave: str) -> str:
    padroes = [
        rf'<meta[^>]+property=["\']og:{chave}["\'][^>]+content=["\']([^"\']+)',
        rf'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:{chave}',
        rf'<meta[^>]+name=["\']twitter:{chave}["\'][^>]+content=["\']([^"\']+)',
    ]
    for padrao in padroes:
        achado = re.search(padrao, html, re.IGNORECASE)
        if achado:
            return achado.group(1).strip()
    return ""


def _json_ld(html: str) -> dict:
    for bloco in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>',
                            html, re.IGNORECASE | re.DOTALL):
        try:
            dados = json.loads(bloco.strip())
        except json.JSONDecodeError:
            continue
        candidatos = dados if isinstance(dados, list) else [dados]
        for item in candidatos:
            if isinstance(item, dict) and item.get("@type") in ("Product", "IndividualProduct"):
                return item
    return {}


def _preco(valor: str) -> float:
    if not valor:
        return 0.0
    limpo = re.sub(r"[^\d,.]", "", str(valor))
    if not limpo:
        return 0.0
    if "," in limpo and "." in limpo:
        limpo = limpo.replace(".", "").replace(",", ".")
    elif "," in limpo:
        limpo = limpo.replace(",", ".")
    try:
        return float(limpo)
    except ValueError:
        return 0.0


def _baixar_imagem(url_imagem: str, nome: str) -> str:
    if not url_imagem:
        return ""
    pasta = config.DIR_SAIDAS / "produtos"
    pasta.mkdir(parents=True, exist_ok=True)
    extensao = Path(urllib.parse.urlparse(url_imagem).path).suffix.lower()
    if extensao not in (".jpg", ".jpeg", ".png", ".webp"):
        extensao = ".jpg"
    destino = pasta / f"{slug(nome)}{extensao}"
    pedido = urllib.request.Request(url_imagem, headers={"User-Agent": NAVEGADOR})
    try:
        with urllib.request.urlopen(pedido, timeout=25) as resposta:
            destino.write_bytes(resposta.read(6_000_000))
        return str(destino)
    except (urllib.error.URLError, TimeoutError, OSError):
        return ""


def normalizar(url: str) -> str:
    """Aceita link sem http/https e devolve a URL completa."""
    texto = (url or "").strip()
    if not texto:
        return ""
    if texto.startswith("//"):
        return "https:" + texto
    if not re.match(r"^[a-z][a-z0-9+.-]*://", texto, re.IGNORECASE):
        return "https://" + texto
    return texto


PADRAO_PRODUTO = re.compile(r"https?://[^\s\"'<>]+(?:-i\.\d+\.\d+|MLB-?\d+)[^\s\"'<>]*", re.IGNORECASE)


def links_de_pagina(html: str, base: str = "") -> list[str]:
    """Descobre links de produto dentro de uma página de loja/categoria."""
    encontrados = []
    for achado in PADRAO_PRODUTO.findall(html or ""):
        link = urllib.parse.urljoin(base, achado)
        if link not in encontrados:
            encontrados.append(link)
    return encontrados


def _titulo_do_link(url: str) -> str:
    caminho = urllib.parse.unquote(urllib.parse.urlparse(url).path)
    pedaco = caminho.strip("/").split("/")[-1]
    pedaco = re.split(r"-i\.\d+|MLB-?\d+", pedaco)[0]
    titulo = re.sub(r"[-_]+", " ", pedaco).strip()
    return titulo.title()[:110] or "Produto da loja"


def _salvar_simples(url: str, titulo: str, preco: float = 0.0, imagem: str = "",
                    descricao: str = "") -> int:
    return db.inserir(
        "INSERT INTO produtos (nome, descricao, publico, preco, link_compra, fotos, tags, "
        "origem, criado_em, atualizado_em) VALUES (?, ?, '', ?, ?, ?, '', ?, ?, ?)",
        (titulo, descricao, preco, url, json.dumps([imagem] if imagem else []),
         _origem(urllib.parse.urlparse(url).hostname or ""), db.agora(), db.agora()),
    )


def coletar_loja(url: str, limite: int = 60) -> dict:
    """Recebe o link de uma loja e tenta trazer todos os produtos dela."""
    url = normalizar(url)
    if PADRAO_PRODUTO.match(url or "") and not re.search(r"/shop/|/[a-z0-9_.-]+/?$", url):
        return coletar(url)
    host = urllib.parse.urlparse(url).hostname or ""
    origem = _origem(host)
    pedido = urllib.request.Request(url, headers={"User-Agent": NAVEGADOR,
                                                  "Accept-Language": "pt-BR,pt;q=0.9"})
    try:
        with urllib.request.urlopen(pedido, timeout=25) as resposta:
            html = resposta.read(LIMITE_BYTES).decode("utf-8", "ignore")
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError) as erro:
        return {"erro": f"A loja não abriu para leitura ({erro}).", "origem": origem,
                "modo": "navegador",
                "dica": "Use a janela de login da loja ou cole os links dos produtos."}

    links = links_de_pagina(html, url)[:limite]
    if not links:
        return {
            "erro": "A página da loja não entrega a lista de produtos sem login.",
            "modo": "navegador",
            "origem": origem,
            "dica": "Abra a janela da loja, faça login e use “Capturar produtos”; ou cole os links dos produtos.",
        }

    criados = 0
    for link in links:
        existente = db.um("SELECT id FROM produtos WHERE link_compra = ?", (link,))
        if existente:
            continue
        try:
            resultado = coletar(link)
            if resultado.get("ok"):
                criados += 1
        except Exception:  # noqa: BLE001 - um produto com problema não trava a loja
            continue
    return {"ok": True, "modo": "http", "origem": origem, "links": len(links),
            "criados": criados,
            "resumo": f"{criados} produto(s) importados de {origem} ({len(links)} links encontrados)."}


def coletar_links(urls: list[str]) -> dict:
    """Importa vários produtos a partir de links colados."""
    criados, repetidos = 0, 0
    for url in urls[:80]:
        url = normalizar(url)
        if not re.match(r"^https?://", url):
            continue
        if db.um("SELECT id FROM produtos WHERE link_compra = ?", (url,)):
            repetidos += 1
            continue
        try:
            resultado = coletar(url)
        except Exception:  # noqa: BLE001
            resultado = {}
        if not resultado.get("ok"):
            _salvar_simples(url, _titulo_do_link(url))
        criados += 1
    return {"ok": True, "criados": criados, "repetidos": repetidos,
            "resumo": f"{criados} produto(s) importados; {repetidos} já estavam na lista."}


def coletar(url: str, dados: dict | None = None) -> dict:
    dados = dados or {}
    url = normalizar(url)
    if not re.match(r"^https?://", url or "", re.IGNORECASE):
        return {"erro": "Cole o link completo do anúncio (começa com https://)."}

    host = urllib.parse.urlparse(url).hostname or ""
    origem = _origem(host)
    titulo = dados.get("titulo") or ""
    descricao = dados.get("descricao") or ""
    preco = _preco(str(dados.get("preco") or ""))
    imagem = dados.get("imagem") or ""
    aviso = ""

    if not (titulo and preco and imagem):
        pedido = urllib.request.Request(url, headers={"User-Agent": NAVEGADOR,
                                                      "Accept-Language": "pt-BR,pt;q=0.9"})
        try:
            with urllib.request.urlopen(pedido, timeout=20) as resposta:
                html = resposta.read(LIMITE_BYTES).decode("utf-8", "ignore")
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError) as erro:
            if not titulo:
                return {
                    "erro": f"A página não abriu para leitura ({erro}).",
                    "dica": "Copie título, preço e descrição do anúncio e preencha os campos ao lado.",
                    "origem": origem,
                }
            aviso = f"A página do anúncio não abriu ({erro}); usei o que veio da página da loja."
            html = ""
    else:
        html = ""

    if html:
        produto_ld = _json_ld(html)
        titulo = dados.get("titulo") or _meta(html, "title") or produto_ld.get("name", "")
        descricao = descricao or _meta(html, "description") or produto_ld.get("description", "")
        imagem = imagem or _meta(html, "image")
        if not imagem and produto_ld.get("image"):
            candidato = produto_ld["image"]
            imagem = candidato[0] if isinstance(candidato, list) else str(candidato)
        if not preco:
            oferta = produto_ld.get("offers") or {}
            if isinstance(oferta, list):
                oferta = oferta[0] if oferta else {}
            preco = _preco(str(dados.get("preco") or oferta.get("price") or ""))
        if not titulo:
            achado = re.search(r"<title>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
            titulo = achado.group(1).strip() if achado else ""
        if not titulo:
            return {"erro": "Não encontrei o título do produto nessa página.",
                    "dica": "Preencha o título manualmente ao lado.", "origem": origem}
    elif not titulo:
        return {"erro": "Não encontrei o título do produto.", "origem": origem}

    titulo = re.sub(r"\s+", " ", titulo).strip()[:120]
    descricao = re.sub(r"\s+", " ", descricao).strip()[:600]
    caminho_imagem = _baixar_imagem(imagem, titulo) if imagem else ""
    if not caminho_imagem:
        aviso = "A imagem do anúncio não pôde ser baixada; use as fotos do produto no VA."

    identificador = db.inserir(
        "INSERT INTO produtos (nome, descricao, publico, preco, link_compra, fotos, tags, "
        "origem, criado_em, atualizado_em) VALUES (?, ?, '', ?, ?, ?, '', ?, ?, ?)",
        (titulo, descricao, preco, url, json.dumps([caminho_imagem] if caminho_imagem else []),
         origem, db.agora(), db.agora()),
    )
    db.registrar_evento("info", "catálogo", f"Produto coletado de {origem}: {titulo}.")
    return {
        "ok": True,
        "id": identificador,
        "origem": origem,
        "titulo": titulo,
        "descricao": descricao,
        "preco": preco,
        "imagem": caminho_imagem,
        "aviso": aviso,
        "resumo": f"Produto “{titulo}” coletado de {origem}.",
    }


PADRAO_PRECO_PAGINA = re.compile(r"R\$\s*([\d.]+,\d{2}|\d+(?:[.,]\d{1,2})?)", re.IGNORECASE)
RUIDO_PAGINA = ("frete", "cupom", "cupons", "taxa", "total", "saldo", "carteira", "receita",
                "vendidos", "vendas", "avaliações", "avaliacoes", "estoque", "ver tudo",
                "carregar mais", "menu", "painel", "configura")


def _limpar(texto: str) -> str:
    return re.sub(r"\s+", " ", (texto or "").replace("\u200b", "").replace("\xa0", " ")).strip()


def _ruido_pagina(nome: str) -> bool:
    minusculo = nome.lower()
    if any(minusculo.startswith(palavra) or minusculo == palavra for palavra in RUIDO_PAGINA):
        return True
    return not re.search(r"[a-zA-ZÀ-ÿ]{3,}", minusculo)


def links_da_pagina(texto: str) -> list[str]:
    """Links de produto encontrados na página (copiada ou salva em HTML)."""
    links: list[str] = []
    for achado in re.findall(PADRAO_PRODUTO, texto or ""):
        link = normalizar(achado)
        if link and link not in links:
            links.append(link)
    return links


PADRAO_HREF_PRODUTO = re.compile(
    r'href=["\']([^"\']*(?:-i\.\d+\.\d+|MLB-?\d+)[^"\']*)["\']', re.IGNORECASE)
PADRAO_IMG_TAG = re.compile(r"<img[^>]+>", re.IGNORECASE)
PADRAO_IMG_SRC = re.compile(r'(?:data-src|data-lazy-src|src)=["\']([^"\']+)["\']', re.IGNORECASE)
PADRAO_IMG_ALT = re.compile(r'alt=["\']([^"\']{3,200})["\']', re.IGNORECASE)


def cartoes_da_pagina(html: str) -> list[dict]:
    """Separa a página salva da loja em cartões: link, nome, preço e foto de cada produto."""
    bruto = html or ""
    achados = [(m.start(), m.group(1)) for m in PADRAO_HREF_PRODUTO.finditer(bruto)]
    cartoes: list[dict] = []
    vistos: set[str] = set()
    for posicao, href in achados:
        link = normalizar(href)
        if not link or link in vistos:
            continue
        vistos.add(link)
        janela_inicio = max(0, posicao - 1500)
        janela = bruto[janela_inicio:posicao + 1500]

        imagem, nome = "", ""
        melhor_distancia = None
        for tag in PADRAO_IMG_TAG.finditer(janela):
            centro = janela_inicio + tag.start()
            distancia = abs(centro - posicao)
            if melhor_distancia is not None and distancia >= melhor_distancia:
                continue
            achado_src = PADRAO_IMG_SRC.search(tag.group(0))
            if not achado_src:
                continue
            candidato = normalizar(achado_src.group(1))
            if not candidato.startswith("http"):
                continue
            melhor_distancia = distancia
            imagem = candidato
            achado_alt = PADRAO_IMG_ALT.search(tag.group(0))
            nome = _limpar(achado_alt.group(1)) if achado_alt else ""

        preco = 0.0
        trecho_depois = _texto_visivel(bruto[posicao:posicao + 900])
        achado_preco = PADRAO_PRECO_PAGINA.search(trecho_depois)
        if achado_preco:
            preco = _preco(achado_preco.group(1))

        if not nome or _ruido_pagina(nome):
            for linha in trecho_depois.splitlines():
                linha = _limpar(linha)
                if (len(linha) >= 3 and not _ruido_pagina(linha)
                        and not PADRAO_PRECO_PAGINA.search(linha)
                        and not PADRAO_HREF_PRODUTO.search(linha)):
                    nome = linha[:120]
                    break
        if not nome:
            nome = _titulo_do_link(link)
        cartoes.append({"link": link, "nome": nome, "preco": preco, "imagem": imagem})
    return cartoes


def _texto_visivel(texto: str) -> str:
    """De uma página salva em HTML, sobra o texto que o usuário vê."""
    bruto = texto or ""
    if "</" not in bruto:
        return bruto
    sem_codigo = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", bruto, flags=re.S | re.I)
    sem_tags = re.sub(r"<[^>]+>", "\n", sem_codigo)
    return html_lib.unescape(sem_tags)


def itens_da_pagina(texto: str) -> list[tuple[str, float]]:
    """Nomes e preços lidos do texto da página do navegador (copiada ou salva)."""
    texto = _texto_visivel(texto)
    itens: list[tuple[str, float]] = []
    vistos: set[str] = set()

    def guardar(nome: str, valor: str) -> None:
        nome = _limpar(nome).strip(" -–|·,:;")[:120]
        if len(nome) < 3 or _ruido_pagina(nome):
            return
        chave = nome.lower()
        if chave in vistos:
            return
        vistos.add(chave)
        itens.append((nome, _preco(valor)))

    pendente = ""
    for linha in re.split(r"[\r\n]+", texto or ""):
        linha = _limpar(linha)
        if len(linha) < 3 or len(linha) > 240:
            continue
        achado = PADRAO_PRECO_PAGINA.search(linha)
        if not achado:
            if not _ruido_pagina(linha) and not PADRAO_PRODUTO.search(linha):
                pendente = linha
            continue
        antes = _limpar(linha[:achado.start()])
        if len(antes) >= 3:
            guardar(antes, achado.group(1))
        elif pendente:
            guardar(pendente, achado.group(1))
        pendente = ""
    return itens


def importar_pagina(texto: str, coletar_dados: bool = False) -> dict:
    """Importa produtos da página da loja, copiada ou salva do navegador do usuário.

    Com `coletar_dados`, abre cada link de produto (sem janela) e traz título,
    preço e foto reais; sem links válidos, usa nome e preço lidos do texto.
    """
    bruto = texto or ""
    if not bruto.strip():
        return {"erro": "Abra a loja no seu navegador, copie a página (Ctrl+A, Ctrl+C) e cole aqui."}

    links = links_da_pagina(bruto)
    itens = itens_da_pagina(bruto)
    if not links and not itens:
        return {"erro": "Não achei produto nessa página.",
                "dica": "Confira se você copiou a lista de produtos da loja (não o menu do painel)."}

    if coletar_dados and links:
        nomes = [nome for nome, _ in itens]
        return coletar_pagina(links, nomes, precos=[preco for _, preco in itens],
                              cartoes=cartoes_da_pagina(bruto))

    criados, repetidos = 0, 0
    usados: set[str] = set()

    def ja_existe(nome: str, link: str) -> bool:
        if link and db.um("SELECT id FROM produtos WHERE link_compra = ?", (link,)):
            return True
        return bool(db.um("SELECT id FROM produtos WHERE lower(nome) = lower(?)", (nome,)))

    if links and itens and len(links) == len(itens):
        pares = [(item, link) for item, link in zip(itens, links)]
    else:
        pares = [(item, "") for item in itens]

    for (nome, preco), link in pares:
        if ja_existe(nome, link):
            repetidos += 1
            continue
        _salvar_simples(link, nome, preco)
        criados += 1
        if link:
            usados.add(link)

    for link in links:
        if link in usados:
            continue
        if db.um("SELECT id FROM produtos WHERE link_compra = ?", (link,)):
            repetidos += 1
            continue
        _salvar_simples(link, _titulo_do_link(link))
        criados += 1

    return {"ok": True, "criados": criados, "repetidos": repetidos,
            "links": len(links), "itens": len(itens),
            "resumo": (f"{criados} produto(s) vieram da página do seu navegador; "
                       f"{repetidos} já estavam na lista.")}


def coletar_pagina(links: list[str], nomes: list[str] | None = None,
                   precos: list[float] | None = None, progresso=None,
                   cartoes: list[dict] | None = None, limite: int = 200) -> dict:
    """Cria os produtos dos links: usa o cartão da página (nome, preço, foto) e,
    quando ele não traz a foto, abre o link por trás para buscar os dados."""
    nomes = nomes or []
    precos = precos or []
    mapa = {cartao["link"]: cartao for cartao in (cartoes or [])}
    links = list(dict.fromkeys(links))[:limite]
    criados = repetidos = sem_dados = 0
    total = len(links)
    for indice, link in enumerate(links):
        if db.um("SELECT id FROM produtos WHERE link_compra = ?", (link,)):
            repetidos += 1
        else:
            nome = nomes[indice] if indice < len(nomes) else ""
            preco = precos[indice] if indice < len(precos) else 0.0
            cartao = mapa.get(link) or {}
            if cartao.get("nome") and not nome:
                nome = cartao["nome"]
            if cartao.get("preco") and not preco:
                preco = cartao["preco"]
            foto = ""
            if cartao.get("imagem"):
                foto = _baixar_imagem(cartao["imagem"], nome or cartao.get("nome") or "produto")
            if foto:
                _salvar_simples(link, nome[:120], preco, foto)
                criados += 1
            else:
                try:
                    resultado = coletar(link, {"titulo": nome, "preco": preco})
                except Exception:  # noqa: BLE001 - link quebrado não para a lista
                    resultado = {}
                if resultado.get("ok"):
                    criados += 1
                else:
                    _salvar_simples(link, nome or _titulo_do_link(link), preco)
                    criados += 1
                    sem_dados += 1
        if progresso:
            try:
                progresso(indice + 1, total, criados, repetidos)
            except Exception:  # noqa: BLE001 - progresso nunca derruba a coleta
                pass
    return {"ok": True, "criados": criados, "repetidos": repetidos,
            "sem_dados": sem_dados, "links": total,
            "resumo": (f"{criados} produto(s) coletados dos links; {repetidos} já estavam na lista"
                       + (f"; {sem_dados} sem os dados completos." if sem_dados else "."))}


def importar_tabela(texto: str) -> dict:
    """Importa produtos de uma tabela colada (CSV/TSV exportado da Shopee, ML ou site)."""
    linhas = [linha for linha in (texto or "").splitlines() if linha.strip()]
    if len(linhas) < 2:
        return {"erro": "Cole a tabela com o cabeçalho e pelo menos um produto."}

    def dividir(linha: str) -> list[str]:
        for separador in ("\t", ";", ","):
            if separador in linha:
                return [campo.strip().strip('"') for campo in linha.split(separador)]
        return [linha.strip()]

    cabecalho = [campo.lower() for campo in dividir(linhas[0])]
    def indice(*nomes: str) -> int | None:
        for nome in nomes:
            for posicao, campo in enumerate(cabecalho):
                if nome in campo:
                    return posicao
        return None

    col_nome = indice("nome", "título", "titulo", "produto", "product")
    col_preco = indice("preço", "preco", "price", "valor")
    col_link = indice("link", "url", "anúncio", "anuncio")
    col_desc = indice("descri", "description")
    col_img = indice("imagem", "foto", "image")
    if col_nome is None:
        return {"erro": "A tabela precisa de uma coluna de nome/título."}

    criados, repetidos = 0, 0
    for linha in linhas[1:]:
        campos = dividir(linha)
        nome = campos[col_nome] if col_nome < len(campos) else ""
        if not nome:
            continue
        link = campos[col_link] if col_link is not None and col_link < len(campos) else ""
        link = normalizar(link) if link else ""
        if link and db.um("SELECT id FROM produtos WHERE link_compra = ?", (link,)):
            repetidos += 1
            continue
        preco = _preco(campos[col_preco]) if col_preco is not None and col_preco < len(campos) else 0.0
        descricao = campos[col_desc] if col_desc is not None and col_desc < len(campos) else ""
        imagem = campos[col_img] if col_img is not None and col_img < len(campos) else ""
        _salvar_simples(link, nome[:120], preco, imagem, descricao[:600])
        criados += 1
    return {"ok": True, "criados": criados, "repetidos": repetidos,
            "resumo": f"{criados} produto(s) importados da tabela; {repetidos} repetidos."}
