"""M05 — Designer: os anúncios do produto em cada formato de plataforma.

A peça é montada em cima da foto real do produto (a capa que veio do
Assistente de Vendas ou o que o Douglas arrastou para a ficha): fundo
desfocado, foto nítida, nome, preço, selo de oferta e a chamada para comprar.
Sem banco de imagens e sem IA: tudo é composição com Pillow.
"""
from __future__ import annotations

import math
import random
import uuid
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

from .. import config

from ..core import db
from ..core.util import slug
from .base import Motor

LARGURAS = {chave: (dado["largura"], dado["altura"]) for chave, dado in config.FORMATOS_ANUNCIO.items()}
LARGURAS.setdefault("banner", (1200, 628))
LARGURAS.setdefault("story", (1080, 1920))

CHAMADAS = ["Compre aqui", "Aproveite a oferta", "Peça o seu", "Link na bio"]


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
    for cor in (config.PALETA["ciano"], config.PALETA["magenta"], config.PALETA["azul"]):
        raio = aleatorio.randint(180, 430)
        x = aleatorio.randint(-raio // 2, imagem.width - raio // 2)
        y = aleatorio.randint(-raio // 2, imagem.height - raio // 2)
        desenho.ellipse([x, y, x + raio, y + raio], fill=cor + "3A")
    camada = camada.filter(ImageFilter.GaussianBlur(radius=48))
    return Image.alpha_composite(imagem.convert("RGBA"), camada).convert("RGB")


def _recortar_preencher(imagem: Image.Image, tamanho: tuple[int, int]) -> Image.Image:
    """Corta a foto para preencher o espaço sem deformar."""
    largura, altura = tamanho
    proporcao = max(largura / imagem.width, altura / imagem.height)
    nova = (max(1, int(imagem.width * proporcao)), max(1, int(imagem.height * proporcao)))
    redimensionada = imagem.resize(nova, Image.LANCZOS)
    esquerda = (redimensionada.width - largura) // 2
    topo = (redimensionada.height - altura) // 2
    return redimensionada.crop((esquerda, topo, esquerda + largura, topo + altura))


def _caber(imagem: Image.Image, tamanho: tuple[int, int]) -> Image.Image:
    """Encaixa a foto inteira dentro do espaço, sem cortar o produto."""
    copia = imagem.copy()
    copia.thumbnail(tamanho, Image.LANCZOS)
    fundo = Image.new("RGBA", tamanho, (0, 0, 0, 0))
    fundo.paste(copia, ((tamanho[0] - copia.width) // 2, (tamanho[1] - copia.height) // 2),
                copia if copia.mode == "RGBA" else None)
    return fundo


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
    linhas = _quebrar_por_pixels(desenho, texto, fonte, largura_max) if largura_max \
        else [texto]
    if len(linhas) > max_linhas:
        linhas = linhas[:max_linhas]
        linhas[-1] = linhas[-1].rstrip(" .,:;") + "..."
    altura = getattr(fonte, "size", 40)
    for linha in linhas:
        desenho.text((x, y), linha, font=fonte, fill=cor)
        y += altura + entrelinha
    return y


def _reais(valor: float) -> str:
    return "R$ " + f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _preco_do_produto(produto: dict) -> tuple[float, float]:
    preco = float(produto.get("preco") or 0)
    promo = float(produto.get("preco_promocional") or 0)
    preco = preco if math.isfinite(preco) and preco > 0 else 0
    promo = promo if math.isfinite(promo) and 0 < promo < preco else 0
    return (promo or preco), preco


def _foto_do_produto(produto: dict) -> Image.Image | None:
    for foto in produto.get("fotos_lista") or []:
        arquivo = (config.DIR_FOTOS / str(foto)).resolve()
        if arquivo.is_relative_to(config.DIR_FOTOS.resolve()) and arquivo.is_file():
            try:
                with Image.open(arquivo) as entrada:
                    return ImageOps.exif_transpose(entrada).convert("RGB")
            except (OSError, ValueError):
                continue
    return None


def _marca_loja(produto: dict) -> str:
    marca = (produto.get("marca") or "").strip()
    if marca.lower() in ("", "genérico", "generico", "sem marca", "semmarca", "n/a"):
        marca = (produto.get("sites") or "").split(",")[0].strip()
    return marca or "Loja"


def _selo(desenho: ImageDraw.ImageDraw, x: int, y: int, texto: str, cor: str,
          tamanho_fonte: int) -> tuple[int, int]:
    fonte = _fonte(tamanho_fonte, True)
    largura = int(desenho.textlength(texto, font=fonte)) + tamanho_fonte * 2
    altura = int(tamanho_fonte * 2.1)
    desenho.rounded_rectangle([x, y, x + largura, y + altura], radius=altura // 2, fill=cor)
    desenho.text((x + tamanho_fonte, y + tamanho_fonte * 0.42), texto, font=fonte, fill="#FFFFFF")
    return largura, altura


def montar_anuncio(produto: dict, formato: str, semente: int, variante: int = 0) -> Image.Image:
    """Monta uma peça de anúncio no formato pedido."""
    largura, altura = LARGURAS.get(formato, (1080, 1080))
    formato_info = config.FORMATOS_ANUNCIO.get(formato, {"nome": formato})
    foto = _foto_do_produto(produto)
    if foto is not None:
        fundo = _recortar_preencher(foto, (largura, altura)).filter(ImageFilter.GaussianBlur(38))
        fundo = Image.blend(fundo, Image.new("RGB", (largura, altura), config.PALETA["fundo"]), 0.55)
        imagem = _brilhos(fundo, semente + variante)
    else:
        imagem = _brilhos(_gradiente((largura, altura), config.PALETA["fundo"],
                                     config.PALETA["fundo_2"]), semente + variante)

    desenho = ImageDraw.Draw(imagem)
    margem = int(min(largura, altura) * 0.07)
    largura_util = largura - margem * 2
    preco, preco_antigo = _preco_do_produto(produto)
    tem_promo = preco_antigo > preco > 0
    horizontal = largura / altura > 1.3

    # área da foto: à direita no formato largo, no alto nos demais
    if horizontal:
        area_foto = (int(largura * 0.52), margem, largura - margem, altura - margem)
    else:
        altura_foto = int(altura * (0.46 if formato == "story" else 0.5))
        area_foto = (margem, int(altura * 0.14), largura - margem, int(altura * 0.14) + altura_foto)

    if foto is not None:
        encaixada = _caber(foto, (area_foto[2] - area_foto[0], area_foto[3] - area_foto[1]))
        mascara = Image.new("L", encaixada.size, 0)
        ImageDraw.Draw(mascara).rounded_rectangle(
            [0, 0, encaixada.width - 1, encaixada.height - 1],
            radius=int(min(encaixada.size) * 0.05), fill=255,
        )
        mascara = ImageChops.multiply(mascara, encaixada.getchannel("A"))
        imagem.paste(encaixada, (area_foto[0], area_foto[1]), mascara)
        desenho = ImageDraw.Draw(imagem)

    # nome da loja no topo
    loja = _marca_loja(produto)
    fonte_loja = _fonte(max(20, int(min(largura, altura) * 0.032)), True)
    desenho.text((margem, margem - int(fonte_loja.size * 0.6)), loja.upper(),
                 font=fonte_loja, fill=config.PALETA["ciano"])

    if tem_promo and preco_antigo > 0:
        desconto = round((1 - preco / preco_antigo) * 100)
        if desconto >= 5:
            _selo(desenho, largura - margem - int(largura * 0.24), margem - int(fonte_loja.size * 0.9),
                  f"-{desconto}%", config.PALETA["magenta"], max(18, int(min(largura, altura) * 0.03)))

    # textos empilhados de baixo para cima, para nunca se sobreporem
    if horizontal:
        x_texto = margem
        largura_texto = int(largura * 0.46)
        chao = altura - margem
    else:
        x_texto = margem
        largura_texto = largura_util
        chao = altura - margem

    fonte_cta = _fonte(max(20, int(min(largura, altura) * 0.036)), True)
    chamada = (CHAMADAS[variante % len(CHAMADAS)] if formato != "carrossel"
               else ["Compre aqui", "Veja os detalhes", "Aproveite hoje"][variante % 3])
    largura_cta = int(desenho.textlength(chamada, font=fonte_cta)) + int(fonte_cta.size * 2.4)
    altura_cta = int(fonte_cta.size * 2.3)
    y_cta = chao - altura_cta

    fonte_preco = _fonte(max(30, int(min(largura, altura) * 0.075)), True)
    fonte_antigo = _fonte(max(18, int(fonte_preco.size * 0.46)))
    altura_preco = int(fonte_preco.size * 1.2)
    y_preco = y_cta - 18 - altura_preco
    y_antigo = y_preco - int(fonte_antigo.size * 1.35) if tem_promo else y_preco
    if tem_promo:
        desenho.text((x_texto, y_antigo), _reais(preco_antigo), font=fonte_antigo,
                     fill=config.PALETA["texto_fraco"])
        meio = y_antigo + int(fonte_antigo.size * 0.55)
        largura_risco = desenho.textlength(_reais(preco_antigo), font=fonte_antigo)
        desenho.line([(x_texto, meio), (x_texto + largura_risco, meio)],
                     fill=config.PALETA["erro"], width=3)

    fonte_nome = _fonte(max(26, int(min(largura, altura) * 0.05)), True)
    altura_nome = int(fonte_nome.size * 1.25)
    nome = (produto.get("nome") or "Produto").strip()
    todas_as_linhas = _quebrar_por_pixels(desenho, nome, fonte_nome, largura_texto)
    linhas_nome = todas_as_linhas[:2]
    if len(todas_as_linhas) > 2:
        linhas_nome[1] = linhas_nome[1].rstrip(" .,;") + "…"
    y_nome = y_antigo - 14 - altura_nome * len(linhas_nome)
    for indice, linha in enumerate(linhas_nome):
        desenho.text((x_texto, y_nome + indice * altura_nome), linha, font=fonte_nome,
                     fill=config.PALETA["texto"])

    desenho.rounded_rectangle([x_texto, y_cta, x_texto + largura_cta, y_cta + altura_cta],
                              radius=altura_cta // 2, fill=config.PALETA["azul"])
    desenho.text((x_texto + int(fonte_cta.size * 1.2), y_cta + int(fonte_cta.size * 0.58)),
                 chamada, font=fonte_cta, fill="#FFFFFF")
    desenho.text((x_texto, y_preco),
                 _reais(preco) if preco > 0 else "Sob consulta",
                 font=fonte_preco, fill=config.PALETA["ciano"])

    # rodapé: site de compra (o link completo vai no texto do anúncio)
    if produto.get("sites"):
        rodape = "Compre em " + str(produto["sites"]).split(",")[0]
        fonte_rodape = _fonte(max(16, int(min(largura, altura) * 0.024)))
        desenho.text((x_texto, altura - margem + int(fonte_rodape.size * 0.2)), rodape,
                     font=fonte_rodape, fill=config.PALETA["texto_fraco"])
    return imagem


class Designer(Motor):
    identificador = "M05"
    nome = "Designer"
    responsabilidade = "Monta o anúncio do produto em cada formato de plataforma."
    categoria = "conteudo"

    def _salvar(self, imagem: Image.Image, produto: dict, formato: str, pasta: Path,
                indice: int) -> str:
        arquivo = pasta / f"{formato}_{indice:02d}.jpg"
        imagem.convert("RGB").save(arquivo, "JPEG", quality=92, optimize=True)
        return str(arquivo)

    def executar(self, contexto: dict | None = None) -> dict:
        contexto = contexto or {}
        produto_id = contexto.get("produto_id")
        produto = db.um("SELECT * FROM produtos WHERE id = ?", (produto_id,)) if produto_id else db.um(
            "SELECT * FROM produtos ORDER BY id LIMIT 1"
        )
        if produto is None:
            return {"resumo": "Escolha um produto no catálogo antes de montar o anúncio."}

        from ..core.servidor import _lista

        produto["fotos_lista"] = _lista(produto.get("fotos"))
        formatos = [chave for chave in (contexto.get("formatos") or ["feed", "story"])
                    if chave in config.FORMATOS_ANUNCIO]
        semente = int(produto["id"] or 1) * 13 + 7
        pasta = (config.DIR_SAIDAS / "anuncios" / f"{slug(produto['nome'])}_{produto['id']}"
                 / f"artes_{uuid.uuid4().hex}")
        pasta.mkdir(parents=True, exist_ok=False)

        pecas: list[dict] = []
        for formato in formatos:
            cartoes = 3 if formato == "carrossel" else 1
            for indice in range(1, cartoes + 1):
                imagem = montar_anuncio(produto, formato, semente, indice - 1)
                arquivo = self._salvar(imagem, produto, formato, pasta, indice)
                largura, altura = LARGURAS[formato]
                pecas.append({"arquivo": arquivo, "formato": formato,
                              "nome_formato": config.FORMATOS_ANUNCIO[formato]["nome"],
                              "largura": largura, "altura": altura})

        # Cada formato tem seu próprio rascunho. Nunca substituir a mídia
        # de um conteúdo aprovado ou de um anúncio de outra campanha.
        for peca in pecas:
            peca["conteudo_id"] = db.inserir(
                "INSERT INTO conteudos (campanha_id, produto_id, tipo, formato, titulo, corpo,"
                " arquivo, status, criado_em) VALUES (?, ?, 'imagem', ?, ?, ?, ?, 'rascunho', ?)",
                (contexto.get("campanha_id"), produto["id"], peca["formato"],
                 f"{produto['nome']} — {peca['nome_formato']}",
                 produto.get("descricao") or "", peca["arquivo"], db.agora()),
            )
        return {
            "resumo": f"{len(pecas)} peças de anúncio de {produto['nome']} em {len(formatos)} formato(s).",
            "pecas": pecas,
            "formatos": formatos,
            "pasta": str(pasta),
        }
