"""M06 — Videomaker: o anúncio em vídeo vertical, montado com FFmpeg.

O vídeo é uma sequência curta dos cartões do anúncio (produto, oferta,
chamada), no formato 9:16 das plataformas. Se o FFmpeg estiver instalado, sai
um MP4 pronto; sem ele, ficam os quadros e o roteiro para montar à mão.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from .. import config
from ..core import db
from ..core.util import slug
from .base import Motor
from .m05_designer import montar_anuncio


def _achar_ffmpeg() -> str | None:
    caminho = shutil.which("ffmpeg")
    if caminho:
        return caminho
    for candidato in [
        r"C:\ffmpeg\bin\ffmpeg.exe",
        r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
        r"C:\Users\Douglas\ffmpeg\bin\ffmpeg.exe",
        r"C:\ProgramData\chocolatey\bin\ffmpeg.exe",
    ]:
        if Path(candidato).exists():
            return candidato
    return None


class Videomaker(Motor):
    identificador = "M06"
    nome = "Videomaker"
    responsabilidade = "Monta o anúncio em vídeo vertical com os cartões e o FFmpeg."
    categoria = "conteudo"

    def executar(self, contexto: dict | None = None) -> dict:
        produto_id = contexto.get("produto_id")
        produto = db.um("SELECT * FROM produtos WHERE id = ?", (produto_id,)) if produto_id else db.um(
            "SELECT * FROM produtos ORDER BY id LIMIT 1"
        )
        if produto is None:
            return {"resumo": "Escolha um produto antes de montar o vídeo."}

        from ..core.servidor import _lista

        produto["fotos_lista"] = _lista(produto.get("fotos"))
        pasta = config.DIR_SAIDAS / "anuncios" / f"{slug(produto['nome'])}_{produto['id']}"
        pasta.mkdir(parents=True, exist_ok=True)
        semente = int(produto["id"] or 1) * 17 + 3

        roteiro = [
            ("O produto", "Mostre o produto girando ou em uso."),
            ("O detalhe", "Aproxime o que resolve o problema do cliente."),
            ("A oferta", "Preço, condição e frete na tela."),
            ("A chamada", "Diga onde comprar e o que fazer agora."),
        ]
        quadros = []
        for indice in range(3):
            imagem = montar_anuncio(produto, "story", semente, indice)
            arquivo = pasta / f"video_quadro_{indice + 1:02d}.jpg"
            imagem.save(arquivo, "JPEG", quality=92, optimize=True)
            quadros.append(arquivo)

        ffmpeg = _achar_ffmpeg()
        video: str | None = None
        if ffmpeg:
            lista = pasta / "video_lista.txt"
            linhas = []
            for indice, quadro in enumerate(quadros):
                linhas.append(f"file '{quadro.as_posix()}'")
                linhas.append("duration 2" if indice < len(quadros) - 1 else "duration 2.4")
            linhas.append(f"file '{quadros[-1].as_posix()}'")
            lista.write_text("\n".join(linhas), encoding="utf-8")
            destino = pasta / "anuncio_vertical.mp4"
            comando = [ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(lista),
                       "-vf", "scale=1080:1920,format=yuv420p", "-r", "30",
                       "-movflags", "+faststart", str(destino)]
            try:
                subprocess.run(comando, capture_output=True, timeout=180, check=False)
                if destino.exists() and destino.stat().st_size > 20000:
                    video = str(destino)
            except (OSError, subprocess.SubprocessError):
                video = None

        if video:
            db.inserir(
                "INSERT INTO conteudos (produto_id, tipo, formato, titulo, corpo, canal, arquivo,"
                " status, criado_em) VALUES (?, 'video', 'story', ?, ?, 'TikTok', ?, 'rascunho', ?)",
                (produto["id"], f"Vídeo — {produto['nome']}",
                 "Sequência de 3 cartões com o produto, a oferta e a chamada.",
                 video, db.agora()),
            )
        resumo = (f"Vídeo vertical de {produto['nome']} montado com FFmpeg." if video
                  else f"{len(quadros)} quadros do vídeo de {produto['nome']} prontos; "
                       "instale o FFmpeg para juntar em MP4.")
        return {"resumo": resumo,
                "video": video,
                "quadros": [str(quadro) for quadro in quadros],
                "roteiro": [{"cena": cena, "instrucao": texto} for cena, texto in roteiro],
                "pasta": str(pasta)}
