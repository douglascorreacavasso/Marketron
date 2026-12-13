"""M09 — Publicador: distribuição assistida, sem API e sem publicação cega.

Cada publicação vira um pacote pronto (texto, hashtags, imagens, instruções por
plataforma). O envio externo só acontece por integração oficial autorizada —
aqui o trabalho é deixar tudo montado e conferido.
"""
from __future__ import annotations

from pathlib import Path

from ..core import db
from ..core.util import slug
from .base import Motor

INSTRUCOES = {
    "Instagram": "Poste a imagem 1080x1350 no feed; o texto vai na legenda; 3 a 5 hashtags.",
    "Facebook": "Use a imagem 1080x1080, texto curto e link na primeira linha.",
    "TikTok": "Vídeo vertical de até 60s; legenda queimada no vídeo.",
    "YouTube": "Título objetivo, descrição com links e capítulos por minuto.",
    "LinkedIn": "Texto em parágrafos curtos, imagem 1080x1080, link no comentário.",
    "Pinterest": "Imagem 1000x1500 com título legível e link direto.",
    "Telegram": "Mensagem curta com imagem e link de download.",
    "WhatsApp Business": "Apenas contatos que autorizaram; mensagem curta e link.",
    "GitHub": "Publicar como release ou discussion com as notas da versão.",
    "Google": "Garantir página indexável, título e descrição únicos.",
    "E-mail": "Newsletter em HTML, com descadastro visível.",
    "Site próprio": "Publicar o artigo com título, descrição e imagem de capa.",
}


class Publicador(Motor):
    identificador = "M09"
    nome = "Publicador"
    responsabilidade = "Distribuição automática de conteúdo."
    categoria = "publicacao"

    def executar(self, contexto: dict | None = None) -> dict:
        fila = db.consultar(
            "SELECT p.*, c.titulo, c.corpo, c.arquivo, c.tipo FROM publicacoes p "
            "JOIN conteudos c ON c.id = p.conteudo_id "
            "WHERE p.status IN ('na_fila', 'pronto') ORDER BY datetime(p.agendado_para) LIMIT 20"
        )
        if not fila:
            return {"resumo": "Nenhuma publicação na fila."}

        pacotes = []
        for publicacao in fila:
            pasta = db.config.DIR_SAIDAS / "publicacoes" / f"{publicacao['id']:04d}_{slug(publicacao['titulo'] or 'material')}"
            pasta.mkdir(parents=True, exist_ok=True)
            (pasta / "texto.txt").write_text(publicacao["corpo"] or "", encoding="utf-8")
            (pasta / "instrucoes.txt").write_text(
                INSTRUCOES.get(publicacao["canal"], "Publicar manualmente seguindo as regras da plataforma."),
                encoding="utf-8",
            )
            imagem = publicacao["arquivo"]
            if imagem and Path(imagem).exists() and Path(imagem).suffix.lower() in {".png", ".jpg", ".jpeg"}:
                (pasta / "imagem.txt").write_text(Path(imagem).name, encoding="utf-8")
            db.atualizar(
                "UPDATE publicacoes SET status = 'pronto', resultado = ? WHERE id = ?",
                (f"Pacote em {pasta}", publicacao["id"]),
            )
            pacotes.append({
                "id": publicacao["id"],
                "canal": publicacao["canal"],
                "quando": publicacao["agendado_para"],
                "titulo": publicacao["titulo"],
                "pasta": str(pasta),
                "instrucao": INSTRUCOES.get(publicacao["canal"], ""),
            })

        return {
            "resumo": f"{len(pacotes)} pacotes de publicação prontos para envio assistido.",
            "pacotes": pacotes,
        }
