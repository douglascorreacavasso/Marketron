"""M10 — SEO: auditoria técnica e palavras-chave por TF-IDF.

Confere o essencial de uma página (título, descrição, hierarquia, textos
alternativos, links), sugere termos a partir dos próprios textos e escreve
sitemap.xml e robots.txt para a vitrine gerada.
"""
from __future__ import annotations

import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

from ..core import db
from ..core.util import tf_idf
from .base import Motor


class _Coletor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.titulo = ""
        self.descricao = ""
        self.h1: list[str] = []
        self.imagens_sem_alt = 0
        self.imagens = 0
        self.links = 0
        self.texto: list[str] = []
        self._dentro_titulo = False
        self._dentro_h1 = False

    def handle_starttag(self, tag, attrs):
        atributos = dict(attrs)
        if tag == "title":
            self._dentro_titulo = True
        elif tag == "h1":
            self._dentro_h1 = True
        elif tag == "meta" and atributos.get("name") == "description":
            self.descricao = atributos.get("content", "")
        elif tag == "img":
            self.imagens += 1
            if not atributos.get("alt"):
                self.imagens_sem_alt += 1
        elif tag == "a":
            self.links += 1

    def handle_endtag(self, tag):
        if tag == "title":
            self._dentro_titulo = False
        elif tag == "h1":
            self._dentro_h1 = False

    def handle_data(self, dados):
        if self._dentro_titulo:
            self.titulo += dados.strip()
        if self._dentro_h1 and dados.strip():
            self.h1.append(dados.strip())
        if dados.strip():
            self.texto.append(dados.strip())


class SEO(Motor):
    identificador = "M10"
    nome = "SEO"
    responsabilidade = "Otimização de sites para mecanismos de busca."
    categoria = "seo"

    def auditar(self, arquivo: Path) -> dict:
        coletor = _Coletor()
        coletor.feed(arquivo.read_text(encoding="utf-8", errors="ignore"))
        problemas = []
        if not (20 <= len(coletor.titulo) <= 65):
            problemas.append(f"Título com {len(coletor.titulo)} caracteres (ideal 20–65).")
        if not (50 <= len(coletor.descricao) <= 160):
            problemas.append(f"Descrição com {len(coletor.descricao)} caracteres (ideal 50–160).")
        if len(coletor.h1) != 1:
            problemas.append(f"{len(coletor.h1)} títulos H1 encontrados (ideal 1).")
        if coletor.imagens_sem_alt:
            problemas.append(f"{coletor.imagens_sem_alt} de {coletor.imagens} imagens sem texto alternativo.")
        return {
            "arquivo": str(arquivo),
            "titulo": coletor.titulo,
            "descricao": coletor.descricao,
            "h1": coletor.h1,
            "imagens": coletor.imagens,
            "imagens_sem_alt": coletor.imagens_sem_alt,
            "links": coletor.links,
            "problemas": problemas,
            "texto": " ".join(coletor.texto),
        }

    def executar(self, contexto: dict | None = None) -> dict:
        pasta_site = db.config.DIR_SAIDAS / "vitrine"
        auditorias = []
        if pasta_site.exists():
            for arquivo in sorted(pasta_site.glob("*.html"))[:20]:
                auditorias.append(self.auditar(arquivo))

        descricoes = [p["descricao"] or "" for p in db.consultar("SELECT descricao FROM produtos")]
        descricoes += [a["texto"] for a in auditorias]
        palavras = tf_idf(descricoes) if descricoes else []

        if pasta_site.exists():
            paginas = sorted(p.name for p in pasta_site.glob("*.html"))
            (pasta_site / "sitemap.xml").write_text(
                '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                + "\n".join(
                    f"  <url><loc>./{nome}</loc><lastmod>{date.today().isoformat()}</lastmod></url>"
                    for nome in paginas
                )
                + "\n</urlset>\n",
                encoding="utf-8",
            )
            (pasta_site / "robots.txt").write_text(
                "User-agent: *\nAllow: /\nSitemap: sitemap.xml\n", encoding="utf-8"
            )

        total_problemas = sum(len(a["problemas"]) for a in auditorias)
        resumo = (
            f"{len(auditorias)} páginas auditadas, {total_problemas} pontos de melhoria; "
            f"{len(palavras)} termos sugeridos."
        )
        return {"resumo": resumo, "auditorias": auditorias,
                "palavras_chave": palavras, "pasta": str(pasta_site)}
