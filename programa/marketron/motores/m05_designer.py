"""M05 — Designer: os anúncios do produto em cada formato de plataforma.

A peça é montada em cima da foto real do produto (a capa que veio do
Assistente de Vendas ou o que o Douglas arrastou para a ficha): fundo
desfocado, foto nítida, nome, preço, selo de oferta e a chamada para comprar.
Sem banco de imagens e sem IA: tudo é composição com Pillow.
"""
from __future__ import annotations

import math
import random
import re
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

# Paletas de campanha independentes da interface e sem imagens externas.
ESTILOS_ANUNCIO = {
    "neon": {"fundo": "#05060F", "fim": "#101B39", "painel": "#10182E",
             "texto": "#F2F6FF", "destaque": "#22E5FF", "botao": "#164DB8"},
    "clean": {"fundo": "#F7F8FA", "fim": "#DDE5EC", "painel": "#FFFFFF",
              "texto": "#182538", "destaque": "#145B72", "botao": "#145B72"},
    "premium": {"fundo": "#17151A", "fim": "#332735", "painel": "#241E28",
                "texto": "#FFF7E6", "destaque": "#EACB85", "botao": "#685025"},
    "natural": {"fundo": "#E5EDE0", "fim": "#C5D8C4", "painel": "#F8FAF5",
                "texto": "#203B2E", "destaque": "#286347", "botao": "#286347"},
    "varejo": {"fundo": "#FFF0D5", "fim": "#FFD0B5", "painel": "#FFFFFF",
               "texto": "#34211B", "destaque": "#A33B16", "botao": "#A33B16"},
    "servicos": {"fundo": "#DBE6F5", "fim": "#B7CBDF", "painel": "#FFFFFF",
                 "texto": "#14283D", "destaque": "#1D5279", "botao": "#1D5279"},
}
CHAMADAS = ["Saiba mais", "Veja os detalhes", "Conheça o produto"]
COMPOSICOES = ("equilibrada", "foto", "texto")


