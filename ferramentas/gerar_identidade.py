"""Gera a identidade visual do MARKETRON: logo PNG, ícone ICO e vetor SVG.

Uso: python ferramentas/gerar_identidade.py
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "programa"))

from marketron import config  # noqa: E402

DESTINO = RAIZ / "programa" / "identidade_visual"

SVG = """<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512">
  <defs>
    <linearGradient id="fundo" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#2D6BFF"/>
      <stop offset="1" stop-color="#8B5CF6"/>
    </linearGradient>
    <linearGradient id="sinal" x1="0" y1="1" x2="1" y2="0">
      <stop offset="0" stop-color="#00E5FF"/>
      <stop offset="1" stop-color="#E8EEFF"/>
    </linearGradient>
  </defs>
  <rect width="512" height="512" rx="112" fill="url(#fundo)"/>
  <circle cx="392" cy="120" r="86" fill="#00E5FF" opacity="0.18"/>
  <path d="M116 356 V196 L256 300 L396 196 V356" fill="none" stroke="url(#sinal)"
        stroke-width="38" stroke-linejoin="round" stroke-linecap="round"/>
  <path d="M356 120 L432 132 L392 196 Z" fill="#00E5FF"/>
</svg>
"""


def desenhar(tamanho: int) -> Image.Image:
    imagem = Image.new("RGBA", (tamanho, tamanho), (0, 0, 0, 0))
    desenho = ImageDraw.Draw(imagem)
    raio = int(tamanho * 0.22)
    for y in range(tamanho):
        fator = y / max(tamanho - 1, 1)
        cor = (
            int(45 + (139 - 45) * fator),
            int(107 + (92 - 107) * fator),
            int(255 + (246 - 255) * fator),
            255,
        )
        desenho.line([(0, y), (tamanho, y)], fill=cor)
    mascara = Image.new("L", (tamanho, tamanho), 0)
    ImageDraw.Draw(mascara).rounded_rectangle([0, 0, tamanho - 1, tamanho - 1], radius=raio, fill=255)
    imagem.putalpha(mascara)

    desenho = ImageDraw.Draw(imagem)
    brilho = Image.new("RGBA", (tamanho, tamanho), (0, 0, 0, 0))
    ImageDraw.Draw(brilho).ellipse(
        [tamanho * 0.62, -tamanho * 0.1, tamanho * 1.1, tamanho * 0.42],
        fill=(0, 229, 255, 46),
    )
    imagem = Image.alpha_composite(imagem, brilho)
    desenho = ImageDraw.Draw(imagem)

    margem = tamanho * 0.22
    base = tamanho * 0.72
    pico = tamanho * 0.42
    espessura = max(4, int(tamanho * 0.075))
    pontos = [(margem, base), (margem, pico), (tamanho / 2, tamanho * 0.6), (tamanho - margem, pico), (tamanho - margem, base)]
    desenho.line(pontos, fill=(255, 255, 255, 235), width=espessura, joint="curve")
    desenho.polygon([
        (tamanho * 0.69, tamanho * 0.2),
        (tamanho * 0.85, tamanho * 0.24),
        (tamanho * 0.76, tamanho * 0.38),
    ], fill=(0, 229, 255, 255))
    return imagem


def principal() -> int:
    DESTINO.mkdir(parents=True, exist_ok=True)
    (DESTINO / "icone.svg").write_text(SVG, encoding="utf-8")
    logo = desenhar(512)
    logo.save(DESTINO / "logo.png", "PNG")
    logo.resize((256, 256), Image.LANCZOS).save(DESTINO / "logo_256.png", "PNG")
    logo.save(DESTINO / "marketron.ico", format="ICO",
              sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print(f"Identidade gerada em {DESTINO}")
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
