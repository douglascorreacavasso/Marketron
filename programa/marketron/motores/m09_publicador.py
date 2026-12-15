"""M09 — Publicador: distribuição assistida, sem API e sem publicação cega.

Cada publicação vira um pacote pronto (texto, hashtags, imagens, instruções por
plataforma). O envio externo só acontece por integração oficial autorizada —
aqui o trabalho é deixar tudo montado e conferido.
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

from .. import config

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
    responsabilidade = "Preparação de pacotes de anúncios para CMP ou publicação assistida."
    categoria = "publicacao"

    def executar(self, contexto: dict | None = None) -> dict:
        fila = db.consultar(
            "SELECT p.*, c.titulo, c.corpo, c.arquivo, c.tipo FROM publicacoes p "
            "JOIN conteudos c ON c.id = p.conteudo_id "
            "WHERE p.status IN ('na_fila', 'pronto') AND c.status IN ('aprovado', 'agendado') "
            "ORDER BY datetime(p.agendado_para) LIMIT 20"
        )
        if not fila:
            return {"resumo": "Nenhuma publicação na fila."}

        pacotes = []
        falhas = []
        for publicacao in fila:
            pasta = db.config.DIR_SAIDAS / "publicacoes" / f"{publicacao['id']:04d}_{slug(publicacao['titulo'] or 'material')}"
            pasta.mkdir(parents=True, exist_ok=True)
            (pasta / "texto.txt").write_text(publicacao["corpo"] or "", encoding="utf-8")
            (pasta / "instrucoes.txt").write_text(
                INSTRUCOES.get(publicacao["canal"], "Publicar manualmente seguindo as regras da plataforma."),
                encoding="utf-8",
            )
            try:
                manifest = self._manifesto(publicacao, pasta)
            except (OSError, ValueError) as erro:
                falhas.append({"id": publicacao["id"], "erro": str(erro)})
                db.atualizar("UPDATE publicacoes SET status = 'na_fila', resultado = ? WHERE id = ? "
                             "AND status IN ('na_fila','pronto')",
                             (f"Pacote incompleto: {erro}", publicacao["id"]))
                continue
            confirmadas = db.atualizar(
                "UPDATE publicacoes SET status = 'pronto', resultado = ? WHERE id = ? "
                "AND status IN ('na_fila','pronto') AND EXISTS (SELECT 1 FROM conteudos "
                "WHERE id=publicacoes.conteudo_id AND status IN ('aprovado','agendado'))",
                (f"Pacote em {pasta}", publicacao["id"]),
            )
            if not confirmadas:
                manifest.unlink(missing_ok=True)
                falhas.append({"id": publicacao["id"], "erro": "Aprovação retirada durante a preparação."})
                continue
            pacotes.append({
                "id": publicacao["id"],
                "canal": publicacao["canal"],
                "quando": publicacao["agendado_para"],
                "titulo": publicacao["titulo"],
                "pasta": str(pasta),
                "manifesto": str(manifest),
                "instrucao": INSTRUCOES.get(publicacao["canal"], ""),
            })

        return {
            "resumo": f"{len(pacotes)} pacotes de publicação prontos para envio assistido.",
            "pacotes": pacotes,
            "falhas": falhas,
        }

    @staticmethod
    def _manifesto(publicacao: dict, pasta: Path) -> Path:
        """Exporta arquivos locais reais; não envia dados nem declara publicação."""
        manifesto = pasta / "manifesto.json"
        manifesto.unlink(missing_ok=True)
        if publicacao["canal"] not in config.CANAIS:
            raise ValueError("Canal não suportado.")
        arquivos = []
        raiz = config.DIR_SAIDAS.resolve()
        origem = publicacao.get("arquivo")
        tipo = str(publicacao.get("tipo") or "").lower()
        if origem:
            fonte = Path(origem).resolve()
            if not fonte.is_relative_to(raiz) or not fonte.is_file():
                raise ValueError("Arquivo ausente ou fora da pasta de saídas.")
            extensao = fonte.suffix.lower()
            if extensao not in {".png", ".jpg", ".jpeg", ".webp", ".mp4", ".mov", ".webm",
                               ".wav", ".mp3", ".ogg", ".txt", ".srt", ".html", ".svg", ".gif"}:
                raise ValueError("Formato de arquivo não permitido.")
            if tipo == "video" and extensao not in {".mp4", ".mov", ".webm"}:
                raise ValueError("Vídeo ainda não renderizado.")
            destino = pasta / ("material" + extensao)
            if fonte != destino.resolve():
                shutil.copyfile(fonte, destino)
            arquivos.append(destino)
        elif tipo in {"video", "imagem", "banner", "carrossel", "story", "audio"}:
            raise ValueError("Material visual ou sonoro ainda não foi produzido.")
        for nome in ("texto.txt", "instrucoes.txt"):
            arquivos.append(pasta / nome)
        itens = []
        for arquivo in arquivos:
            digest = hashlib.sha256()
            with arquivo.open("rb") as entrada:
                for bloco in iter(lambda: entrada.read(1024 * 1024), b""):
                    digest.update(bloco)
            itens.append({"arquivo": arquivo.name, "bytes": arquivo.stat().st_size,
                          "sha256": digest.hexdigest()})
        dados = {
            "versao_contrato": 1,
            "publicacao_id": publicacao["id"],
            "conteudo_id": publicacao["conteudo_id"],
            "canal": publicacao["canal"],
            "titulo": publicacao.get("titulo"),
            "agendado_para": publicacao.get("agendado_para"),
            "estado": "exportado",
            "chave_idempotencia": f"marketron:{publicacao['id']}",
            "custo_publicitario": 0,
            "publicado": False,
            "arquivos": itens,
        }
        temporario = pasta / "manifesto.tmp"
        temporario.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
        temporario.replace(manifesto)
        return manifesto