def _luminancia(cor: str) -> float:
    canais = [int(cor[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in canais]
    return sum(v * peso for v, peso in zip(linear, (.2126, .7152, .0722)))


def _contraste(a: str, b: str) -> float:
    claro, escuro = sorted((_luminancia(a), _luminancia(b)), reverse=True)
    return (claro + .05) / (escuro + .05)


def _texto_contraste(fundo: str) -> str:
    return max(("#000000", "#FFFFFF"), key=lambda cor: _contraste(cor, fundo))


def validar_paleta(paleta) -> dict:
    """Somente duas cores hexadecimais; não aceita CSS, caminhos ou campos arbitrários."""
    if paleta is None or paleta == {}:
        return {}
    if not isinstance(paleta, dict) or set(paleta) != {"fundo", "destaque"}:
        raise ValueError("Paleta: informe fundo e destaque.")
    if any(not isinstance(v, str) or not re.fullmatch(r"#[0-9A-Fa-f]{6}", v)
           for v in paleta.values()):
        raise ValueError("Cores devem usar o formato #RRGGBB.")
    return {k: v.upper() for k, v in paleta.items()}


def cores_anuncio(produto: dict) -> dict:
    estilo = produto.get("estilo_anuncio") or "neon"
    cores = dict(ESTILOS_ANUNCIO.get(estilo, ESTILOS_ANUNCIO["neon"]))
    personalizada = validar_paleta(produto.get("paleta_anuncio"))
    if personalizada:
        fundo, destaque = personalizada["fundo"], personalizada["destaque"]
        texto = _texto_contraste(fundo)
        cores.update(fundo=fundo, fim=fundo, painel=fundo, texto=texto, botao=destaque,
                     destaque=destaque if _contraste(destaque, fundo) >= 4.5 else texto)
    cores["texto_botao"] = _texto_contraste(cores["botao"])
    return cores


def aplicar_briefing(produto: dict, contexto: dict) -> dict:
    """Cópia de trabalho; nunca modifica a ficha comercial nem a base VA."""
    novo = dict(produto)
    estilo = contexto.get("estilo_anuncio") or "neon"
    composicao = contexto.get("composicao") or "equilibrada"
    if not isinstance(estilo, str) or estilo not in ESTILOS_ANUNCIO:
        raise ValueError("Estilo de anúncio inválido.")
    if not isinstance(composicao, str) or composicao not in COMPOSICOES:
        raise ValueError("Composição de anúncio inválida.")
    novo.update(estilo_anuncio=estilo, composicao=composicao,
                exibir_preco=contexto.get("exibir_preco", True) is not False,
                paleta_anuncio=validar_paleta(contexto.get("paleta_anuncio")))
    for campo, limite in (("slogan", 100), ("cta", 60)):
        valor = contexto.get(campo, novo.get(campo) or "")
        if not isinstance(valor, str) or len(valor) > limite:
            raise ValueError(f"{campo}: máximo de {limite} caracteres.")
        novo[campo] = " ".join(valor.split())
    return novo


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
    copia = imagem.convert("RGBA")
    copia.thumbnail(tamanho, Image.LANCZOS)
    fundo = Image.new("RGBA", tamanho, (0, 0, 0, 0))
    # Copia o alfa sem aplicá-lo duas vezes.
    fundo.paste(copia, ((tamanho[0] - copia.width) // 2, (tamanho[1] - copia.height) // 2))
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


def _foto_do_produto(produto: dict, variante: int = 0) -> Image.Image | None:
    fotos = list(produto.get("fotos_lista") or [])
    if fotos:
        deslocamento = variante % len(fotos)
        fotos = fotos[deslocamento:] + fotos[:deslocamento]
    for foto in fotos:
        arquivo = (config.DIR_FOTOS / str(foto)).resolve()
        if arquivo.is_relative_to(config.DIR_FOTOS.resolve()) and arquivo.is_file():
            try:
                with Image.open(arquivo) as entrada:
                    return ImageOps.exif_transpose(entrada).convert("RGBA")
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


def _texto_limitado(desenho, texto: str, fonte, largura: int, max_linhas: int,
                     truncar: bool = True) -> list[str]:
    """Quebra inclusive palavras longas, com reticência dentro da caixa."""
    linhas, atual = [], ""
    for palavra in str(texto or "").split():
        teste = (atual + " " + palavra).strip()
        if desenho.textlength(teste, font=fonte) <= largura:
            atual = teste
            continue
        if atual:
            linhas.append(atual)
            atual = ""
        for letra in palavra:
            if atual and desenho.textlength(atual + letra, font=fonte) > largura:
                linhas.append(atual)
                atual = ""
            atual += letra
    if atual:
        linhas.append(atual)
    if truncar and len(linhas) > max_linhas:
        linhas = linhas[:max_linhas]
        ultima = linhas[-1]
        while ultima and desenho.textlength(ultima + "…", font=fonte) > largura:
            ultima = ultima[:-1]
        linhas[-1] = ultima + "…"
    return linhas


def _bloco(desenho, caixa, texto: str, tamanho: int, cor: str, max_linhas: int = 2,
           negrito: bool = True, auditoria: list | None = None,
           campo: str = "texto") -> None:
    """Prioriza texto integral; registra redução, abreviação ou omissão."""
    x, y, direita, baixo = caixa
    largura, altura = direita - x, baixo - y
    if not texto:
        return
    if largura <= 0 or altura <= 0:
        if auditoria is not None:
            auditoria.append({"campo": campo, "estado": "omitido", "fonte": None})
        return
    ideal = max(12, tamanho)
    minimo = max(12, round(ideal * .65))
    for truncar in (False, True):
        for pontos in range(ideal, minimo - 1, -1):
            fonte = _fonte(pontos, negrito)
            integrais = _texto_limitado(desenho, texto, fonte, largura, max_linhas, truncar=False)
            if not integrais:
                return
            abreviado = len(integrais) > max_linhas
            if abreviado and not truncar:
                continue
            linhas = _texto_limitado(desenho, texto, fonte, largura, max_linhas) if abreviado else integrais
            caixas = [desenho.textbbox((0, 0), l, font=fonte) for l in linhas]
            alturas = [b[3] - b[1] for b in caixas]
            espaco = max(3, pontos // 5)
            if (sum(alturas) + espaco * (len(linhas) - 1) <= altura
                    and all(b[2] - b[0] <= largura for b in caixas)):
                for linha, b, medida in zip(linhas, caixas, alturas):
                    desenho.text((x - b[0], y - b[1]), linha, font=fonte, fill=cor)
                    y += medida + espaco
                if auditoria is not None:
                    auditoria.append({"campo": campo,
                        "estado": "abreviado" if abreviado else "reduzido" if pontos < ideal else "ok",
                        "fonte": pontos})
                return
    if auditoria is not None:
        auditoria.append({"campo": campo, "estado": "omitido", "fonte": None})


def auditar_contraste(cores: dict) -> list[dict]:
    """Contraste nominal em regiões sólidas, com limiar conservador de 4,5:1."""
    pares = (("Texto principal", "texto", "painel"),
             ("Destaques", "destaque", "painel"),
             ("Chamada", "texto_botao", "botao"))
    return [{"campo": nome, "razao": round(_contraste(cores[frente], cores[fundo]), 2),
             "adequado": _contraste(cores[frente], cores[fundo]) >= 4.5}
            for nome, frente, fundo in pares]


def diagnostico_visual(campos: list, foto_presente: bool, foto_solicitada: bool,
                       contraste: list | None = None) -> dict:
    avisos = []
    if not foto_presente:
        avisos.append("Foto cadastrada não pôde ser usada." if foto_solicitada else
                      "Peça sem foto do produto; confirme se é intencional.")
    for item in campos:
        if item["estado"] == "omitido":
            avisos.append(item["campo"] + ": não coube na área reservada.")
        elif item["estado"] == "abreviado":
            avisos.append(item["campo"] + ": texto abreviado; revise a peça.")
    for item in contraste or []:
        if not item["adequado"]:
            avisos.append(item["campo"] + ": contraste nominal abaixo de 4,5:1.")
    return {"estado": "revisar" if avisos else "ok", "avisos": avisos,
            "campos": campos, "foto_presente": foto_presente,
            "contraste": contraste or []}


def montar_anuncio(produto: dict, formato: str, semente: int, variante: int = 0) -> Image.Image:
    """Composição de foto, texto e CTA em regiões distintas e reproduzíveis."""
    largura, altura = LARGURAS.get(formato, (1080, 1080))
    estilo = produto.get("estilo_anuncio") or "neon"
    cores = cores_anuncio(produto)
    campos_auditados = []
    foto = _foto_do_produto(produto, variante)
    if foto is None and produto.get("foto_obrigatoria"):
        raise ValueError("A foto selecionada está ausente ou não pode ser lida.")
    imagem = _gradiente((largura, altura), cores["fundo"], cores["fim"])
    if estilo == "neon" and not produto.get("paleta_anuncio"):
        imagem = _brilhos(imagem, semente + variante)
    desenho = ImageDraw.Draw(imagem)
    unidade = min(largura, altura)
    margem = int(unidade * .065)
    # Margem adicional no topo/rodapé vertical: área útil para sobreposições da interface.
    topo = int(altura * .12) if formato == "story" else margem
    chao = int(altura * .83) if formato == "story" else altura - margem
    horizontal = largura / altura > 1.3
    composicao = produto.get("composicao", "equilibrada")
    proporcao_foto = {"foto": .58, "texto": .38}.get(composicao, .50)
    if horizontal and foto is not None:
        corte = int(largura * (1 - proporcao_foto))
        painel = (margem, topo, corte - margem // 3, chao)
        area_foto = (corte + margem // 3, topo, largura - margem, chao)
    elif foto is not None:
        corte = topo + int((chao - topo) * proporcao_foto)
        area_foto = (margem, topo, largura - margem, corte - margem // 3)
        painel = (margem, corte, largura - margem, chao)
    else:
        painel = (margem, topo, largura - margem, chao)
        area_foto = None
    if foto is not None and area_foto:
        x, y, r, b = area_foto
        desenho.rounded_rectangle(area_foto, radius=max(8, margem // 3), fill=cores["painel"])
        encaixe = _caber(foto, (r - x, b - y))
        imagem.paste(encaixe, (x, y), encaixe.getchannel("A"))
    desenho.rounded_rectangle(painel, radius=max(8, margem // 3), fill=cores["painel"])
    x, y, r, b = painel
    folga = max(12, margem // 3)
    x += folga
    r -= folga
    y += folga
    b -= folga
    area = b - y
    preco, antigo = _preco_do_produto(produto)
    exibir_preco = produto.get("exibir_preco", True)
    chamada = CHAMADAS[variante % len(CHAMADAS)]
    # Não sugerir oferta quando não há desconto válido.
    if preco > 0 and antigo > preco and exibir_preco:
        chamada = "Confira a oferta"
    chamada = produto.get("cta") or chamada
    marca = str(produto.get("marca") or "").strip()
    if marca.lower() in ("genérico", "generico", "sem marca", "semmarca", "n/a"):
        marca = ""
    cabecalho = " · ".join(t for t in (marca, produto.get("slogan") or "") if t)
    if cabecalho:
        _bloco(desenho, (x, y, r, y + int(area * .16)), cabecalho, int(unidade * .034),
               cores["destaque"], 2, auditoria=campos_auditados, campo="Marca/slogan")
    _bloco(desenho, (x, y + int(area * .19), r, y + int(area * .48)),
           str(produto.get("nome") or "Produto"), int(unidade * .052), cores["texto"], 2,
           auditoria=campos_auditados, campo="Nome")
    if exibir_preco:
        valor = _reais(preco) if preco > 0 else "Sob consulta"
        if antigo > preco > 0:
            valor = _reais(preco) + " | Antes: " + _reais(antigo)
        _bloco(desenho, (x, y + int(area * .51), r, y + int(area * .72)),
               valor, int(unidade * .052), cores["destaque"], 2,
               auditoria=campos_auditados, campo="Preço")
    elif produto.get("descricao"):
        _bloco(desenho, (x, y + int(area * .51), r, y + int(area * .72)),
               str(produto["descricao"]), int(unidade * .032), cores["texto"], 2, False,
               auditoria=campos_auditados, campo="Descrição")
    botao = (x, y + int(area * .77), r, b)
    desenho.rounded_rectangle(botao, radius=max(8, folga // 2), fill=cores["botao"])
    bx, by, br, bb = botao
    _bloco(desenho, (bx + folga, by + folga // 2, br - folga, bb - folga // 3),
           chamada, int(unidade * .034), cores["texto_botao"], 1,
           auditoria=campos_auditados, campo="Chamada")
    imagem.info["auditoria_visual"] = diagnostico_visual(campos_auditados, foto is not None, bool(produto.get("fotos_lista")), auditar_contraste(cores))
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
        produto = aplicar_briefing(produto, contexto)
        estilo = produto["estilo_anuncio"]
        quantidade = max(1, min(3, int(contexto.get("variantes") or 1)))
        formatos = [chave for chave in (contexto.get("formatos") or ["feed", "story"])
                    if chave in config.FORMATOS_ANUNCIO]
        semente = int(produto["id"] or 1) * 13 + 7
        pasta = (config.DIR_SAIDAS / "anuncios" / f"{slug(produto['nome'])}_{produto['id']}"
                 / f"artes_{uuid.uuid4().hex}")
        pasta.mkdir(parents=True, exist_ok=False)

        pecas: list[dict] = []
        for formato in formatos:
            cartoes = 3 if formato == "carrossel" else quantidade
            for indice in range(1, cartoes + 1):
                imagem = montar_anuncio(produto, formato, semente, indice - 1)
                auditoria = imagem.info.get("auditoria_visual")
                try:
                    arquivo = self._salvar(imagem, produto, formato, pasta, indice)
                finally:
                    imagem.close()
                largura, altura = LARGURAS[formato]
                pecas.append({"arquivo": arquivo, "formato": formato,
                              "nome_formato": config.FORMATOS_ANUNCIO[formato]["nome"],
                              "largura": largura, "altura": altura,
                              "estilo": estilo, "variante": indice, "auditoria_visual": auditoria})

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
