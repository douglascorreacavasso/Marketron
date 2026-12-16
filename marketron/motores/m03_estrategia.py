"""M03 — Planejamento orgânico com evidência recente e formatos por canal."""
from __future__ import annotations

from contextlib import closing
from datetime import date, datetime, timedelta
from .. import config
from ..core import db
from .base import Motor
from .evidencia_marketing import metricas_recentes
from ..core.modelos_campanha import briefing_da_campanha

FORMATOS_CANAL = {
    "Instagram": ("Carrossel", "Reels", "Stories"),
    "Facebook": ("Post com imagem", "Vídeo curto", "Post educativo"),
    "TikTok": ("Vídeo curto", "Demonstração", "Tutorial curto"),
    "Kwai": ("Vídeo curto", "Demonstração"),
    "YouTube": ("Shorts", "Tutorial em vídeo"),
    "Shopee": ("Imagem de anúncio", "Demonstração do produto"),
    "Mercado Livre": ("Imagem de anúncio", "Descrição do produto"),
    "Pinterest": ("Pin de imagem", "Pin de vídeo"),
    "Telegram": ("Mensagem com imagem", "Guia de produto"),
    "WhatsApp Business": ("Status", "Material para contato autorizado"),
    "Google": ("Conteúdo educativo", "Revisão SEO"),
    "E-mail": ("Newsletter com consentimento", "Guia de produto"),
    "Site próprio": ("Artigo educativo", "Atualização da página"),
}


class Estrategia(Motor):
    identificador = "M03"
    nome = "Estratégia"
    responsabilidade = "Planejamento orgânico por canal e evidência recente."
    categoria = "estrategia"

    def _melhor_hora(self, canal: str) -> tuple[int, str]:
        linha = db.um(
            "SELECT hora, AVG(cliques_medios) AS forca FROM desempenho_horario "
            "WHERE canal = ? AND hora BETWEEN 0 AND 23 AND cliques_medios >= 0 "
            "GROUP BY hora ORDER BY forca DESC, hora ASC LIMIT 1", (canal,))
        return (int(linha["hora"]), "historico_horario") if linha else (20, "horario_teste")

    def executar(self, contexto=None):
        contexto = contexto or {}
        campanha_id = contexto.get("campanha_id") or None
        campanha = db.um("SELECT * FROM campanhas WHERE id=?", (campanha_id,)) if campanha_id else None
        if campanha_id and not campanha:
            raise ValueError("Campanha não encontrada.")
        produto_id = contexto.get("produto_id") or (campanha["produto_id"] if campanha else None)
        if campanha and campanha["produto_id"] != produto_id:
            raise ValueError("Campanha e produto não correspondem.")
        produto = db.um("SELECT * FROM produtos WHERE id=?", (produto_id,)) if produto_id else db.um(
            "SELECT * FROM produtos ORDER BY id LIMIT 1")
        if not produto:
            return {"resumo": "Cadastre um produto antes de planejar.", "plano": []}
        briefing = briefing_da_campanha(campanha_id) if campanha_id else None
        if campanha and campanha.get("status") in ("pausada", "cancelada", "concluida") and contexto.get("somente_previa") is not True:
            raise ValueError("Campanha não está disponível para planejamento.")
        solicitados = contexto.get("canais", briefing["canais"] if briefing else None)
        if isinstance(solicitados, str):
            solicitados = [solicitados]
        if solicitados is not None and (not isinstance(solicitados, list) or
                any(not isinstance(c, str) or c not in config.CANAIS for c in solicitados)):
            raise ValueError("Escolha canais suportados.")
        permitidos = [c for c in config.CANAIS if solicitados is None or c in solicitados]
        if not permitidos:
            return {"resumo": "Nenhum canal válido selecionado.", "plano": []}
        historico = {d["canal"]: d for d in metricas_recentes(campanha_id, produto["id"])}
        confiaveis = sorted((c for c in permitidos if historico.get(c, {}).get("amostra_suficiente")),
                            key=lambda c: (-historico[c]["ctr"], c))
        canais = (confiaveis + [c for c in permitidos if c not in confiaveis])[:4]
        inicio = date.today() + timedelta(days=1)
        plano = []
        dias = [inicio + timedelta(days=i) for i in range(7)
                if (inicio + timedelta(days=i)).weekday() != 6]
        frequencia = briefing["frequencia"] if briefing else 6
        # Distribui as datas ao longo da semana, sem concentrar os primeiros dias.
        dias = [dias[i * len(dias) // frequencia] for i in range(frequencia)]
        for dia in dias:
            canal = canais[len(plano) % len(canais)]
            hora, origem = self._melhor_hora(canal)
            quando = datetime.combine(dia, datetime.min.time()).replace(hour=hora)
            formatos = FORMATOS_CANAL.get(canal, ("Post educativo",))
            dados = historico.get(canal, {})
            ctr = dados.get("ctr")
            plano.append({"data": dia.isoformat(), "hora": f"{hora:02d}:00",
                          "quando": quando.isoformat(), "canal": canal,
                          "formato": formatos[(len(plano)//len(canais)) % len(formatos)],
                          "ctr_historico_pct": round(ctr, 2) if ctr is not None else None,
                          "alcance": dados.get("alcance", 0), "dias_observados": dados.get("dias", 0),
                          "base": "historico" if dados.get("amostra_suficiente") else "teste_exploratorio",
                          "origem_horario": origem})
        criados = 0
        previa = contexto.get("somente_previa") is True
        if not previa:
            with closing(db.conectar()) as con, con:
                con.execute("BEGIN IMMEDIATE")
                if campanha_id is None:
                    nome = f"Plano orgânico — {produto['nome']}"
                    existente = con.execute(
                        "SELECT id FROM campanhas WHERE produto_id=? AND nome=? AND status='planejada' ORDER BY id LIMIT 1",
                        (produto["id"], nome)).fetchone()
                    if existente:
                        campanha_id = existente["id"]
                    else:
                        campanha_id = con.execute(
                            "INSERT INTO campanhas (nome,produto_id,objetivo,status,orcamento,inicio,criado_em) "
                            "VALUES (?,?,'divulgação orgânica','planejada',0,?,?)",
                            (nome, produto["id"], inicio.isoformat(), db.agora())).lastrowid
                for item in plano:
                    cursor = con.execute(
                        "INSERT INTO agenda (campanha_id,canal,quando,status,criado_em) "
                        "SELECT ?,?,?,'planejado',? WHERE NOT EXISTS (SELECT 1 FROM agenda "
                        "WHERE campanha_id=? AND canal=? AND quando=? AND status NOT IN ('cancelado','falhou'))",
                        (campanha_id, item["canal"], item["quando"], db.agora(),
                         campanha_id, item["canal"], item["quando"]))
                    criados += cursor.rowcount
        return {"resumo": f"Plano de {len(plano)} dias para {produto['nome']} em {len(canais)} canais; "
                          f"{criados} novos horários. Dados dos últimos 30 dias; demais canais são testes.",
                "produto": produto["nome"], "campanha_id": campanha_id, "somente_previa": previa,
                "agenda_criada": criados, "plano": plano, "briefing": briefing}
