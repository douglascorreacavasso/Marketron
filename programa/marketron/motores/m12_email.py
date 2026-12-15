"""M12 — E-mail: campanhas só para contatos autorizados (LGPD)."""
from __future__ import annotations

from email.message import EmailMessage
from pathlib import Path

from .. import config
from ..core import db
from .base import Motor


class Email(Motor):
    identificador = "M12"
    nome = "E-mail"
    responsabilidade = "Campanhas para contatos autorizados."
    categoria = "relacionamento"

    def _html(self, titulo: str, corpo: str) -> str:
        paragrafos = "".join(
            f"<p style='margin:0 0 16px'>{linha}</p>" for linha in corpo.split("\n") if linha.strip()
        )
        return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><title>{titulo}</title></head>
<body style="margin:0;background:{config.PALETA['fundo']};font-family:Segoe UI,Arial,sans-serif;color:{config.PALETA['texto']}">
  <div style="max-width:620px;margin:0 auto;padding:32px 24px">
    <div style="font-size:12px;letter-spacing:2px;color:{config.PALETA['ciano']};margin-bottom:24px">MARKETRON</div>
    <h1 style="font-size:28px;margin:0 0 20px">{titulo}</h1>
    <div style="font-size:16px;line-height:1.6;color:{config.PALETA['texto_fraco']}">{paragrafos}</div>
    <hr style="border:0;border-top:1px solid {config.PALETA['borda']};margin:28px 0">
    <p style="font-size:12px;color:{config.PALETA['texto_fraco']}">
      Você recebe este e-mail porque autorizou o contato. Para sair da lista, responda com "remover".
    </p>
  </div>
</body></html>"""

    def executar(self, contexto: dict | None = None) -> dict:
        contatos = db.consultar("SELECT * FROM contatos ORDER BY nome")
        autorizados = [c for c in contatos if int(c["consentimento"] or 0) == 1]
        bloqueados = [c for c in contatos if int(c["consentimento"] or 0) != 1]

        conteudo = db.um(
            "SELECT * FROM conteudos WHERE tipo IN ('email', 'newsletter') ORDER BY id DESC LIMIT 1"
        )
        titulo = conteudo["titulo"] if conteudo else f"Novidades do {config.APP_NOME}"
        corpo = conteudo["corpo"] if conteudo else "Novidades e bastidores dos projetos, uma vez por mês."

        pasta = db.config.DIR_SAIDAS / "publicacoes" / "email"
        pasta.mkdir(parents=True, exist_ok=True)
        html = self._html(titulo, corpo)
        (pasta / "newsletter.html").write_text(html, encoding="utf-8")
        (pasta / "destinatarios.csv").write_text(
            "nome,email\n" + "\n".join(f"{c['nome']},{c['email']}" for c in autorizados),
            encoding="utf-8",
        )

        mensagem = EmailMessage()
        mensagem["Subject"] = titulo
        mensagem["From"] = "contato@exemplo.com.br"
        mensagem["To"] = "contatos autorizados"
        mensagem.set_content("Versão em texto da newsletter.")
        mensagem.add_alternative(html, subtype="html")
        (pasta / "newsletter.eml").write_bytes(bytes(mensagem))

        resumo = (
            f"Newsletter pronta para {len(autorizados)} contatos autorizados; "
            f"{len(bloqueados)} ficaram de fora por falta de consentimento."
        )
        return {"resumo": resumo, "autorizados": len(autorizados), "bloqueados": len(bloqueados),
                "arquivos": [str(pasta / "newsletter.html"), str(pasta / "newsletter.eml"),
                             str(pasta / "destinatarios.csv")]}
