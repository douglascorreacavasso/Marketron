"""Configuração central do MARKETRON.

Tudo que é caminho, paleta, canal ou limite do programa nasce aqui, para que
os 22 motores e a interface trabalhem com a mesma fonte de verdade.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NOME = "Marketron"
APP_SLOGAN = "Sua marca em movimento"
APP_DESCRICAO = "Estúdio de marketing automatizado por múltiplos motores"
VERSAO = "1.1.0"
APP_ID_WINDOWS = "DouglasCorrea.Marketron.1"

# Quando empacotado (PyInstaller), os recursos ficam na pasta temporária do
# executável, mas os dados e as saídas precisam morar ao lado do .exe.
EMPACOTADO = bool(getattr(sys, "frozen", False))
if EMPACOTADO:
    RAIZ = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    BASE_EXECUTAVEL = Path(sys.executable).resolve().parent
else:
    RAIZ = Path(__file__).resolve().parent.parent
    BASE_EXECUTAVEL = RAIZ

DIR_DADOS = Path(os.environ.get("MARKETRON_DADOS") or (BASE_EXECUTAVEL / "dados"))
DIR_SAIDAS = Path(os.environ.get("MARKETRON_SAIDAS") or (BASE_EXECUTAVEL / "saidas"))
DIR_BIBLIOTECA = RAIZ / "biblioteca"
DIR_IDENTIDADE = RAIZ / "identidade_visual"
DIR_INTERFACE = RAIZ / "marketron" / "interface"
BANCO = DIR_DADOS / "marketron.db"

PALETA = {
    "fundo": "#070B1E",
    "fundo_2": "#0C1330",
    "cartao": "#111A3D",
    "borda": "#22306A",
    "azul": "#2D6BFF",
    "ciano": "#00E5FF",
    "violeta": "#8B5CF6",
    "texto": "#E8EEFF",
    "texto_fraco": "#9AA8D0",
    "sucesso": "#2BD68B",
    "alerta": "#FFC44D",
    "erro": "#FF5C7A",
}

CANAIS = [
    "Instagram",
    "Facebook",
    "TikTok",
    "YouTube",
    "LinkedIn",
    "Pinterest",
    "Telegram",
    "WhatsApp Business",
    "Google",
    "GitHub",
    "E-mail",
    "Site próprio",
]

# Limites usados pelos motores e pela proteção de custos.
MODO_GRATUITO = True          # publicidade paga desativada por padrão
INTERVALO_MIN_ENTRE_POSTS = 6  # horas, por canal
LIMITE_DIARIO_POR_CANAL = 2
ORCAMENTO_MENSAL_PADRAO = 0.0
TAXA_CLIQUE_PADRAO = 0.50
TAXA_CONVERSAO_PADRAO = 0.03
MINIMO_AMOSTRA_AB = 100

NIVEIS_AUTOMACAO = {
    1: "Manual",
    2: "Semiautomático",
    3: "Automático",
    4: "Autônomo avançado",
}

REPOS_GITHUB = ["douglascorreacavasso"]

FONTES_CANDIDATAS_NEGRITO = [
    ("C:/Windows/Fonts/segoeuib.ttf", None),
    ("C:/Windows/Fonts/arialbd.ttf", None),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", None),
    ("/System/Library/Fonts/Supplemental/Arial Bold.ttf", None),
]
FONTES_CANDIDATAS_NORMAL = [
    ("C:/Windows/Fonts/segoeui.ttf", None),
    ("C:/Windows/Fonts/arial.ttf", None),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", None),
    ("/System/Library/Fonts/Supplemental/Arial.ttf", None),
]


def caminho_fonte(negrito: bool = False) -> str | None:
    """Devolve o caminho da primeira fonte disponível no sistema."""
    lista = FONTES_CANDIDATAS_NEGRITO if negrito else FONTES_CANDIDATAS_NORMAL
    for caminho, _ in lista:
        if Path(caminho).exists():
            return caminho
    return None


def caminho_icone() -> str | None:
    """Ícone do programa (ICO no Windows, PNG nos demais)."""
    nomes = ["marketron.ico", "logo.png"]
    for nome in nomes:
        candidato = DIR_IDENTIDADE / nome
        if candidato.exists():
            return str(candidato)
    return None


def garantir_pastas() -> None:
    for pasta in (DIR_DADOS, DIR_SAIDAS, DIR_SAIDAS / "conteudos",
                  DIR_SAIDAS / "publicacoes", DIR_SAIDAS / "relatorios",
                  DIR_SAIDAS / "vitrine"):
        pasta.mkdir(parents=True, exist_ok=True)


def plataforma() -> str:
    if sys.platform.startswith("win"):
        return "windows"
    if sys.platform == "darwin":
        return "macos"
    return "linux"
