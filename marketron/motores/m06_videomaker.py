"""M06 — Videomaker: storyboard, quadros e montagem com FFmpeg.

O motor monta primeiro o storyboard (o que acontece em cada cena), desenha os
quadros com Pillow e, se o FFmpeg estiver instalado, junta tudo num vídeo
MP4. Sem FFmpeg, entrega os quadros e o roteiro prontos para montagem.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw

from .. import config
from ..core import db
from ..core.util import quebrar_texto, slug
from .base import Motor
from .m05_designer import _brilhos, _fonte, _gradiente, _marca

CENAS = [
    ("O problema do dia a dia", "Planilhas, retrabalho e tempo perdido."),
    ("A virada", "Um programa local resolve em segundos."),
    ("Como funciona", "Interface simples, dados só no seu computador."),
    ("Prova", "Feito no Brasil, documentado e atualizado no GitHub."),
    ("Chamada final", "Baixe, teste e conte o que faltou."),
]


def _achar_ffmpeg() -> str | None:
    caminho = shutil.which("ffmpeg")
    if caminho:
        return caminho
    for candidato in [
        r"C:\ffmpeg\bin\ffmpeg.exe",
        r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
        r"C:\Users\Douglas\ffmpeg\bin\ffmpeg.exe",
    ]:
        if Path(candidato).exists():
            return candidato
    return None


class Videomaker(Motor):
    identificador = "M06"
    nome = "Videomaker"
    responsabilidade = "Montagem de vídeos, transições, legendas e apresentações."
    categoria = "conteudo"

    def _quadro(self, produto: dict, titulo: str, texto: str, indice: int, pasta: Path) -> Path:
        largura, altura = 1280, 720
        imagem = _brilhos(_gradiente((largura, altura), config.PALETA["fundo"], config.PALETA["fundo_2"]),
                          indice * 11 + 3)
        desenho = ImageDraw.Draw(imagem)
        _marca(desenho, 60, 48, 56)
        desenho.text((130, 56), "MARKETRON", font=_fonte(26, True), fill=config.PALETA["ciano"])
        y = 220
        for linha in quebrar_texto(titulo, 24):
            desenho.text((70, y), linha, font=_fonte(54, True), fill=config.PALETA["texto"])
            y += 70
        for linha in quebrar_texto(texto, 46):
            desenho.text((70, y + 20), linha, font=_fonte(30), fill=config.PALETA["texto_fraco"])
            y += 46
        desenho.text((70, altura - 90), produto.get("nome", ""), font=_fonte(26),
                     fill=config.PALETA["violeta"])
        desenho.text((largura - 150, altura - 90), f"{indice:02d}/{len(CENAS):02d}",
                     font=_fonte(24), fill=config.PALETA["texto_fraco"])
        caminho = pasta / f"quadro_{indice:02d}.png"
        imagem.save(caminho, "PNG")
        return caminho

    def executar(self, contexto: dict | None = None) -> dict:
        produto_id = contexto.get("produto_id")
        produto = db.um("SELECT * FROM produtos WHERE id = ?", (produto_id,)) if produto_id else db.um(
            "SELECT * FROM produtos ORDER BY id LIMIT 1"
        )
        if produto is None:
            return {"resumo": "Cadastre um produto antes de montar o vídeo."}

        pasta = db.config.DIR_SAIDAS / "conteudos" / f"video_{produto['id']}_{slug(produto['nome'])}"
        pasta.mkdir(parents=True, exist_ok=True)
        quadros, storyboard = [], []
        for indice, (titulo, texto) in enumerate(CENAS, start=1):
            quadros.append(self._quadro(produto, titulo, texto, indice, pasta))
            storyboard.append({"cena": indice, "titulo": titulo, "texto": texto, "segundos": 4,
                               "narracao": texto})
        (pasta / "storyboard.json").write_text(
            json.dumps({"produto": produto["nome"], "cenas": storyboard}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        ffmpeg = _achar_ffmpeg()
        video = None
        if ffmpeg:
            lista = pasta / "lista.txt"
            lista.write_text(
                "".join(f"file '{q.name}'\nduration 4\n" for q in quadros) + f"file '{quadros[-1].name}'\n",
                encoding="utf-8",
            )
            destino = pasta / "video.mp4"
            comando = [
                ffmpeg, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                "-i", str(lista), "-vf", "scale=1280:720,format=yuv420p",
                "-r", "25", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(destino),
            ]
            try:
                subprocess.run(comando, check=True, timeout=180,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                video = str(destino) if destino.exists() else None
            except (subprocess.SubprocessError, OSError):
                video = None

        if video:
            resumo = f"Vídeo montado com {len(quadros)} cenas: {Path(video).name}."
        else:
            resumo = (f"{len(quadros)} quadros e roteiro prontos; FFmpeg não encontrado, "
                      "o vídeo fica para montagem manual.")
        return {"resumo": resumo, "quadros": [str(q) for q in quadros],
                "storyboard": str(pasta / "storyboard.json"), "video": video,
                "ffmpeg": bool(ffmpeg), "pasta": str(pasta)}
