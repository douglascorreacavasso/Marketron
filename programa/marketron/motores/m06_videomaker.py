"""M06 — Videomaker: o anúncio em vídeo vertical, montado com FFmpeg.

O vídeo é uma sequência curta dos cartões do anúncio (produto, oferta,
chamada), no formato 9:16 das plataformas. Se o FFmpeg estiver instalado, sai
um MP4 pronto; sem ele, ficam os quadros e o roteiro para montar à mão.
"""
from __future__ import annotations

import json
import math
import shutil
import subprocess
import uuid
from pathlib import Path

from .. import config
from ..core import db
from ..core.util import slug
from .base import Motor
from .m05_designer import aplicar_briefing, montar_anuncio
from .audio_local import ESTILOS, validar_volume
from .audio_mix import preparar_narracao, mixar_audio, opcoes_narracao, ler_musica_importada
from .audio_audit import auditar_audio

FORMATOS_VIDEO = {"story": "vertical", "horizontal": "horizontal"}
DURACOES_VIDEO = (6.4, 9, 15, 30)
MOVIMENTOS_VIDEO = ("estatico", "zoom", "fade")
TRANSICOES_VIDEO = ("corte", "escurecer", "clarear")
DURACOES_TRANSICAO = (0.2, 0.4, 0.6)
MEIA_TRANSICAO = 0.2
MIN_CENAS = 2
MAX_CENAS = 6


def opcoes_video(contexto: dict) -> dict:
    formato = contexto.get("formato_video", "story")
    duracao = contexto.get("duracao_video", 6.4)
    movimento = contexto.get("movimento_video", "estatico")
    if not isinstance(formato, str) or formato not in FORMATOS_VIDEO:
        raise ValueError("Formato de vídeo inválido.")
    if type(duracao) not in (int, float) or duracao not in DURACOES_VIDEO:
        raise ValueError("Duração de vídeo inválida.")
    if not isinstance(movimento, str) or movimento not in MOVIMENTOS_VIDEO:
        raise ValueError("Movimento de vídeo inválido.")
    opcoes = {"formato_video": formato, "duracao_video": float(duracao),
              "movimento_video": movimento}
    transicao = contexto.get("transicao_video", "corte")
    if not isinstance(transicao, str) or transicao not in TRANSICOES_VIDEO:
        raise ValueError("Transição de vídeo inválida.")
    tempo_transicao = contexto.get("duracao_transicao", 0.4)
    if type(tempo_transicao) not in (int, float) or tempo_transicao not in DURACOES_TRANSICAO:
        raise ValueError("Duração da transição inválida.")
    if "transicao_video" in contexto:
        opcoes["transicao_video"] = transicao
    if "duracao_transicao" in contexto:
        opcoes["duracao_transicao"] = float(tempo_transicao)
    if "volume_trilha" in contexto:
        opcoes["volume_trilha"] = validar_volume(contexto["volume_trilha"])
    if "cenas_video" in contexto:
        opcoes["cenas_video"] = roteiro_video(float(duracao), contexto["cenas_video"])
    return opcoes


def duracoes_cenas(duracao: float) -> tuple[float, float, float]:
    return (2., 2., 2.4) if duracao == 6.4 else (duracao / 3,) * 3


