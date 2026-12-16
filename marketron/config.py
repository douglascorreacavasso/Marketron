"""Configuração central do MARKETRON.

Tudo que é caminho, paleta, canal, formato ou limite do programa nasce aqui,
para que os motores e a interface trabalhem com a mesma fonte de verdade.

O Marketron é o auxiliar de marketing do Assistente de Vendas: ele não é dono
do catálogo (quem cadastra produto é o Assistente de Vendas), ele pega o
produto, monta o anúncio nos formatos de cada plataforma, deixa o material
pronto e acompanha o que foi publicado.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NOME = "Marketron"
APP_SLOGAN = "Sua marca em movimento"
APP_DESCRICAO = "Marketing automatizado por múltiplos motores"
APP_PAPEL = "Auxiliar de marketing do Assistente de Vendas"
VERSAO = "1.2.0"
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
DIR_FOTOS = DIR_DADOS / "fotos"
BANCO = DIR_DADOS / "marketron.db"

PALETA = {
    "fundo": "#05060F",
    "fundo_2": "#0A1030",
    "cartao": "#0E1738",
    "borda": "#1F2A5C",
    "azul": "#1F6BFF",
    "ciano": "#22E5FF",
    "violeta": "#8B5CF6",
    "magenta": "#FF2FD0",
    "texto": "#E9F2FF",
    "texto_fraco": "#93A3CC",
    "sucesso": "#2BD68B",
    "alerta": "#FFC44D",
    "erro": "#FF5C7A",
}

# Canais em que um anúncio de produto realmente é publicado.
CANAIS = [
    "Instagram",
    "Facebook",
    "TikTok",
    "Kwai",
    "YouTube",
    "Shopee",
    "Mercado Livre",
    "Pinterest",
    "Telegram",
    "WhatsApp Business",
    "Google",
    "E-mail",
    "Site próprio",
]

# Formatos de anúncio: o mesmo produto sai em cada tamanho que a plataforma pede.
FORMATOS_ANUNCIO = {
    "feed": {"nome": "Feed quadrado", "largura": 1080, "altura": 1080,
             "plataformas": "Instagram, Facebook", "uso": "Post no feed e no catálogo."},
    "carrossel": {"nome": "Carrossel", "largura": 1080, "altura": 1350,
                  "plataformas": "Instagram", "uso": "Cartões de carrossel com foto e oferta."},
    "story": {"nome": "Story, Reels e Kwai", "largura": 1080, "altura": 1920,
              "plataformas": "Instagram, TikTok, Kwai, YouTube Shorts", "uso": "Tela cheia na vertical."},
    "horizontal": {"nome": "Vídeo horizontal", "largura": 1920, "altura": 1080,
                   "plataformas": "YouTube", "uso": "Capa e quadro de vídeo."},
    "banner": {"nome": "Banner web", "largura": 1200, "altura": 628,
               "plataformas": "Google, site próprio", "uso": "Faixa de site e anúncio de busca."},
    "loja": {"nome": "Foto de loja", "largura": 1200, "altura": 1200,
             "plataformas": "Shopee, Mercado Livre", "uso": "Primeira foto do anúncio na loja."},
}

# Cada programa da família tem o seu papel. O Marketron só cuida do marketing.
PECAS = [
    {
        "chave": "VA",
        "nome": "Assistente de Vendas",
        "papel": "Cadastra os produtos, mantém a base, estoque, clientes e liga aos sites.",
        "candidatos": [
            r"C:/Users/Douglas/Documents/GitHub/VA -  Vendedor Assistente",
            r"E:/PROJETOS/VA -  Vendedor Assistente",
        ],
        "banco": "va.sqlite",
    },
    {
        "chave": "CMP",
        "nome": "Conexões Multiplataformas",
        "papel": "Publica e lê nas plataformas: YouTube, Instagram, TikTok e as demais.",
        "candidatos": [
            r"C:/Users/Douglas/Documents/GitHub/CMP---Conexao-multi-plataformas",
            r"E:/PROJETOS/CMP  - Conexao multi plataformas",
        ],
    },
    {
        "chave": "CCS",
        "nome": "Cria Chat Studio",
        "papel": "Monta os chats de autoatendimento que respondem os clientes das plataformas.",
        "candidatos": [
            r"C:/Users/Douglas/Documents/GitHub/CCS - CRIA CHAT STUDIO · V12.3",
        ],
    },
    {
        "chave": "MRC",
        "nome": "Padrões de busca",
        "papel": "Procura padrões nas buscas das pessoas dentro das plataformas.",
        "candidatos": [
            r"C:/Users/Douglas/Documents/GitHub/MRC",
            r"C:/Users/Douglas/Downloads/ARCH-NEURAL 3D-MNLS v3/MRC-publicacao",
        ],
    },
    {
        "chave": "OCROTA",
        "nome": "Ocrota",
        "papel": "Mostra como as publicações ficaram e compara com as dos concorrentes.",
        "candidatos": [
            r"C:/Users/Douglas/Documents/GitHub/OCROTA",
            r"E:/PROJETOS/OCROTA",
        ],
    },
    {
        "chave": "IMAGINE",
        "nome": "Imagine",
        "papel": "Cria as imagens dos anúncios.",
        "candidatos": [
            r"E:/PROJETOS/IMAGINE – criar imagens",
            r"C:/Users/Douglas/Documents/GitHub/IMAGINE",
        ],
    },
    {
        "chave": "VIDA",
        "nome": "VID&A",
        "papel": "Cria os vídeos dos anúncios.",
        "candidatos": [
            r"E:/PROJETOS/VID&A – criar  vídeos",
            r"C:/Users/Douglas/Documents/GitHub/VID&A – criar  vídeos",
        ],
    },
    {
        "chave": "ORFEU",
        "nome": "Orfeu",
        "papel": "Produção sonora opcional; capacidade e política de IA devem ser verificadas.",
        "candidatos": [r"C:/Users/Douglas/Documents/GitHub/ORFEU", r"E:/PROJETOS/ORFEU"],
    },
    {
        "chave": "FOTON",
        "nome": "FOTON Studio",
        "papel": "Edição, efeitos fotográficos e receitas; integração ainda não homologada.",
        "candidatos": [r"C:/Users/Douglas/Documents/GitHub/FOTON-Studio-Est-dio-de-Efeitos-e-Mimetismo-Fotogr-fico", r"E:/PROJETOS/FOTON-Studio-Est-dio-de-Efeitos-e-Mimetismo-Fotogr-fico"],
    },
    {
        "chave": "PESQUISADOR_MARKETING",
        "nome": "Pesquisador de Marketing",
        "papel": "Especialista em técnicas externas e receitas de marketing; fundação V0.1.",
        "candidatos": [r"C:/Users/Douglas/Documents/GitHub/Pesquisador-de-Marketing", r"E:/PROJETOS/Pesquisador-de-Marketing"],
    },
    {
        "chave": "CRIADOR_MARKETING",
        "nome": "Criador de Conteúdo de Marketing",
        "papel": "Especialista em produção de materiais; fundação V0.1.",
        "candidatos": [r"C:/Users/Douglas/Documents/GitHub/Criador-de-Conte-do-de-Marketing", r"E:/PROJETOS/Criador-de-Conte-do-de-Marketing"],
    },
    {
        "chave": "PUBLICADOR_MARKETING",
        "nome": "Publicador de Marketing",
        "papel": "Especialista em controle de distribuição; fundação V0.1, sem envio real.",
        "candidatos": [r"C:/Users/Douglas/Documents/GitHub/Publicador-de-Marketing", r"E:/PROJETOS/Publicador-de-Marketing"],
    },
    {
        "chave": "ANALISTA_MARKETING",
        "nome": "Analista de Marketing",
        "papel": "Especialista em métricas e avaliação de campanhas; fundação V0.1.",
        "candidatos": [r"C:/Users/Douglas/Documents/GitHub/Analista-de-Marketing", r"E:/PROJETOS/Analista-de-Marketing"],
    },
    {
        "chave": "PESQUISADOR",
        "nome": "Pesquisador",
        "papel": "Faz as buscas de anúncios parecidos e de concorrentes.",
        "candidatos": [
            r"C:/Users/Douglas/Documents/GitHub/Pesquisador",
            r"E:/PROJETOS/Pesquisador",
        ],
    },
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

SITES_PRODUTO = ["Shopee", "Mercado Livre", "Site próprio", "Instagram", "WhatsApp"]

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


def caminho_arte(nome: str) -> Path | None:
    """Arte da identidade visual usada pela interface (splash, marca, favicon)."""
    candidato = DIR_IDENTIDADE / nome
    return candidato if candidato.exists() else None


def garantir_pastas() -> None:
    for pasta in (DIR_DADOS, DIR_FOTOS, DIR_SAIDAS, DIR_SAIDAS / "anuncios",
                  DIR_SAIDAS / "conteudos", DIR_SAIDAS / "publicacoes",
                  DIR_SAIDAS / "relatorios", DIR_SAIDAS / "vitrine",
                  DIR_SAIDAS / "vitrine" / "fotos"):
        pasta.mkdir(parents=True, exist_ok=True)


def plataforma() -> str:
    if sys.platform.startswith("win"):
        return "windows"
    if sys.platform == "darwin":
        return "macos"
    return "linux"
