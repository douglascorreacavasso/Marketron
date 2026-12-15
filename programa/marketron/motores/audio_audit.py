"""Auditoria informativa do PCM final, antes da codificação AAC."""
from __future__ import annotations

import io
import math
import sys
import wave
from array import array


def auditar_audio(wav_bytes: bytes | None) -> dict:
    if wav_bytes is None:
        return {"estado": "sem_audio", "avisos": []}
    with wave.open(io.BytesIO(wav_bytes), "rb") as wav:
        taxa = wav.getframerate()
        n = wav.getnframes()
        if wav.getnchannels() != 1 or wav.getsampwidth() != 2 or taxa != 44100 or n <= 0:
            raise ValueError("Formato inesperado na mixagem final.")
        pcm = array("h")
        pcm.frombytes(wav.readframes(n))
    if len(pcm) != n:
        raise ValueError("Mixagem final incompleta.")
    if sys.byteorder != "little":
        pcm.byteswap()
    pico = max(map(abs, pcm))
    rms = math.sqrt(sum(x * x for x in pcm) / n)
    def dbfs(valor):
        return round(20 * math.log10(valor / 32768), 2) if valor else None
    # Blocos de 100 ms; silêncio aproximado quando RMS <= -60 dBFS.
    bloco = taxa // 10
    silenciosas = 0
    for i in range(0, n, bloco):
        trecho = pcm[i:i + bloco]
        if sum(x * x for x in trecho) <= len(trecho) * (32768 * .001) ** 2:
            silenciosas += len(trecho)
    silencio = round(100 * silenciosas / n, 1)
    atingiu_limite = sum(x in (-32768, 32767) for x in pcm)
    avisos = []
    if pico == 0:
        avisos.append("Faixa de áudio totalmente silenciosa; confira os volumes.")
    else:
        if rms < 32768 * 10 ** (-35 / 20):
            avisos.append("Nível médio baixo (RMS abaixo de -35 dBFS); revise o volume.")
        if pico >= 32768 * 10 ** (-1 / 20):
            avisos.append("Pico de amostra próximo do limite; confira a margem para AAC.")
        if silencio >= 80:
            avisos.append("Pelo menos 80% da faixa está abaixo do limiar de silêncio.")
    return {"estado": "revisar" if avisos else "ok", "avisos": avisos,
            "duracao": n / taxa, "amostras": n, "pico_dbfs": dbfs(pico),
            "rms_dbfs": dbfs(rms), "silencio_percentual": silencio,
            "amostras_no_limite": atingiu_limite}
