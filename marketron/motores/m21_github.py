"""M21 — GitHub Marketing: campanhas a partir das versões reais dos projetos."""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

from .. import config
from ..core import db
from .base import Motor

CACHE = config.DIR_DADOS / "github_cache.json"
USUARIO = "douglascorreacavasso"


def _requisitar(url: str, tempo: int = 12) -> object | None:
    pedido = urllib.request.Request(url, headers={
        "User-Agent": "Marketron/1.0 (divulgacao de projetos proprios)",
        "Accept": "application/vnd.github+json",
    })
    try:
        with urllib.request.urlopen(pedido, timeout=tempo) as resposta:
            return json.loads(resposta.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return None


class GitHubMarketing(Motor):
    identificador = "M21"
    nome = "GitHub Marketing"
    responsabilidade = "Divulgação automática de projetos e novas versões."
    categoria = "publicacao"

    def _cache(self) -> dict:
        if CACHE.exists():
            try:
                return json.loads(CACHE.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                return {}
        return {}

    def executar(self, contexto: dict | None = None) -> dict:
        cache = self._cache()
        atualizado = cache.get("atualizado_em")
        recente = False
        if atualizado:
            try:
                recente = datetime.fromisoformat(atualizado) > datetime.now(timezone.utc) - timedelta(hours=12)
            except ValueError:
                recente = False

        repositorios = cache.get("repositorios", [])
        origem = "cache"
        if not recente:
            lista = _requisitar(f"https://api.github.com/users/{USUARIO}/repos?per_page=100&sort=updated")
            if isinstance(lista, list):
                repositorios, origem = [], "api"
                for repo in lista[:40]:
                    repositorios.append({
                        "nome": repo.get("name"),
                        "descricao": repo.get("description"),
                        "url": repo.get("html_url"),
                        "linguagem": repo.get("language"),
                        "estrelas": repo.get("stargazers_count"),
                        "atualizado": repo.get("updated_at"),
                        "topicos": repo.get("topics", []),
                    })
                cache = {"atualizado_em": db.agora(), "repositorios": repositorios}
                config.DIR_DADOS.mkdir(parents=True, exist_ok=True)
                CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
        if not repositorios:
            return {"resumo": "GitHub indisponível e sem cache: nenhuma campanha montada.", "origem": origem}

        repositorios = sorted(repositorios, key=lambda r: r.get("atualizado") or "", reverse=True)
        destaques, campanhas = [], []
        for repo in repositorios[:5]:
            destaques.append(f"{repo['nome']} — {(repo.get('descricao') or 'sem descrição')[:70]}")
        alvo = repositorios[0]
        titulo = f"Nova versão do {alvo['nome']} publicada"
        corpo = (
            f"O projeto {alvo['nome']} foi atualizado.\n\n"
            f"{alvo.get('descricao') or 'Confira as novidades no repositório.'}\n\n"
            f"Linguagem: {alvo.get('linguagem') or 'não informada'}.\n"
            f"Repositório: {alvo['url']}\n\n"
            "Atualize, teste e conte o que pode melhorar."
        )
        conteudo_id = db.inserir(
            "INSERT INTO conteudos (tipo, titulo, corpo, canal, status, criado_em)"
            " VALUES ('post', ?, ?, 'GitHub', 'rascunho', ?)",
            (titulo, corpo, db.agora()),
        )
        campanhas.append({"repositorio": alvo["nome"], "conteudo_id": conteudo_id, "titulo": titulo})
        db.registrar_evento("info", "M21", f"Campanha preparada para {alvo['nome']} ({origem}).")

        return {
            "resumo": f"{len(destaques)} projetos monitorados; campanha criada para {alvo['nome']}.",
            "origem": origem,
            "destaques": destaques,
            "campanhas": campanhas,
            "total_repositorios": len(repositorios),
        }
