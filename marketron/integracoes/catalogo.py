"""Coleta o produto direto do anúncio: site próprio, Shopee ou Mercado Livre.

Lê a página pública, extrai título, descrição, preço e a primeira imagem, baixa
a imagem para a pasta de saídas e cria o produto com os campos de marketing
vazios para o Douglas revisar. Não usa API paga nem login.
"""
from __future__ import annotations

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


def coletar(url: str, dados: dict | None = None) -> dict:
    dados = dados or {}
    if not re.match(r"^https?://", url or "", re.IGNORECASE):
        return {"erro": "Cole o link completo do anúncio (começa com https://)."}

    host = urllib.parse.urlparse(url).hostname or ""
    origem = _origem(host)
    titulo = dados.get("titulo") or ""
    descricao = dados.get("descricao") or ""
    preco = _preco(str(dados.get("preco") or ""))
    imagem = dados.get("imagem") or ""
    aviso = ""

    if not titulo:
        pedido = urllib.request.Request(url, headers={"User-Agent": NAVEGADOR,
                                                      "Accept-Language": "pt-BR,pt;q=0.9"})
        try:
            with urllib.request.urlopen(pedido, timeout=20) as resposta:
                html = resposta.read(LIMITE_BYTES).decode("utf-8", "ignore")
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError) as erro:
            return {
                "erro": f"A página não abriu para leitura ({erro}).",
                "dica": "Copie título, preço e descrição do anúncio e preencha os campos ao lado.",
                "origem": origem,
            }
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
