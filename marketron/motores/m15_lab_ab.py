"""M15 — Comparações de proporções com proteção contra falsos vencedores."""
from __future__ import annotations

import json
from itertools import combinations
from ..core import db
from ..core.util import teste_ab
from .base import Motor

ALFA = .05
MIN_EXPOSICAO = 100
METRICAS = {"ctr": "cliques", "conversao": "conversoes", "conversoes": "conversoes"}


def analisar_variantes(variantes, metrica="ctr"):
    if metrica not in METRICAS:
        raise ValueError("Métrica não suportada.")
    if not isinstance(variantes, list) or not 2 <= len(variantes) <= 12:
        raise ValueError("Informe de 2 a 12 variantes.")
    nomes = set()
    dados = []
    for v in variantes:
        if not isinstance(v, dict) or not isinstance(v.get("nome"), str) or not v["nome"].strip():
            raise ValueError("Variante sem nome válido.")
        nome = v["nome"].strip()
        if nome.casefold() in nomes:
            raise ValueError("Nomes de variantes devem ser únicos.")
        nomes.add(nome.casefold())
        n, k = v.get("exposicao"), v.get(METRICAS[metrica])
        if type(n) is not int or type(k) is not int or not 0 <= k <= n <= 10**12:
            raise ValueError(f"{nome}: contagens inválidas ou ausentes.")
        dados.append({"nome": nome, "exposicao": n, "sucessos": k, "taxa": k/n if n else None})
    comparacoes = []
    for a,b in combinations(dados,2):
        na,nb,ka,kb = a["exposicao"],b["exposicao"],a["sucessos"],b["sucessos"]
        p = (ka+kb)/(na+nb) if na+nb else 0
        suficiente = min(na,nb) >= MIN_EXPOSICAO and min(na*p,nb*p,na*(1-p),nb*(1-p)) >= 5
        r = teste_ab(na,ka,nb,kb) if suficiente else {"p":1.0, "diferenca":None}
        comparacoes.append({"contra":a["nome"], "variante":b["nome"], "amostra_suficiente":suficiente,
                            "diferenca_pp":(b["taxa"]-a["taxa"])*100 if a["taxa"] is not None and b["taxa"] is not None else None,
                            "p_valor":r["p"], "p_ajustado":1.0, "significante":False})
    # Holm step-down, incluindo pares não testáveis (p=1).
    anterior = 0.0
    for i,c in enumerate(sorted(comparacoes,key=lambda c:c["p_valor"])):
        anterior = max(anterior,min(1.0,(len(comparacoes)-i)*c["p_valor"]))
        c["p_ajustado"] = anterior
        c["significante"] = c["amostra_suficiente"] and anterior < ALFA
    observadas = sorted((d for d in dados if d["taxa"] is not None), key=lambda d:-d["taxa"])
    lider = observadas[0]["nome"] if observadas else None
    vencedora = None
    if len(observadas)==len(dados) and observadas[0]["taxa"]>observadas[1]["taxa"]:
        pares_lider = [c for c in comparacoes if lider in (c["contra"],c["variante"])]
        if all(c["significante"] and
               (c["diferenca_pp"]>0 if c["variante"]==lider else c["diferenca_pp"]<0)
               for c in pares_lider):
            vencedora = lider
    leitura = (f"{vencedora}: taxa superior a todas as outras variantes nos testes ajustados." if vencedora
               else f"Líder observado: {lider or 'nenhum'}; não há vencedor estatístico demonstrado.")
    for c in comparacoes:
        if c["diferenca_pp"] is not None:
            c["diferenca_pp"] = round(c["diferenca_pp"],4)
    return {"vencedora":vencedora, "lider_observado":lider, "comparacoes":comparacoes,
            "variantes":dados, "leitura":leitura, "metrica":metrica,
            "metodo":"teste z bilateral de proporções, correção de Holm, alfa 0,05",
            "limites":"Exige exposições independentes, grupos comparáveis e uma análise planejada; não comprova causalidade nem corrige consultas repetidas."}


class LaboratorioAB(Motor):
    identificador = "M15"
    nome = "Laboratório A/B"
    responsabilidade = "Compara variantes, controla múltiplos testes e evita falsos vencedores."
    categoria = "otimizacao"

    def executar(self, contexto: dict | None = None) -> dict:
        contexto = contexto or {}
        exp_id = contexto.get("experimento_id")
        campanha_id = contexto.get("campanha_id")
        filtros, args = [], []
        if exp_id is not None:
            filtros.append("id=?")
            args.append(exp_id)
        if campanha_id is not None:
            filtros.append("campanha_id=?")
            args.append(campanha_id)
        sql = "SELECT * FROM experimentos" + (" WHERE "+" AND ".join(filtros) if filtros else "")
        experimentos = db.consultar(sql+" ORDER BY id DESC LIMIT 5", args)
        analises = []
        for e in experimentos:
            try:
                r = analisar_variantes(json.loads(e["variantes"] or "[]"), e.get("metrica") or "ctr")
            except (ValueError, TypeError) as erro:
                analises.append({"experimento":e["nome"], "vencedora":None, "leitura":str(erro), "estado":"invalido"})
                continue
            r["experimento"] = e["nome"]
            r["estado"] = "concluido" if r["vencedora"] else "em_andamento"
            if contexto.get("somente_previa") is not True:
                db.atualizar("UPDATE experimentos SET resultado=?, status=? WHERE id=?",
                             (json.dumps(r,ensure_ascii=False),r["estado"],e["id"]))
            analises.append(r)
        return {"resumo":analises[0]["leitura"] if analises else "Nenhum experimento cadastrado.",
                "analises":analises}
