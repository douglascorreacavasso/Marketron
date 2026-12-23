"""M09 — Publicador: distribuição assistida, sem API e sem publicação cega.

Cada publicação vira um pacote pronto (texto, hashtags, imagens, instruções por
plataforma). O envio externo só acontece por integração oficial autorizada —
aqui o trabalho é deixar tudo montado e conferido.
"""
from __future__ import annotations

from pathlib import Path
import hashlib,json,shutil

from ..core import db
from ..core.util import slug
from .base import Motor

INSTRUCOES = {
    "Instagram": "Poste o carrossel 1080x1350 ou o feed 1080x1080; o texto vai na legenda; 3 a 5 hashtags.",
    "Facebook": "Use a imagem 1080x1080, texto curto e link na primeira linha.",
    "TikTok": "Vídeo vertical 1080x1920 de até 60s; legenda queimada e o link na bio.",
    "YouTube": "Capa 1920x1080, título com o produto e o link de compra na descrição.",
    "LinkedIn": "Imagem 1080x1080, texto curto e o link de compra no comentário.",
    "Pinterest": "Imagem 1080x1350 com preço visível e link direto do produto.",
    "Telegram": "Mensagem curta com a foto do anúncio e o link direto do produto.",
    "WhatsApp Business": "Só para quem autorizou; uma foto, o preço e o link do produto.",
    "Shopee": "Subir a foto de loja 1200x1200, título com marca e medidas, e ligar o link do produto.",
    "Mercado Livre": "Foto de capa 1200x1200, título curto e ficha técnica; o link vai na descrição.",
    "Google": "Garantir página indexável, título e descrição únicos.",
    "E-mail": "Newsletter em HTML, com descadastro visível.",
    "Site próprio": "Publicar a página do produto (motor Vitrine) com foto, preço e botão de compra.",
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
            asset = None
            if imagem:
                original = Path(imagem).resolve()
                try:
                    original.relative_to(db.config.DIR_SAIDAS.resolve())
                except ValueError:
                    db.atualizar("UPDATE publicacoes SET status='bloqueado', resultado=? WHERE id=?",("Arquivo fora da saida local permitida", publicacao["id"]))
                    continue
                if not original.is_file():
                    db.atualizar("UPDATE publicacoes SET status='bloqueado', resultado=? WHERE id=?",("Arquivo de conteudo inexistente", publicacao["id"]))
                    continue
                if original.suffix.lower() in {".png", ".jpg", ".jpeg", ".mp4", ".gif", ".webp"}:
                    alvo = pasta / ("media" + original.suffix.lower())
                    shutil.copyfile(original, alvo)
                    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
                    h = digest(original)
                    if digest(alvo) != h:
                        db.atualizar("UPDATE publicacoes SET status='bloqueado', resultado=? WHERE id=?",("Falha integridade media", publicacao["id"]))
                        continue
                    asset = {"file": alvo.name, "sha256": h, "bytes": alvo.stat().st_size}
                elif publicacao["tipo"] == "video" or original.suffix.lower() not in {".txt"}:
                    db.atualizar("UPDATE publicacoes SET status='bloqueado', resultado=? WHERE id=?",("Formato de midia nao suportado", publicacao["id"]))
                    continue
            elif publicacao["tipo"] == "video":
                db.atualizar("UPDATE publicacoes SET status='bloqueado', resultado=? WHERE id=?",("Video ausente", publicacao["id"]))
                continue
            manifest = {"schema":"marketron-local-package-v1","publication_id": publicacao["id"],"content_id":publicacao["conteudo_id"],"channel":publicacao["canal"],"asset":asset,"text_sha256":hashlib.sha256((pasta/"texto.txt").read_bytes()).hexdigest(),"local_only":True,"sent":False}
            (pasta/"manifest.json").write_text(json.dumps(manifest,sort_keys=True,ensure_ascii=False),encoding="utf-8")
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
