"""M05 — Designer: banners, carrosséis e peças procedurais (Pillow + SVG).

Nada de banco de imagens: as peças são compostas por código, com paleta e
grade próprias. A mesma semente sempre gera a mesma arte, o que permite
reproduzir e versionar materiais.
"""
from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .. import config

from ..core import db
from ..core.util import quebrar_texto, slug
from .base import Motor

LARGURAS = {"banner": (1080, 1080), "carrossel": (1080, 1350), "story": (1080, 1920)}


def _fonte(tamanho: int, negrito: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    caminho = config.caminho_fonte(negrito)
    if caminho:
        try:
            return ImageFont.truetype(caminho, tamanho)
        except OSError:
            pass
    try:
        return ImageFont.load_default(size=tamanho)
    except TypeError:
        return ImageFont.load_default()


def _gradiente(tamanho: tuple[int, int], inicio: str, fim: str) -> Image.Image:
    largura, altura = tamanho
    base = Image.new("RGB", tamanho, inicio)
    desenho = ImageDraw.Draw(base)
    r1, g1, b1 = Image.new("RGB", (1, 1), inicio).getpixel((0, 0))
    r2, g2, b2 = Image.new("RGB", (1, 1), fim).getpixel((0, 0))
    for y in range(altura):
        fator = y / max(altura - 1, 1)
        desenho.line([(0, y), (largura, y)], fill=(
            int(r1 + (r2 - r1) * fator),
            int(g1 + (g2 - g1) * fator),
            int(b1 + (b2 - b1) * fator),
        ))
    return base


def _brilhos(imagem: Image.Image, semente: int) -> Image.Image:
    aleatorio = random.Random(semente)
    camada = Image.new("RGBA", imagem.size, (0, 0, 0, 0))
    desenho = ImageDraw.Draw(camada)
    for cor in (config.PALETA["ciano"], config.PALETA["violeta"], config.PALETA["azul"]):
        raio = aleatorio.randint(180, 430)
        x = aleatorio.randint(-raio // 2, imagem.width - raio // 2)
        y = aleatorio.randint(-raio // 2, imagem.height - raio // 2)
        desenho.ellipse([x, y, x + raio, y + raio], fill=cor + "3A")
    camada = camada.filter(ImageFilter.GaussianBlur(radius=48))
    return Image.alpha_composite(imagem.convert("RGBA"), camada).convert("RGB")


def _marca(desenho: ImageDraw.ImageDraw, x: int, y: int, tamanho: int) -> None:
    """Símbolo M geométrico com seta ascendente."""
    largura = tamanho
    desenho.line([(x, y + largura), (x, y + largura * 0.25), (x + largura * 0.5, y + largura * 0.7),
                  (x + largura, y + largura * 0.25), (x + largura, y + largura)],
                 fill=config.PALETA["ciano"], width=max(4, tamanho // 14), joint="curve")
    desenho.polygon([(x + largura * 0.78, y), (x + largura * 1.12, y + largura * 0.12),
                     (x + largura * 0.92, y + largura * 0.34)], fill=config.PALETA["violeta"])


def _quebrar_por_pixels(desenho: ImageDraw.ImageDraw, texto: str,
                        fonte: ImageFont.ImageFont, largura: int) -> list[str]:
    palavras, linhas, atual = (texto or "").split(), [], ""
    for palavra in palavras:
        teste = f"{atual} {palavra}".strip()
        if desenho.textlength(teste, font=fonte) <= largura or not atual:
            atual = teste
        else:
            linhas.append(atual)
            atual = palavra
    if atual:
        linhas.append(atual)
    return linhas


def _escrever(desenho: ImageDraw.ImageDraw, posicao: tuple[int, int], texto: str,
              fonte: ImageFont.ImageFont, cor: str, entrelinha: int = 12,
              largura_max: int | None = None, max_linhas: int = 4) -> int:
    x, y = posicao
    if largura_max:
        linhas = _quebrar_por_pixels(desenho, texto, fonte, largura_max)
    else:
        linhas = quebrar_texto(texto, 26)
    if len(linhas) > max_linhas:
        linhas = linhas[:max_linhas]
        linhas[-1] = linhas[-1].rstrip(" .,:;") + "..."
    altura = getattr(fonte, "size", 40)
    for linha in linhas:
        desenho.text((x, y), linha, font=fonte, fill=cor)
        y += altura + entrelinha
    return y


def _compor(produto: dict, titulo: str, subtitulo: str, chamada: str,
            largura: int, altura: int, semente: int) -> Image.Image:
    imagem = _brilhos(_gradiente((largura, altura), config.PALETA["fundo"], config.PALETA["fundo_2"]), semente)
    desenho = ImageDraw.Draw(imagem)
    margem = int(largura * 0.08)
    _marca(desenho, margem, margem, 72)
    desenho.text((margem + 96, margem + 8), "MARKETRON", font=_fonte(34, True), fill=config.PALETA["texto"])
    desenho.text((margem + 96, margem + 48), config.APP_SLOGAN, font=_fonte(20), fill=config.PALETA["texto_fraco"])

    y = int(altura * 0.24)
    largura_texto = largura - margem * 2
    y = _escrever(desenho, (margem, y), titulo, _fonte(72, True), config.PALETA["texto"], 16,
                  largura_max=largura_texto, max_linhas=3)
    y += 22
    y = _escrever(desenho, (margem, y), subtitulo, _fonte(32), config.PALETA["texto_fraco"], 10,
                  largura_max=largura_texto, max_linhas=3)
    y += 34

    largura_pilula = min(largura - margem * 2, 620)
    desenho.rounded_rectangle([margem, y, margem + largura_pilula, y + 96], radius=48,
                             fill=config.PALETA["azul"])
    desenho.text((margem + 36, y + 28), chamada[:34], font=_fonte(30, True), fill="#FFFFFF")
    y += 130

    desenho.line([(margem, altura - margem - 40), (largura - margem, altura - margem - 40)],
                 fill=config.PALETA["borda"], width=2)
    desenho.text((margem, altura - margem - 24), produto.get("nome", "Produto"),
                 font=_fonte(24), fill=config.PALETA["texto_fraco"])
    return imagem


def _para_svg(titulo: str, subtitulo: str, chamada: str, largura: int, altura: int) -> str:
    linhas = quebrar_texto(titulo, 26)
    texto = "".join(
        f'<text x="86" y="{300 + i * 92}" font-family="Segoe UI, Arial" font-size="72" '
        f'font-weight="700" fill="{config.PALETA["texto"]}">{linha}</text>'
        for i, linha in enumerate(linhas)
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" height="{altura}" viewBox="0 0 {largura} {altura}">
  <defs>
    <linearGradient id="fundo" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="{config.PALETA['fundo']}"/>
      <stop offset="1" stop-color="{config.PALETA['fundo_2']}"/>
    </linearGradient>
    <radialGradient id="brilho" cx="0.8" cy="0.2" r="0.7">
      <stop offset="0" stop-color="{config.PALETA['violeta']}" stop-opacity="0.45"/>
      <stop offset="1" stop-color="{config.PALETA['violeta']}" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect width="100%" height="100%" fill="url(#fundo)"/>
  <rect width="100%" height="100%" fill="url(#brilho)"/>
  <text x="86" y="120" font-family="Segoe UI, Arial" font-size="34" font-weight="700" fill="{config.PALETA['ciano']}">MARKETRON</text>
  {texto}
  <text x="86" y="{300 + len(linhas) * 92 + 40}" font-family="Segoe UI, Arial" font-size="32" fill="{config.PALETA['texto_fraco']}">{subtitulo[:60]}</text>
  <rect x="86" y="{altura - 260}" width="620" height="96" rx="48" fill="{config.PALETA['azul']}"/>
  <text x="122" y="{altura - 200}" font-family="Segoe UI, Arial" font-size="30" font-weight="700" fill="#fff">{chamada[:34]}</text>
</svg>"""


class Designer(Motor):
    identificador = "M05"
    nome = "Designer"
    responsabilidade = "Criação automática de banners, anúncios e carrosséis."
    categoria = "conteudo"

    def _gerar_peca(self, produto: dict, formato: str, titulo: str, subtitulo: str,
                    chamada: str, semente: int, indice: int = 1) -> dict:
        largura, altura = LARGURAS.get(formato, LARGURAS["banner"])
        imagem = _compor(produto, titulo, subtitulo, chamada, largura, altura, semente + indice)
        pasta = db.config.DIR_SAIDAS / "conteudos" / f"arte_{produto['id']}_{semente}"
        pasta.mkdir(parents=True, exist_ok=True)
        png = pasta / f"{formato}_{indice:02d}.png"
        imagem.save(png, "PNG")
        if indice == 1:
            (pasta / f"{formato}.svg").write_text(
                _para_svg(titulo, subtitulo, chamada, largura, altura), encoding="utf-8")
        return {"arquivo": str(png), "formato": formato, "largura": largura, "altura": altura}

    def executar(self, contexto: dict | None = None) -> dict:
        produto_id = contexto.get("produto_id")
        produto = db.um("SELECT * FROM produtos WHERE id = ?", (produto_id,)) if produto_id else db.um(
            "SELECT * FROM produtos ORDER BY id LIMIT 1"
        )
        if produto is None:
            return {"resumo": "Cadastre um produto antes de gerar arte."}

        conteudo = db.um(
            "SELECT * FROM conteudos WHERE produto_id = ? ORDER BY id DESC LIMIT 1", (produto["id"],)
        )
        titulo = (conteudo["titulo"] if conteudo else produto["nome"])[:60]
        subtitulo = (produto.get("descricao") or "Software local, sem assinatura.")[:110]
        chamada = "Baixe e teste"
        semente = int(produto["id"] or 1) * 13 + 7

        pecas = [
            self._gerar_peca(produto, "banner", titulo, subtitulo, chamada, semente),
            self._gerar_peca(produto, "carrossel", titulo, subtitulo, chamada, semente, 1),
            self._gerar_peca(produto, "carrossel", "Como funciona", subtitulo, "Deslize para ver", semente, 2),
            self._gerar_peca(produto, "carrossel", "Por que usar", subtitulo, "Sem nuvem, sem IA", semente, 3),
            self._gerar_peca(produto, "story", "Novidade no ar", subtitulo, "Arraste para cima", semente),
        ]
        if conteudo:
            db.atualizar(
                "UPDATE conteudos SET arquivo = ? WHERE id = ?",
                (pecas[0]["arquivo"], conteudo["id"]),
            )
        return {
            "resumo": f"{len(pecas)} peças geradas para {produto['nome']}.",
            "pecas": pecas,
            "pasta": str(Path(pecas[0]["arquivo"]).parent),
        }
