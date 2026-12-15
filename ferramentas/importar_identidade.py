"""Gera o ícone, os logotipos e a tela de abertura a partir das artes do Douglas.

As artes originais ficam em `identidade_visual/fonte/`:
  - `icone_marketron.png`  (quadrado, o símbolo do programa)
  - `splash_marketron.png` (tela de carregamento, 16:9)

Uso: python ferramentas/importar_identidade.py
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

RAIZ = Path(__file__).resolve().parent.parent
DESTINO = RAIZ / "programa" / "identidade_visual"
FONTE = DESTINO / "fonte"

ICONE = FONTE / "icone_marketron.png"
SPLASH = FONTE / "splash_marketron.png"

TAMANHOS_ICO = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]


def _quadrado_com_cantos_arredondados(imagem: Image.Image, raio_relativo: float = 0.21) -> Image.Image:
    """Recorta a arte no mesmo formato arredondado que ela já desenha."""
    imagem = imagem.convert("RGBA")
    lado = min(imagem.size)
    if imagem.width != imagem.height:
        esquerda = (imagem.width - lado) // 2
        topo = (imagem.height - lado) // 2
        imagem = imagem.crop((esquerda, topo, esquerda + lado, topo + lado))
    mascara = Image.new("L", (lado, lado), 0)
    desenho = ImageDraw.Draw(mascara)
    desenho.rounded_rectangle(
        [0, 0, lado - 1, lado - 1], radius=int(lado * raio_relativo), fill=255
    )
    mascara = mascara.filter(ImageFilter.GaussianBlur(radius=max(1, lado // 400)))
    imagem.putalpha(mascara)
    return imagem


def gerar_icone() -> None:
    if not ICONE.exists():
        raise SystemExit(f"Arte do ícone não encontrada: {ICONE}")
    arte = _quadrado_com_cantos_arredondados(Image.open(ICONE))
    arte.resize((512, 512), Image.LANCZOS).save(DESTINO / "logo.png")
    arte.resize((256, 256), Image.LANCZOS).save(DESTINO / "logo_256.png")
    arte.resize((64, 64), Image.LANCZOS).save(DESTINO / "favicon.png")
    # o .ico carrega todos os tamanhos de uma vez
    arte_vetorial = arte.resize((256, 256), Image.LANCZOS)
    arte_vetorial.save(DESTINO / "marketron.ico", sizes=TAMANHOS_ICO)
    print(f"Ícone gerado: {DESTINO / 'marketron.ico'}")


def gerar_splash() -> None:
    if not SPLASH.exists():
        raise SystemExit(f"Arte da abertura não encontrada: {SPLASH}")
    arte = Image.open(SPLASH).convert("RGB")
    largura = 1400
    altura = round(arte.height * largura / arte.width)
    arte.resize((largura, altura), Image.LANCZOS).save(DESTINO / "splash.png", optimize=True)
    print(f"Abertura gerada: {DESTINO / 'splash.png'}")


def principal() -> int:
    gerar_icone()
    gerar_splash()
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
