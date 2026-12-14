"""Trilhas instrumentais locais, sintetizadas por osciladores e regras."""
from __future__ import annotations

import io
import math
import wave
from array import array
from pathlib import Path
import sys

ESTILOS = {"suave": (80, (60, 64, 67, 72, 69, 67, 64, 62)),
           "dinamica": (120, (60, 67, 72, 64, 65, 69, 72, 67))}
TAXA = 44100


def _escrever_trilha(destino, estilo: str, duracao: float) -> None:
    """PCM mono de 16 bits, sem amostras externas, modelos ou rede."""
    if estilo not in ESTILOS:
        raise ValueError("Estilo de trilha inválido.")
    if not math.isfinite(duracao) or not 0.5 <= duracao <= 60:
        raise ValueError("Duração fora do intervalo de 0,5 a 60 segundos.")
    bpm, notas = ESTILOS[estilo]
    passo = 60 / bpm / 2
    quantidade = round(TAXA * duracao)
    pcm = array("h")
    for i in range(quantidade):
        t = i / TAXA
        indice = int(t / passo)
        local = t - indice * passo
        freq = 440 * 2 ** ((notas[indice % len(notas)] - 69) / 12)
        envelope = min(1, local / 0.015, max(0, (passo - local) / 0.06))
        fade = max(0, min(1, t / 0.15, (duracao - t) / 0.3))
        melodia = math.sin(2 * math.pi * freq * local) + 0.18 * math.sin(4 * math.pi * freq * local)
        baixo = math.sin(2 * math.pi * 130.8128 * t) * 0.25
        pulso = 0.25 * math.sin(2 * math.pi * 65 * local) * math.exp(-local * 20) if estilo == "dinamica" else 0
        pcm.append(round(32767 * 0.19 * fade * (envelope * (melodia + pulso) + baixo)))
    if sys.byteorder != "little":
        pcm.byteswap()
    with wave.open(destino, "wb") as saida:
        saida.setnchannels(1)
        saida.setsampwidth(2)
        saida.setframerate(TAXA)
        saida.writeframes(pcm.tobytes())


def criar_trilha(destino: Path, estilo: str, duracao: float = 6.4) -> Path:
    _escrever_trilha(str(destino), estilo, duracao)
    return destino


def trilha_em_memoria(estilo: str, duracao: float = 6.4) -> bytes:
    """WAV idêntico à exportação, sem criar arquivos temporários."""
    with io.BytesIO() as buffer:
        _escrever_trilha(buffer, estilo, duracao)
        return buffer.getvalue()