def roteiro_video(duracao: float, cenas=None) -> list[dict]:
    """Duas a seis cenas em décimos de segundo, com CTA opcional e total validado."""
    if cenas is None:
        cenas = [{"duracao": segundos, "cta": ""} for segundos in duracoes_cenas(duracao)]
    if not isinstance(cenas, list) or not MIN_CENAS <= len(cenas) <= MAX_CENAS:
        raise ValueError("O roteiro deve conter de duas a seis cenas.")
    roteiro = []
    total = 0
    for indice, cena in enumerate(cenas, 1):
        if not isinstance(cena, dict):
            raise ValueError(f"Cena {indice} inválida.")
        segundos = cena.get("duracao")
        if (type(segundos) not in (int, float) or not math.isfinite(segundos)
                or not 1 <= segundos <= 29
                or abs(segundos * 10 - round(segundos * 10)) > 1e-6):
            raise ValueError(f"Cena {indice}: duração de 1 a 29 s, em passos de 0,1 s.")
        cta = cena.get("cta", "")
        if not isinstance(cta, str) or len(cta) > 60:
            raise ValueError(f"Cena {indice}: chamada de até 60 caracteres.")
        decimos = round(segundos * 10)
        total += decimos
        foto = cena.get("foto", "")
        if not isinstance(foto, str) or len(foto) > 512:
            raise ValueError(f"Cena {indice}: referência de foto inválida.")
        roteiro.append({"duracao": decimos / 10, "cta": " ".join(cta.split()), "foto": foto})
    if total != round(duracao * 10):
        raise ValueError("A soma das cenas deve coincidir com a duração total do vídeo.")
    return roteiro


def preparar_cena(produto: dict, cena: dict) -> dict:
    """Uma foto explícita deve pertencer ao produto; nunca aceitar caminho livre."""
    dados = dict(produto)
    if cena.get("cta"):
        dados["cta"] = cena["cta"]
    foto = cena.get("foto", "")
    if foto:
        if foto not in (produto.get("fotos_lista") or []):
            raise ValueError("Foto selecionada não pertence mais ao produto. Revise o roteiro.")
        dados["fotos_lista"] = [foto]
        dados["foto_obrigatoria"] = True
    return dados


def filtro_video(largura: int, altura: int, duracao: float, movimento: str) -> str:
    if movimento == "zoom":
        # Oscilação central de 0 a 2,5%; mantém as margens de composição.
        return (f"fps=30,zoompan=z='1+0.025*(1-cos(2*PI*on/90))/2':"
                f"x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s={largura}x{altura}:fps=30,"
                "format=yuv420p")
    filtro = f"scale={largura}:{altura},fps=30"
    if movimento == "fade":
        filtro += f",fade=t=in:st=0:d=0.35,fade=t=out:st={duracao - .35:.3f}:d=0.35"
    return filtro + ",format=yuv420p"


def filtro_transicoes(duracoes: list[float], transicao: str, tempo: float = 0.4) -> str:
    """Transições por cor dentro dos tempos existentes, sem sobrepor cenas."""
    if transicao not in TRANSICOES_VIDEO:
        raise ValueError("Transição de vídeo inválida.")
    if type(tempo) not in (int, float) or tempo not in DURACOES_TRANSICAO:
        raise ValueError("Duração da transição inválida.")
    if transicao == "corte":
        return ""
    meia = tempo / 2
    cor = "white" if transicao == "clarear" else "black"
    filtros = []
    limite = 0.0
    for segundos in duracoes[:-1]:
        limite += segundos
        antes, depois = limite - meia, limite + meia
        filtros.append(f"fade=t=out:st={antes:.3f}:d={meia:g}:color={cor}:"
                       f"enable='between(t,{antes:.3f},{limite:.3f})'")
        filtros.append(f"fade=t=in:st={limite:.3f}:d={meia:g}:color={cor}:"
                       f"enable='between(t,{limite:.3f},{depois:.3f})'")
    return "," + ",".join(filtros) if filtros else ""


def _achar_ffmpeg() -> str | None:
    caminho = shutil.which("ffmpeg")
    if caminho:
        return caminho
    for candidato in [
        r"C:\ffmpeg\bin\ffmpeg.exe",
        r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
        r"C:\ProgramData\chocolatey\bin\ffmpeg.exe",
    ]:
        if Path(candidato).exists():
            return candidato
    return None


