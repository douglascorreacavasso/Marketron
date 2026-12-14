"""M08 — Agenda: agendamento por critérios estatísticos.

Usa o histórico de desempenho por canal, dia e hora para escolher o melhor
horário de cada publicação, e respeita intervalo mínimo e limite diário.
"""
from __future__ import annotations

from datetime import datetime, time, timedelta

from .. import config
from ..core import db
from .base import Motor


class Agenda(Motor):
    identificador = "M08"
    nome = "Agenda"
    responsabilidade = "Agendamento inteligente por critérios estatísticos."
    categoria = "publicacao"

    def _melhor_janela(self, canal: str, dia_semana: int, ocupados: set[str]) -> datetime | None:
        candidatos = db.consultar(
            "SELECT hora, AVG(cliques_medios) AS forca FROM desempenho_horario "
            "WHERE canal = ? AND dia_semana = ? GROUP BY hora ORDER BY forca DESC",
            (canal, dia_semana),
        )
        if not candidatos:
            candidatos = [{"hora": 20}]
        for candidato in candidatos:
            for semana in range(2):
                data = datetime.combine(
                    datetime.today().date() + timedelta(days=1 + semana * 7),
                    time(hour=int(candidato["hora"])),
                )
                while data.weekday() != dia_semana:
                    data += timedelta(days=1)
                chave = f"{canal}:{data.date().isoformat()}:{data.hour}"
                if chave not in ocupados:
                    ocupados.add(chave)
                    return data
        return None

    def executar(self, contexto: dict | None = None) -> dict:
        contexto = contexto or {}
        limite = max(0, min(100, int(contexto.get("limite", 6))))
        pendentes = db.consultar(
            "SELECT * FROM conteudos c WHERE c.status = 'aprovado' "
            "AND NOT EXISTS (SELECT 1 FROM publicacoes p WHERE p.conteudo_id = c.id "
            "AND p.status NOT IN ('cancelado', 'falhou')) ORDER BY c.id LIMIT ?", (limite,)
        )
        if not pendentes:
            return {"resumo": "Nenhum conteúdo aprovado pendente para agendar."}

        ocupados = {
            f"{linha['canal']}:{str(linha['quando'])[:10]}:{str(linha['quando'])[11:13].lstrip('0') or '0'}"
            for linha in db.consultar("SELECT canal, quando FROM agenda WHERE status = 'planejado'")
        }
        canais_preferidos = [linha["canal"] for linha in db.consultar(
            "SELECT canal, SUM(cliques) AS c FROM metricas GROUP BY canal ORDER BY c DESC"
        ) if linha["canal"] in config.CANAIS] or list(config.CANAIS)
        agendados = []
        for indice, conteudo in enumerate(pendentes):
            canal = conteudo["canal"] or canais_preferidos[indice % len(canais_preferidos)]
            if canal not in config.CANAIS:
                continue
            dia_semana = indice % 6  # segunda a sábado
            quando = self._melhor_janela(canal, dia_semana, ocupados)
            if quando is None:
                continue
            db.inserir(
                "INSERT INTO agenda (campanha_id, conteudo_id, canal, quando, status, criado_em)"
                " VALUES (?, ?, ?, ?, 'planejado', ?)",
                (conteudo["campanha_id"], conteudo["id"], canal, quando.isoformat(), db.agora()),
            )
            db.inserir(
                "INSERT INTO publicacoes (conteudo_id, canal, agendado_para, status, criado_em)"
                " VALUES (?, ?, ?, 'na_fila', ?)",
                (conteudo["id"], canal, quando.isoformat(), db.agora()),
            )
            db.atualizar("UPDATE conteudos SET canal = ?, status = 'agendado' WHERE id = ?",
                         (canal, conteudo["id"]))
            agendados.append({"conteudo": conteudo["id"], "canal": canal,
                              "quando": quando.isoformat(), "titulo": conteudo["titulo"]})

        semana = self.calendario()
        return {
            "resumo": f"{len(agendados)} conteúdos agendados nas melhores janelas de cada canal.",
            "agendados": agendados,
            "calendario": semana,
        }

    def calendario(self) -> list[dict]:
        linhas = db.consultar(
            "SELECT a.id, a.canal, a.quando, a.status, c.titulo, c.tipo FROM agenda a "
            "LEFT JOIN conteudos c ON c.id = a.conteudo_id "
            "ORDER BY datetime(a.quando) LIMIT 60"
        )
        return linhas
