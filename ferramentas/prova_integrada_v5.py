"""Prova integrada offline V5: CLI dos especialistas, mídia real e dados fictícios.
Não integra a interface do gerente, não usa CMP, não publica e não realiza buscas reais.
Executar com os cinco repositórios em .v5/{pesquisa,criacao,publicacao,analise,foton}.
"""
import hashlib,json,subprocess,sys,tempfile,os
from pathlib import Path
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parents[1]
def executar(repo,mod,*args):
    p=subprocess.run([sys.executable,"-m",mod,*map(str,args)],cwd=ROOT/".v5"/repo,
        env={**os.environ,"PYTHONIOENCODING":"utf-8"},check=True,capture_output=True,text=True,encoding="utf-8",timeout=180)
    return json.loads(p.stdout) if p.stdout.strip() else None
def main():
    with tempfile.TemporaryDirectory() as temp:
        p=Path(temp)
        original=p/"original.png";referencia=p/"referencia.png";editada=p/"editada.png"
        a=Image.new("RGBA",(160,160),(65,95,125,255));ImageDraw.Draw(a).rectangle((35,35,125,125),fill=(120,145,170,255));a.save(original)
        b=Image.new("RGBA",(160,160),(105,125,145,255));ImageDraw.Draw(b).rectangle((35,35,125,125),fill=(160,175,190,255));b.save(referencia)
        html=p/"post.html";html.write_text("<article><p>"+("Garrafa fictícia de teste: exemplo autorizado de postagem para demonstração. "*8)+"</p><img src='/foto.png'><a href='https://example.org/produto'>Comprar</a></article>",encoding="utf-8")
        research=executar("pesquisa","app.descoberta_v3","extrair",html,"https://example.org/post","--texto-autorizado")
        assert research["midias"] and "https://example.org/produto" in research["links"]
        # O briefing usa somente o link da fixture e conteúdo original, não copia a postagem.
        rec=p/"efeito.json";metric=executar("foton","app.mimetismo_v3","calibrar",original,referencia,rec)
        assert metric["melhorou"]
        executar("foton","app.mimetismo_v3","aplicar",original,rec,editada)
        briefing=p/"brief.json";briefing.write_text(json.dumps({"titulo":"Produto de demonstração","legenda":"Campanha fictícia para teste","tags":["demo"],"link":"https://example.org/produto","formato":"quadrado"}),encoding="utf-8")
        pack=p/"criativo";executar("criacao","app.composicao_v2",editada,briefing,pack)
        story=p/"story.json";story.write_text(json.dumps({"formato":"quadrado","cenas":[{"tipo":"imagem","arquivo":str(original),"duracao":0.5},{"tipo":"imagem","arquivo":str(pack/"arte.png"),"duracao":0.5}]}),encoding="utf-8")
        video=executar("criacao","app.video_v3",story,pack/"video.mp4")
        creative=pack/"creative.json";c=json.loads(creative.read_text(encoding="utf-8"));c["midias"].append({"arquivo":"video.mp4","sha256":video["sha256"]});creative.write_text(json.dumps(c,ensure_ascii=False),encoding="utf-8")
        draft=p/"draft.json";executar("publicacao","app.pacote_v2",creative,"canal-teste","conta-ficticia","2026-12-17T12:00:00-03:00",draft)
        d=json.loads(draft.read_text(encoding="utf-8"));assert len(d["midias"])==2 and not d["aprovado"]
        db=p/"fila.sqlite";ident=executar("publicacao","app.fila_v3",db,"importar",draft)
        assert ident==executar("publicacao","app.fila_v3",db,"importar",draft)
        rows=executar("publicacao","app.fila_v3",db,"listar");assert len(rows)==1 and rows[0]["state"]=="draft"
        # Métricas sintéticas independentes; nunca vinculadas a uma publicação real.
        report=executar("analise","app.laboratorio_v3",10,100,25,100)
        assert report["classificacao"]=="observacional" and abs(report["efeito_absoluto_b_menos_a"]-.15)<1e-9
        out={"estado":"prova_offline","origem":"fixtures sintéticas","referencias":len(research["midias"]),"delta_e76":metric,"midias_verificadas":len(d["midias"]),"video_sha256":video["sha256"],"fila_estado":rows[0]["state"],"analise":report,"limites":["sem Marketron UI","sem rede social","sem CMP/New-API","sem campanha real","conversão de briefing manual na prova"]}
        output=ROOT/"evidencias-v5";output.mkdir(exist_ok=True);(output/"relatorio.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
        import shutil
        for src,dst in [(original,"original.png"),(referencia,"referencia.png"),(editada,"foton.png"),(pack/"arte.png","arte.png"),(pack/"video.mp4","video.mp4")]:shutil.copyfile(src,output/dst)
        print(json.dumps(out,ensure_ascii=False))
if __name__=="__main__":main()
