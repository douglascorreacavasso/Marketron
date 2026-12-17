"""Circuito real de código entre seis repositórios fixados, apenas dados fictícios.
Nenhum acesso a canal comercial, rede externa de publicação ou banco do usuário.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from jsonschema import Draft202012Validator, FormatChecker
from PIL import Image, ImageEnhance

def run():
    if hasattr(sys.stdout,"reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    root=Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        env=dict(os.environ,PYTHONUTF8="1",ESPECIALISTA_DADOS=str(tmp/"especialistas"),
                 MARKETRON_DADOS=str(tmp/"gerente"),FOTON_DADOS=str(tmp/"foton"))
        def call(repo,module,*args):
            r=subprocess.run([sys.executable,"-m",module,*map(str,args)],cwd=root/repo,env=env,
                             capture_output=True,encoding="utf-8",timeout=90)
            if r.returncode:
                raise RuntimeError(f"{repo} {module}: {r.stderr}")
            return json.loads(r.stdout) if r.stdout.strip() else None
        def write(name,data):
            p=tmp/name;p.write_text(json.dumps(data,ensure_ascii=False),encoding="utf-8");return p
        def read(path):return json.loads(path.read_text(encoding="utf-8"))
        def bridge(*args):
            call("gerente","marketron.core.fluxo_especialistas",*args)
        request=root/"pesquisador"/"fixtures"/"pesquisa-estrategica.json"
        research=call("pesquisador","app","--entrada",request,"--chamada-id","teste-pesquisa")
        assert research["tipo"]=="ResearchPack"
        rp=write("research.json",research)
        cp=tmp/"pedido-criador.json"
        bridge("solicitar-criativo",rp,"faq",cp)
        creative=call("criador","app","--entrada",cp,"--chamada-id","teste-criacao")
        cr=write("creative.json",creative)
        rv=tmp/"revisao.json";bridge("revisar-criativo",rp,cr,rv)
        assert read(rv)["estado"]=="aguarda_aprovacao"
        variant=creative["variantes"][0]["id"]
        decision=write("decisao.json",{"variante_id":variant,"hash_aprovado":variant,"aprovado":True,
            "campanha":"camp-ficticia","intencao_id":"teste-1","destino":"Instagram","conta_ref":"loja-ficticia",
            "agendado_em":"2026-12-20T10:00:00-03:00"})
        pp=tmp/"pedido-publicador.json";bridge("solicitar-publicacao",rp,cr,decision,pp)
        j=call("publicador","app","--enfileirar",pp)
        assert j["novo"]
        assert not call("publicador","app","--enfileirar",pp)["novo"]
        assert len(call("publicador","app","--listar-fila"))==1
        manifest=tmp/"job.json"
        receipt=call("publicador","app","--exportar-job",j["job_id"],manifest)
        assert receipt["publicado"] is False and read(manifest)["publicado"] is False
        scope={"campanha":"camp-ficticia","produto_id":research["produto"]["id"],"canal":"Instagram"}
        row={**scope,"variante_id":variant,"unidade":"eventos_unicos_por_dia","dia":"2026-12-20",
             "origem_id":"ficticio-1","impressoes":100,"cliques":5,"conversoes":1}
        aq=write("pedido-analista.json",{"tipo":"analisar_campanha",**scope,"inicio":"2026-12-20",
                                       "fim":"2026-12-20","observacoes":[row,dict(row)]})
        analysis=call("analista","app","--entrada",aq,"--chamada-id","teste-analise")
        assert analysis["variantes"][0]["ctr_pct"]==5 and analysis["observacoes_distintas"]==1
        ar=write("analysis.json",analysis);ret=tmp/"retorno.json"
        bridge("revisar-relatorio",cr,ar,ret)
        assert read(ret)["estado"]=="relatorio_recebido"
        # FOTON: três imagens sintéticas independentes no teste, sem envio externo.
        def pair(name,rgb):
            im=Image.new("RGBA",(24,24),(*rgb,255))
            a=tmp/(name+".png");b=tmp/(name+"-alvo.png")
            im.save(a);ImageEnhance.Brightness(im.convert("RGB")).enhance(1.5).convert("RGBA").save(b)
            return a,b
        a,b=pair("calibracao",(80,100,120))
        result=call("foton","app","--calibrar",a,b)
        assert result["melhorou"]
        recipe=write("receita.json",result["receita"])
        for name,rgb in (("validacao1",(60,80,100)),("validacao2",(50,70,90))):
            x,y=pair(name,rgb)
            validation=call("foton","app","--validar",x,y,recipe)
        assert validation["estado"]=="aprovada_no_conjunto_local"
        output=tmp/"efeito.png"
        call("foton","app","--aplicar",a,recipe,output)
        assert output.is_file()
        schema=read(root/"gerente"/"documentos"/"contratos"/"skill-experience-pack-v1.schema.json")
        validator=Draft202012Validator(schema,format_checker=FormatChecker())
        for repo,module in (("pesquisador","app"),("criador","app"),("publicador","app"),("analista","app"),("foton","app"),("gerente","marketron.core.experiencia")):
            pack=tmp/(repo+"-skill.json")
            call(repo,module,"--exportar-experiencias",pack)
            d=read(pack);validator.validate(d)
            assert d["experiences"],repo
        print("Circuito local: pesquisa → criativo → aprovação → fila/exportação sem publicação → análise → gerente; FOTON calibração/validação; seis pacotes validados.")
if __name__=="__main__":run()
