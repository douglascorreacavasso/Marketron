"""M07 — Social: administração das redes, cotas e limites por canal."""
from __future__ import annotations

from .. import config
from ..core import db
from ..core.guarda import Guarda
from .base import Motor

LIMITES = {
    "Instagram": {"posts_dia": 2, "formato": "imagem ou vídeo", "api": "Graph API (opcional)"},
    "Facebook": {"posts_dia": 2, "formato": "imagem, vídeo ou link", "api": "Graph API (opcional)"},
    "TikTok": {"posts_dia": 1, "formato": "vídeo vertical", "api": "Content Posting API (opcional)"},
    "YouTube": {"posts_dia": 1, "formato": "vídeo horizontal", "api": "Data API (opcional)"},
    "LinkedIn": {"posts_dia": 1, "formato": "texto, imagem ou documento", "api": "Share API (opcional)"},
    "Pinterest": {"posts_dia": 3, "formato": "imagem vertical", "api": "Pinterest API (opcional)"},
    "Telegram": {"posts_dia": 4, "formato": "texto ou imagem", "api": "Bot API (gratuita)"},
    "WhatsApp Business": {"posts_dia": 1, "formato": "mensagem autorizada", "api": "Cloud API (opcional)"},
    "Google": {"posts_dia": 1, "formato": "site ou anúncio", "api": "Search Console (leitura)"},
    "Shopee": {"posts_dia": 2, "formato": "anúncio e transmissão", "api": "Open Platform (opcional)"},
    "Mercado Livre": {"posts_dia": 2, "formato": "anúncio e promoção", "api": "API oficial (opcional)"},
    "E-mail": {"posts_dia": 1, "formato": "newsletter", "api": "SMTP próprio"},
    "Site próprio": {"posts_dia": 3, "formato": "página ou artigo", "api": "arquivos locais"},
}


class Social(Motor):
    identificador = "M07"
    nome = "Social"
    responsabilidade = "Administração das redes sociais."
    categoria = "publicacao"

    def executar(self, contexto: dict | None = None) -> dict:
        painel, alertas = [], []
        for canal in config.CANAIS:
            hoje = db.escalar(
                "SELECT COUNT(*) FROM publicacoes WHERE canal = ? AND substr(COALESCE(publicado_em, agendado_para), 1, 10) = date('now')",
                (canal,),
            )
            fila = db.escalar(
                "SELECT COUNT(*) FROM publicacoes WHERE canal = ? AND status = 'na_fila'", (canal,)
            )
            limite = LIMITES.get(canal, {}).get("posts_dia", 1)
            painel.append({
                "canal": canal,
                "publicados_hoje": hoje,
                "na_fila": fila,
                "limite_diario": limite,
                "situacao": "no limite" if hoje >= limite else "livre",
                "formato": LIMITES.get(canal, {}).get("formato", ""),
                "api": LIMITES.get(canal, {}).get("api", ""),
            })
            if hoje > limite:
                alertas.append(f"{canal}: {hoje} publicações hoje, acima do limite de {limite}.")
                Guarda.bloquear_acao_paga("impulsionar_post")

        canais_ativos = [item["canal"] for item in painel if item["na_fila"]]
        return {
            "resumo": f"{len(canais_ativos)} canais com fila ativa; {len(alertas)} alerta(s) de cota.",
            "painel": painel,
            "alertas": alertas,
        }
