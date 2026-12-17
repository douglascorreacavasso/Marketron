"""Ponte local de arquivos para especialistas. Não executa binários externos nem publica."""
from __future__ import annotations
import hashlib
import json
from datetime import datetime
from pathlib import Path

def digest(d):
    return hashlib.sha256(json.dumps(d,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def ler(path):
    p=Path(path)
    if p.stat().st_size>8*1024*1024:raise ValueError("Arquivo acima de 8 MiB.")
    d=json.loads(p.read_text(encoding="utf-8-sig"))
    if not isinstance(d,dict):raise ValueError("Objeto JSON exigido.")
    return d

def salvar(path,d):
    with Path(path).open("x",encoding="utf-8") as f:
        json.dump(d,f,ensure_ascii=False,indent=2)

def pacote(p,tipo,idcampo="pack_id"):
    if not isinstance(p,dict) or p.get("tipo")!=tipo or p.get("schema_version")!="1.0":
        raise ValueError("Tipo ou versão de pacote inválido.")
    if p.get(idcampo)!=digest({k:v for k,v in p.items() if k not in (idcampo,"experiencia_id")}):
        raise ValueError("Pacote alterado ou incompleto.")
    return p

def texto(v,n=128):
    if not isinstance(v,str) or not v.strip() or len(v)>n:raise ValueError("Identificador ou texto inválido.")
    return v.strip()

def produto(p):
    if not isinstance(p,dict):raise ValueError("Produto ausente.")
    return (texto(p.get("id")),texto(p.get("revisao")))

def solicitar_criativo(research,receita):
    r=pacote(research,"ResearchPack");produto(r.get("produto"))
    rs=r.get("receitas")
    if not isinstance(rs,list) or any(not isinstance(x,dict) for x in rs):raise ValueError("Receitas inválidas.")
    sel=[x for x in rs if x.get("id")==receita]
    if len(sel)!=1 or sel[0].get("versao")!="1" or sel[0].get("estado")!="hipotese":
        raise ValueError("Receita ausente ou incompatível.")
    if receita not in ("faq","demonstracao","educativo"):
        raise ValueError("Receita requer revisão e dados complementares.")
    return {"tipo":"criar_de_receita","research_pack":r,"receita_id":receita}

def revisar_criativo(research,creative):
    r=pacote(research,"ResearchPack");c=pacote(creative,"CreativePack")
    solicitar_criativo(r,c.get("receita_id"))
    if c.get("research_pack_id")!=r["pack_id"] or produto(c.get("produto"))!=produto(r.get("produto")):
        raise ValueError("Criativo não pertence ao briefing ou revisão.")
    if c.get("estado")!="rascunho" or c.get("receita_versao")!="1":
        raise ValueError("Estado ou versão do criativo incompatível.")
    vs=c.get("variantes")
    if not isinstance(vs,list) or not 1<=len(vs)<=20 or any(not isinstance(v,dict) for v in vs):
        raise ValueError("Variantes inválidas.")
    ids=set()
    for v in vs:
        id=texto(v.get("id"))
        if id in ids or id!=digest({k:x for k,x in v.items() if k!="id"}) or v.get("estado")!="rascunho":
            raise ValueError("Variante inválida, alterada ou duplicada.")
        texto(v.get("titulo"),300);texto(v.get("texto"),2000);ids.add(id)
    return {"estado":"aguarda_aprovacao","creative_pack_id":c["pack_id"],"variantes":vs,
            "aviso":"Integridade e vínculo conferidos; revisão humana de fatos e conteúdo ainda exigida."}

def solicitar_publicacao(research,creative,decisao):
    revisao=revisar_criativo(research,creative)
    if not isinstance(decisao,dict) or decisao.get("aprovado") is not True:
        raise ValueError("Aprovação explícita exigida.")
    id=texto(decisao.get("variante_id"))
    if id not in {v["id"] for v in revisao["variantes"]} or decisao.get("hash_aprovado")!=id:
        raise ValueError("Aprovação não corresponde à variante.")
    campos={k:texto(decisao.get(k)) for k in ("campanha","intencao_id","destino","conta_ref","agendado_em")}
    dt=datetime.fromisoformat(campos["agendado_em"])
    if dt.utcoffset() is None:raise ValueError("Fuso horário explícito exigido.")
    return {"creative_pack":creative,"variante_id":id,"hash_aprovado":id,"aprovado":True,**campos}

def revisar_relatorio(creative,report):
    c=pacote(creative,"CreativePack");r=pacote(report,"AnalysisReport","report_id")
    if r.get("produto_id")!=produto(c.get("produto"))[0]:raise ValueError("Relatório de outro produto.")
    vs=c.get("variantes");rs=r.get("variantes")
    if not isinstance(vs,list) or not isinstance(rs,list) or any(not isinstance(v,dict) for v in vs+rs):
        raise ValueError("Variantes inválidas.")
    ids={v.get("id") for v in vs}
    if not rs or any(v.get("variante_id") not in ids for v in rs):raise ValueError("Relatório de variantes não reconhecidas.")
    return {"estado":"relatorio_recebido","report_id":r["report_id"],"creative_pack_id":c["pack_id"],
            "receita_id":c.get("receita_id"),"receita_versao":c.get("receita_versao"),"relatorio":r,
            "aviso":"Resultados descritivos, não promoção automática de estratégia."}

def preparar_pela_interface(dados):
    """Mesmas verificações do CLI, sem ler caminhos do computador ou executar programas."""
    if not isinstance(dados,dict):
        raise ValueError("Solicitação inválida.")
    if len(json.dumps(dados,ensure_ascii=False,allow_nan=False).encode("utf-8"))>24*1024*1024:
        raise ValueError("Pacotes excedem o limite de 24 MiB.")
    acao=dados.get("acao")
    r,c=dados.get("research"),dados.get("creative")
    if acao=="solicitar-criativo":
        return solicitar_criativo(r,dados.get("receita"))
    if acao=="revisar-criativo":
        return revisar_criativo(r,c)
    if acao=="solicitar-publicacao":
        return solicitar_publicacao(r,c,dados.get("decisao"))
    if acao=="revisar-relatorio":
        return revisar_relatorio(c,dados.get("report"))
    raise ValueError("Ação de integração inválida.")

def main():
    import argparse
    p=argparse.ArgumentParser(description="Ponte de arquivos local do Marketron")
    sub=p.add_subparsers(dest="cmd",required=True)
    for cmd,campos in (("solicitar-criativo",("research","receita","saida")),("revisar-criativo",("research","creative","saida")),
                       ("solicitar-publicacao",("research","creative","decisao","saida")),("revisar-relatorio",("creative","report","saida"))):
        s=sub.add_parser(cmd)
        for k in campos:s.add_argument(k)
    a=p.parse_args()
    if a.cmd=="solicitar-criativo":r=solicitar_criativo(ler(a.research),a.receita)
    elif a.cmd=="revisar-criativo":r=revisar_criativo(ler(a.research),ler(a.creative))
    elif a.cmd=="solicitar-publicacao":r=solicitar_publicacao(ler(a.research),ler(a.creative),ler(a.decisao))
    else:r=revisar_relatorio(ler(a.creative),ler(a.report))
    salvar(a.saida,r)
    # Registro técnico local sem conteúdo exportado; falha de memória não repete a operação.
    try:
        from .experiencia import rede_local
        rede_local().observar("ponte:"+a.cmd,{"operacao":a.cmd},r,origem="externa")
    except Exception:
        import sys
        print("Arquivo criado; registro de experiência indisponível.",file=sys.stderr)
if __name__=="__main__":main()
