"""Mixagem local de narração WAV e música, sem arquivos temporários."""
from __future__ import annotations

import base64
import binascii
import io
import sys
import wave
from array import array

from .audio_local import TAXA, trilha_em_memoria, validar_volume

MAX_WAV = 6 * 1024 * 1024


def _ler_pcm(bruto: bytes, duracao: float) -> array:
    if len(bruto) > MAX_WAV:
        raise ValueError("WAV excede 6 MiB.")
    try:
        with wave.open(io.BytesIO(bruto), "rb") as wav:
            canais = wav.getnchannels()
            n = wav.getnframes()
            if canais not in (1, 2) or wav.getsampwidth() != 2 or wav.getframerate() != TAXA:
                raise ValueError("Use WAV PCM de 16 bits, 44.100 Hz, mono ou estéreo.")
            if not 0 < n <= round(TAXA * duracao):
                raise ValueError("A narração deve caber na duração do vídeo.")
            dados = wav.readframes(n)
            if len(dados) != n * canais * 2:
                raise ValueError("WAV incompleto.")
    except (wave.Error, EOFError, OSError) as erro:
        raise ValueError("Arquivo WAV inválido.") from erro
    pcm = array("h")
    pcm.frombytes(dados)
    if sys.byteorder != "little":
        pcm.byteswap()
    if canais == 2:
        pcm = array("h", (round((pcm[i] + pcm[i + 1]) / 2) for i in range(0, len(pcm), 2)))
    return pcm


def ler_narracao(referencia, duracao: float) -> array | None:
    if referencia is None or referencia == "":
        return None
    prefixo = "data:audio/wav;base64,"
    if not isinstance(referencia, str) or not referencia.startswith(prefixo) or len(referencia) > len(prefixo) + 4 * ((MAX_WAV + 2) // 3):
        raise ValueError("Selecione uma narração WAV de até 6 MiB.")
    try:
        bruto = base64.b64decode(referencia[len(prefixo):], validate=True)
    except (ValueError, binascii.Error) as erro:
        raise ValueError("Narração inválida.") from erro
    return _ler_pcm(bruto, duracao)


def mixar_audio(estilo: str, duracao: float, volume_trilha: int = 100,
                narracao: array | None = None, volume_voz: int = 100) -> bytes | None:
    ganho = validar_volume(volume_voz) / 100
    validar_volume(volume_trilha)
    if narracao is None:
        return None if estilo == "sem" else trilha_em_memoria(estilo, duracao, volume_trilha)
    n = round(TAXA * duracao)
    if len(narracao) > n:
        raise ValueError("A narração deve caber na duração do vídeo.")
    musica = _ler_pcm(trilha_em_memoria(estilo, duracao, volume_trilha), duracao) if estilo != "sem" else array("h", [0]) * n
    mistura = array("i", (musica[i] + (round(narracao[i] * ganho) if i < len(narracao) else 0) for i in range(n)))
    pico = max((abs(v) for v in mistura), default=0)
    escala = min(1, 32767 / pico) if pico else 1
    pcm = array("h", (round(v * escala) for v in mistura))
    if sys.byteorder != "little":
        pcm.byteswap()
    with io.BytesIO() as buffer:
        with wave.open(buffer, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(TAXA)
            wav.writeframes(pcm.tobytes())
        return buffer.getvalue()
