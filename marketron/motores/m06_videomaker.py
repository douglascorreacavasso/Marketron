"""M06 — Videomaker: o anúncio em vídeo vertical, montado com FFmpeg.

O vídeo é uma sequência curta dos cartões do anúncio (produto, oferta,
chamada), no formato 9:16 das plataformas. Se o FFmpeg estiver instalado, sai
um MP4 pronto; sem ele, ficam os quadros e o roteiro para montar à mão.
"""
from __future__ import annotations

import shutil
import subprocess
import uuid
from pathlib import Path

from .. import config
from ..core import db
from ..core.util import slug
from .base import Motor
from .m05_designer import ESTILOS_ANUNCIO, montar_anuncio
from .audio_local import ESTILOS, criar_trilha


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
        contexto = contexto or {}
        estilo = contexto.get("trilha") or "sem"
        if estilo != "sem" and estilo not in ESTILOS:
            raise ValueError("Escolha uma trilha disponível.")
        produto_id = contexto.get("produto_id")
        produto = db.um("SELECT * FROM produtos WHERE id = ?", (produto_id,)) if produto_id else db.um(
            "SELECT * FROM produtos ORDER BY id LIMIT 1"
        )
        if produto is None:
            return {"resumo": "Escolha um produto antes de montar o vídeo."}

        from ..core.servidor import _lista

        produto["fotos_lista"] = _lista(produto.get("fotos"))
        estilo_anuncio = contexto.get("estilo_anuncio") or "neon"
        if estilo_anuncio not in ESTILOS_ANUNCIO:
            raise ValueError("Estilo de anúncio inválido.")
        produto["estilo_anuncio"] = estilo_anuncio
        produto["exibir_preco"] = contexto.get("exibir_preco", True) is not False
        pasta = (config.DIR_SAIDAS / "anuncios" / f"{slug(produto['nome'])}_{produto['id']}"
                 / f"video_{uuid.uuid4().hex}")
        pasta.mkdir(parents=True, exist_ok=False)
        semente = int(produto["id"] or 1) * 17 + 3

        roteiro = [
            ("O produto", "Cartão com nome e foto disponível."),
            ("Detalhes comerciais", "Cartão com dados de preço cadastrados."),
            ("A chamada", "Cartão com chamada para conhecer o produto."),
        ]
        quadros = []
        for indice in range(3):
            imagem = montar_anuncio(produto, "story", semente, indice)
            arquivo = pasta / f"video_quadro_{indice + 1:02d}.jpg"
            imagem.save(arquivo, "JPEG", quality=92, optimize=True)
            quadros.append(arquivo)

        trilha = criar_trilha(pasta / "trilha.wav", estilo) if estilo != "sem" else None
        ffmpeg = _achar_ffmpeg()
        video: str | None = None
        erro_render = "FFmpeg não encontrado."
        if ffmpeg:
            lista = pasta / "video_lista.txt"
            linhas = []
            for indice, quadro in enumerate(quadros):
                linhas.append(f"file '{quadro.name}'")
                linhas.append("duration 2" if indice < len(quadros) - 1 else "duration 2.4")
            linhas.append(f"file '{quadros[-1].name}'")
            lista.write_text("\n".join(linhas), encoding="utf-8")
            destino = pasta / "anuncio_vertical.mp4"
            parcial = pasta / "anuncio_parcial.mp4"
            comando = [ffmpeg, "-y", "-f", "concat", "-safe", "1", "-i", str(lista)]
            if trilha:
                comando += ["-i", str(trilha), "-map", "0:v:0", "-map", "1:a:0",
                            "-c:a", "aac", "-b:a", "128k", "-af", "apad", "-shortest"]
            comando += ["-vf", "scale=1080:1920,format=yuv420p", "-r", "30",
                        "-c:v", "libx264", "-movflags", "+faststart", str(parcial)]
            try:
                resultado = subprocess.run(comando, capture_output=True, timeout=180, check=False)
                if resultado.returncode == 0 and parcial.is_file() and parcial.stat().st_size > 0:
                    parcial.replace(destino)
                    video = str(destino)
                    erro_render = None
                else:
                    erro_render = f"FFmpeg não concluiu a renderização (código {resultado.returncode})."
            except (OSError, subprocess.SubprocessError) as erro:
                erro_render = f"Falha na renderização: {type(erro).__name__}."
            finally:
                parcial.unlink(missing_ok=True)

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
                       f"MP4 não produzido: {erro_render}")
        return {"resumo": resumo,
                "video": video,
                "erro_render": erro_render,
                "trilha": str(trilha) if trilha else None,
                "estilo_trilha": estilo,
                "audio_no_video": bool(video and trilha),
                "pecas": ([{"arquivo": video, "formato": "story", "nome_formato": "Vídeo vertical"}] if video else [])
                         + ([{"arquivo": str(trilha), "formato": "audio", "nome_formato": "Trilha instrumental"}] if trilha else []),
                "quadros": [str(quadro) for quadro in quadros],
                "roteiro": [{"cena": cena, "instrucao": texto} for cena, texto in roteiro],
                "pasta": str(pasta)}