class Videomaker(Motor):
    identificador = "M06"
    nome = "Videomaker"
    responsabilidade = "Monta vídeos verticais ou horizontais com duração e movimento configuráveis."
    categoria = "conteudo"

    def executar(self, contexto: dict | None = None) -> dict:
        contexto = contexto or {}
        opcoes = opcoes_video(contexto)
        formato = opcoes["formato_video"]
        duracao = opcoes["duracao_video"]
        movimento = opcoes["movimento_video"]
        transicao = opcoes.get("transicao_video", "corte")
        tempo_transicao = opcoes.get("duracao_transicao", 0.4)
        orientacao = FORMATOS_VIDEO[formato]
        dimensoes = config.FORMATOS_ANUNCIO[formato]
        largura, altura = dimensoes["largura"], dimensoes["altura"]
        cenas = opcoes.get("cenas_video") or roteiro_video(duracao)
        duracoes = [cena["duracao"] for cena in cenas]
        estilo = contexto.get("trilha") or "sem"
        volume = opcoes.get("volume_trilha", 100)
        if not isinstance(estilo, str) or (estilo not in ("sem", "importada") and estilo not in ESTILOS):
            raise ValueError("Escolha uma trilha disponível.")
        volume_voz = validar_volume(contexto.get("volume_voz", 100))
        voz_opcoes = opcoes_narracao(contexto, duracao)
        narracao, recorte_voz = preparar_narracao(contexto, duracao, voz_opcoes["inicio_voz"])
        inicio_musica = contexto.get("inicio_musica", 0)
        musica = ler_musica_importada(contexto.get("musica_wav"), estilo, inicio_musica)
        audio = mixar_audio(estilo, duracao, volume, narracao, volume_voz,
                            musica_importada=musica, **voz_opcoes)
        auditoria_audio = auditar_audio(audio)
        produto_id = contexto.get("produto_id")
        produto = db.um("SELECT * FROM produtos WHERE id = ?", (produto_id,)) if produto_id else db.um(
            "SELECT * FROM produtos ORDER BY id LIMIT 1"
        )
        if produto is None:
            return {"resumo": "Escolha um produto antes de montar o vídeo."}

        from ..core.servidor import _lista

        produto["fotos_lista"] = _lista(produto.get("fotos"))
        produto = aplicar_briefing(produto, contexto)
        produtos_cenas = [preparar_cena(produto, cena) for cena in cenas]
        pasta = (config.DIR_SAIDAS / "anuncios" / f"{slug(produto['nome'])}_{produto['id']}"
                 / f"video_{uuid.uuid4().hex}")
        pasta.mkdir(parents=True, exist_ok=False)
        semente = int(produto["id"] or 1) * 17 + 3

        quadros = []
        metadados = []
        inicio_decimos = 0
        for indice, cena in enumerate(cenas):
            # O briefing comercial permanece intacto; a chamada vale apenas para esta cena.
            dados_cena = produtos_cenas[indice]
            imagem = montar_anuncio(dados_cena, formato, semente, indice)
            arquivo = pasta / f"video_quadro_{indice + 1:02d}.jpg"
            auditoria = imagem.info.get("auditoria_visual")
            try:
                imagem.save(arquivo, "JPEG", quality=92, optimize=True)
            finally:
                imagem.close()
            quadros.append(arquivo)
            metadados.append({"cena": f"Cena {indice + 1}",
                              "instrucao": "Cartão de anúncio com dados e fotos disponíveis do produto.",
                              "inicio": inicio_decimos / 10, "duracao": cena["duracao"],
                              "cta": dados_cena.get("cta") or "",
                              "foto_selecionada": cena["foto"] or None,
                              "arquivo": arquivo.name, "auditoria_visual": auditoria})
            inicio_decimos += round(cena["duracao"] * 10)
        arquivo_roteiro = pasta / "roteiro.json"
        arquivo_roteiro.write_text(json.dumps({
            "versao": 1, "formato": formato, "duracao": duracao,
            "movimento": movimento, "transicao": transicao,
            "duracao_transicao": tempo_transicao if transicao != "corte" else 0,
            "trilha": estilo, "volume_trilha": volume if estilo != "sem" else 0,
            "inicio_musica": inicio_musica if estilo == "importada" else 0,
            "narracao": narracao is not None, "volume_voz": volume_voz if narracao is not None else 0,
            **voz_opcoes, **recorte_voz,
            "auditoria_audio": auditoria_audio,
            "cenas": metadados,
        }, ensure_ascii=False, indent=2), encoding="utf-8")

        trilha = pasta / "trilha.wav" if audio is not None else None
        if trilha is not None:
            trilha.write_bytes(audio)
        ffmpeg = _achar_ffmpeg()
        video: str | None = None
        erro_render = "FFmpeg não encontrado."
        if ffmpeg:
            lista = pasta / "video_lista.txt"
            linhas = []
            for indice, quadro in enumerate(quadros):
                linhas.append(f"file '{quadro.name}'")
                linhas.append(f"duration {duracoes[indice]:.6f}")
            linhas.append(f"file '{quadros[-1].name}'")
            lista.write_text("\n".join(linhas), encoding="utf-8")
            destino = pasta / f"anuncio_{orientacao}.mp4"
            parcial = pasta / "anuncio_parcial.mp4"
            comando = [ffmpeg, "-y", "-f", "concat", "-safe", "1", "-i", str(lista)]
            if trilha:
                comando += ["-i", str(trilha), "-map", "0:v:0", "-map", "1:a:0",
                            "-c:a", "aac", "-b:a", "128k", "-af", "apad", "-shortest"]
            filtro = filtro_video(largura, altura, duracao, movimento) + filtro_transicoes(duracoes, transicao, tempo_transicao)
            comando += ["-vf", filtro,
                        "-t", str(duracao), "-r", "30", "-c:v", "libx264",
                        "-preset", "veryfast", "-movflags", "+faststart", str(parcial)]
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
            canais = contexto.get("canais") or []
            if isinstance(canais, str):
                canais = [canais]
            canal = next((c for c in canais if c in config.CANAIS),
                         "YouTube" if formato == "horizontal" else "TikTok")
            conteudo_id = db.inserir(
                "INSERT INTO conteudos (campanha_id, produto_id, tipo, formato, titulo, corpo, canal, arquivo,"
                " status, criado_em) VALUES (?, ?, 'video', ?, ?, ?, ?, ?, 'rascunho', ?)",
                (contexto.get("campanha_id"), produto["id"], formato, f"Vídeo {orientacao} — {produto['nome']}",
                 f"Sequência de {len(cenas)} cartões com dados do produto e chamada.",
                 canal, video, db.agora()),
            )
        resumo = (f"Vídeo {orientacao} de {produto['nome']} montado com FFmpeg." if video
                  else f"{len(quadros)} quadros do vídeo de {produto['nome']} prontos; "
                       f"MP4 não produzido: {erro_render}")
        return {"resumo": resumo,
                "video": video,
                "erro_render": erro_render,
                "trilha": str(trilha) if trilha else None,
                "estilo_trilha": estilo,
                "audio_no_video": bool(video and trilha),
                "auditoria_audio": auditoria_audio,
                "volume_trilha": volume if estilo != "sem" else 0,
                "narracao": narracao is not None,
                "volume_voz": volume_voz if narracao is not None else 0,
                **voz_opcoes, **recorte_voz,
                "opcoes_video": opcoes,
                "pecas": ([{"arquivo": video, "formato": formato, "nome_formato": f"Vídeo {orientacao}",
                            "largura": largura, "altura": altura, "duracao": duracao,
                            "conteudo_id": conteudo_id}] if video else
                          [{"arquivo": str(q), "formato": formato, "nome_formato": f"Storyboard — cena {i + 1} ({duracoes[i]:g} s)",
                            "largura": largura, "altura": altura, "auditoria_visual": metadados[i]["auditoria_visual"]} for i, q in enumerate(quadros)])
                         + ([{"arquivo": str(trilha), "formato": "audio", "nome_formato": "Áudio mixado" if narracao is not None else "Trilha instrumental"}] if trilha else []),
                "quadros": [str(quadro) for quadro in quadros],
                "roteiro": metadados,
                "arquivo_roteiro": str(arquivo_roteiro),
                "pasta": str(pasta)}
