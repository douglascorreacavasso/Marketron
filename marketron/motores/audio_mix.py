"""Mixagem local de narração WAV e música, sem arquivos temporários."""
from __future__ import annotations

import base64
import binascii
import io
import math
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


def preparar_narracao(contexto: dict, duracao: float, inicio_voz: float) -> tuple[array | None, dict]:
    """Recorte não destrutivo; fim omitido significa fim do arquivo."""
    pcm = ler_narracao(contexto.get("narracao_wav"), 30)
    if pcm is None:
        return None, {"recorte_inicio_voz": 0, "recorte_fim_voz": None}
    inicio = contexto.get("recorte_inicio_voz", 0)
    fim = contexto.get("recorte_fim_voz")
    for valor in (inicio,) if fim is None else (inicio, fim):
        if (type(valor) not in (int, float) or not math.isfinite(valor)
                or not 0 <= valor <= 30 or abs(valor * 100 - round(valor * 100)) > 1e-6):
            raise ValueError("Recorte da voz inválido; use centésimos de segundo.")
    primeiro = round(inicio * TAXA)
    ultimo = len(pcm) if fim is None else round(fim * TAXA)
    if not 0 <= primeiro < ultimo <= len(pcm):
        raise ValueError("Escolha um trecho não vazio dentro da narração original.")
    if round(inicio_voz * TAXA) + ultimo - primeiro > round(duracao * TAXA):
        raise ValueError("O trecho da narração não cabe no vídeo.")
    trecho = pcm[primeiro:ultimo]
    # Suaviza somente bordas efetivamente cortadas.
    rampa = min(round(.005 * TAXA), len(trecho) // 2)
    for i in range(rampa):
        ganho = i / rampa
        if primeiro > 0:
            trecho[i] = round(trecho[i] * ganho)
        if ultimo < len(pcm):
            trecho[-1-i] = round(trecho[-1-i] * ganho)
    return trecho, {"recorte_inicio_voz": primeiro / TAXA, "recorte_fim_voz": ultimo / TAXA}


def ler_musica_importada(referencia, estilo: str, inicio: float = 0) -> array | None:
    """Importa WAV autorizado, sem caminhos externos; valida ponto de corte."""
    if estilo != "importada":
        return None
    if type(inicio) not in (int, float) or not math.isfinite(inicio) or inicio < 0 or inicio >= 60:
        raise ValueError("Início da música inválido.")
    pcm = ler_narracao(referencia, 60)
    if pcm is None:
        raise ValueError("Selecione a trilha musical WAV.")
    if round(inicio * TAXA) >= len(pcm):
        raise ValueError("O início da música está fora do arquivo.")
    return pcm[round(inicio * TAXA):]


def ajustar_musica(pcm: array, duracao: float, volume: int) -> array:
    """Recorta ou completa com silêncio, com rampas curtas contra estalos."""
    n = round(TAXA * duracao)
    ganho = validar_volume(volume) / 100
    trecho = min(n, len(pcm))
    rampa = max(1, min(round(.1 * TAXA), trecho // 2))
    saida = array("h", (round(pcm[i] * ganho *
        min(1, i / rampa, (trecho - 1 - i) / rampa))
        for i in range(trecho)))
    saida.extend(array("h", [0]) * (n - trecho))
    return saida


def opcoes_narracao(contexto: dict, duracao: float) -> dict:
    inicio = contexto.get("inicio_voz", 0)
    reducao = contexto.get("reducao_musica", 0)
    if (type(inicio) not in (int, float) or not math.isfinite(inicio)
            or not 0 <= inicio < duracao
            or abs(inicio * 10 - round(inicio * 10)) > 1e-6):
        raise ValueError("Início da voz inválido; use décimos de segundo dentro do vídeo.")
    if type(reducao) is not int or not 0 <= reducao <= 80:
        raise ValueError("Redução da música deve ser um inteiro de 0 a 80.")
    return {"inicio_voz": round(inicio * 10) / 10, "reducao_musica": reducao}


def misturar_pcm(musica: array, narracao: array, inicio_amostra: int,
                 ganho_voz: float, reducao: int) -> array:
    """Detector de pico em blocos de 10 ms; ataque 40 ms, retorno 250 ms."""
    n = len(musica)
    if inicio_amostra < 0 or inicio_amostra + len(narracao) > n:
        raise ValueError("A narração não cabe a partir do início escolhido.")
    if not reducao or ganho_voz == 0:
        return array("i", (m + (round(narracao[i-inicio_amostra] * ganho_voz)
                            if inicio_amostra <= i < inicio_amostra + len(narracao) else 0)
                           for i, m in enumerate(musica)))
    bloco = TAXA // 100
    ataque = 1 - math.exp(-1 / (TAXA * .04))
    retorno = 1 - math.exp(-1 / (TAXA * .25))
    alvo_reduzido = 1 - reducao / 100
    envelope = 1.0
    saida = array("i")
    for p in range(0, n, bloco):
        fim = min(n, p + bloco)
        a = max(0, p - inicio_amostra)
        b = min(len(narracao), fim - inicio_amostra)
        pico = max((abs(x) for x in narracao[a:b]), default=0) if b > a else 0
        alvo = alvo_reduzido if pico * ganho_voz >= 500 else 1.0
        coef = ataque if alvo < envelope else retorno
        for i in range(p, fim):
            envelope += (alvo - envelope) * coef
            k = i - inicio_amostra
            voz = round(narracao[k] * ganho_voz) if 0 <= k < len(narracao) else 0
            saida.append(round(musica[i] * envelope) + voz)
    return saida


def mixar_audio(estilo: str, duracao: float, volume_trilha: int = 100,
                narracao: array | None = None, volume_voz: int = 100,
                inicio_voz: float = 0, reducao_musica: int = 0,
                musica_importada: array | None = None) -> bytes | None:
    opcoes = opcoes_narracao({"inicio_voz": inicio_voz, "reducao_musica": reducao_musica}, duracao)
    inicio_amostra = round(opcoes["inicio_voz"] * TAXA)
    ganho = validar_volume(volume_voz) / 100
    validar_volume(volume_trilha)
    n = round(TAXA * duracao)
    if estilo == "importada":
        if musica_importada is None:
            raise ValueError("Selecione a trilha musical WAV.")
        musica = ajustar_musica(musica_importada, duracao, volume_trilha)
    elif narracao is None:
        return None if estilo == "sem" else trilha_em_memoria(estilo, duracao, volume_trilha)
    else:
        musica = _ler_pcm(trilha_em_memoria(estilo, duracao, volume_trilha), duracao) if estilo != "sem" else array("h", [0]) * n
    if narracao is not None and inicio_amostra + len(narracao) > n:
        raise ValueError("A narração deve caber na duração do vídeo.")
    mistura = misturar_pcm(musica, narracao, inicio_amostra, ganho, reducao_musica) if narracao is not None else musica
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
