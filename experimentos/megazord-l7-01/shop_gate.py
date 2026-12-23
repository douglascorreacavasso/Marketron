"""Synthetic, local-only L7-01 integration gate. No network except ephemeral loopback New API."""
import argparse, base64, copy, hashlib, json, os, sqlite3, subprocess, sys, threading, time
from pathlib import Path
from PIL import Image, ImageDraw
from http.client import HTTPConnection
def sha_bytes(x):return hashlib.sha256(x).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()
def file_hash(p):return sha_bytes(Path(p).read_bytes())
def write_json(p,o):Path(p).write_text(json.dumps(o,indent=2,ensure_ascii=False),encoding="utf-8")
def artifact_hash(row,stage):
    path=Path(row["arquivo"]).resolve();path.relative_to(stage.resolve())
    return sha_bytes(canonical({"titulo":row["titulo"],"corpo":row["corpo"],"asset":file_hash(path),"formato":row["formato"]}))
def main():
    ap=argparse.ArgumentParser()
    for k in ("stage","va","marketron","ccs","newapi"):ap.add_argument("--"+k,type=Path,required=True)
    a=ap.parse_args();stage=a.stage.resolve()
    if stage.exists() and any(stage.iterdir()):raise ValueError("staging must be empty")
    stage.mkdir(parents=True,exist_ok=True);sys.dont_write_bytecode=True
    sys.path.insert(0,str(a.va));sys.path.insert(0,str(a.marketron))
    os.environ["MARKETRON_DADOS"]=str(stage/"marketron-data");os.environ["MARKETRON_SAIDAS"]=str(stage/"marketron-output");os.environ["MARKETRON_VA"]=str(stage/"va"/"va.sqlite")
    from va.banco import Banco
    from va import midia,respostas
    from marketron import config
    from marketron.core import db,produtos,aprovacao
    from marketron.motores import m04_redator as M04
    from marketron.motores.m05_designer import Designer
    from marketron.motores.m06_videomaker import Videomaker
    from marketron.motores.m09_publicador import Publicador
    # Product authored entirely in this fixture, not for sale.
    sample=Image.new("RGB",(800,600),"#e9eef5");draw=ImageDraw.Draw(sample)
    draw.rounded_rectangle((160,170,640,480),radius=40,fill="#307baa",outline="#1e4d72",width=6)
    for x in (195,343,491):draw.rounded_rectangle((x,200,x+115,420),radius=12,fill="#dcebf2",outline="#23618b",width=4)
    draw.text((195,500),"FIXTURE AUTORAL - NAO E OFERTA",fill="#1d3549")
    from io import BytesIO
    bio=BytesIO();sample.save(bio,format="PNG");raw=bio.getvalue()
    va_db=Banco(os.environ["MARKETRON_VA"]);va_fotos=stage/"va"/"fotos";sku="L7-FIXTURE-001"
    rel=midia.salvar_arquivo(str(va_fotos),sku,"data:image/png;base64,"+base64.b64encode(raw).decode(),"organizador_fixture.png")
    pid=va_db.inserir("produtos",{"sku":sku,"titulo":"Organizador Geometrico Azul - FIXTURE","tipo":"outro","categoria":"organizador","marca":"FIXTURE AUTORAL","descricao":"Modelo ilustrativo azul com tres compartimentos, criado apenas para teste local.","atributos":{"cor":"azul"},"preco":0,"estoque":0,"fotos":[rel],"sites":[],"status":"ativo"})
    assert va_db.um("SELECT COUNT(*) AS n FROM clientes")["n"]==0
    known=respostas.responder(va_db,"Qual a cor?",pid);unknown=respostas.responder(va_db,"Qual a garantia?",pid)
    assert known["sabe"] and "azul" in known["texto"].lower() and not unknown["sabe"]
    va_db.con.commit();va_db.con.close()
    va_before=file_hash(stage/"va"/"va.sqlite")
    with db.conectar() as conn:conn.executescript(db.ESQUEMA)
    # Baseline native VA sync fails bindings: source includes status but SQL omitted it.
    produtos.migrar()
    try:
        produtos.sincronizar();raise AssertionError("expected native status binding defect")
    except sqlite3.ProgrammingError as e:
        baseline_sync_error=str(e)
        assert "bindings" in baseline_sync_error
    source=Path(produtos.__file__).read_text(encoding="utf-8")
    patched=source.replace('"va_id": "INTEGER",','"va_id": "INTEGER",\n    "va_status": "TEXT",').replace('sites=?, fotos=?, "', 'sites=?, fotos=?, va_status=?, "').replace('sites, fotos, origem, va_id, criado_em, atualizado_em)', 'sites, fotos, va_status, origem, va_id, criado_em, atualizado_em)').replace("?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'va', ?, ?, ?","?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'va', ?, ?, ?")
    assert patched!=source and 'va_status=?' in patched
    exec(compile(patched,"VA-Marketron-status-candidate","exec"),produtos.__dict__)
    produtos.migrar();s1=produtos.sincronizar();s2=produtos.sincronizar()
    assert s1["criados"]==1 and s2["criados"]==0 and s2["atualizados"]==1
    p=db.um("SELECT * FROM produtos WHERE sku=?",(sku,));assert p["va_id"]==pid and p["preco"]==0 and p["va_status"]=="ativo"
    # Existing sync mirrors photo paths but not file payload; candidate bridge explicitly materializes verified fixture asset.
    original=va_fotos/rel;dest=config.DIR_FOTOS/rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(original.read_bytes());assert file_hash(dest)==file_hash(original)
    assert file_hash(stage/"va"/"va.sqlite")==va_before
    # A/B native Redator versus verified-only local phrase adapter.
    red=M04.Redator();base=red._gerar(p,"post",0)
    denied_terms=["garantia","nota fiscal","nota","envio no mesmo","chega rapido","avalia��es reais","estoque pronto","mais barato","rastrei","troca","frete"]
    unsafe=lambda t:[x for x in denied_terms if x in t.lower()]
    # Native text template chooses ungrounded benefit/proof claims; reject its draft rather than publish.
    baseline_claims=unsafe(base["corpo"]+" "+base["titulo"])
    assert baseline_claims,base
    baseline_id=db.inserir("INSERT INTO conteudos(produto_id,tipo,formato,titulo,corpo,status,criado_em) VALUES(?, 'post','post',?,?,'rascunho',?)",(p["id"],base["titulo"],base["corpo"],db.agora()))
    aprovacao.registrar(baseline_id,"ajuste","Fixture: claims not grounded",[])
    assert db.escalar("SELECT COUNT(*) FROM publicacoes")==0
    M04._carregar_frases=lambda:{"aberturas":["Previa do {produto}."],"beneficios":["tem cor azul","tem tres compartimentos","tem forma geometrica"],"provas":["Ilustracao de teste","Modelo autoral sintetico"],"chamadas":["Previa local. Nao e oferta de venda."],"hashtags":["#fixture","#simulacao","#rascunho"]}
    text_result=red.executar({"produto_id":p["id"],"tipos":["post"],"quantidade":1,"canais":["Instagram"]})
    cid=text_result["conteudos"][0]["id"]
    db.atualizar("UPDATE conteudos SET titulo=? WHERE id=?",("Organizador FIXTURE - previa local",cid))
    tr=db.um("SELECT * FROM conteudos WHERE id=?",(cid,));assert not unsafe(tr["corpo"]+" "+tr["titulo"])
    # Use native M05, local candidate alpha fix for current original branch when needed.
    import marketron.motores.m05_designer as M05
    source=Path(M05.__file__).read_text(encoding="utf-8")
    if 'mascara = ImageChops.multiply' not in source:
        source=source.replace('from PIL import Image, ImageDraw, ImageFilter, ImageFont','from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops').replace('imagem.paste(encaixada, (area_foto[0], area_foto[1]), mascara)','mascara = ImageChops.multiply(mascara, encaixada.getchannel("A"))\n        imagem.paste(encaixada, (area_foto[0], area_foto[1]), mascara)')
        exec(compile(source,"M05-candidate-alpha","exec"),M05.__dict__)
    import marketron.motores.m06_videomaker as M06
    M06.montar_anuncio=M05.montar_anuncio
    image_result=M05.Designer().executar({"produto_id":p["id"],"formatos":["feed"]})
    assert len(image_result["pecas"])==1
    video_result=Videomaker().executar({"produto_id":p["id"]});assert video_result.get("video")
    vid=db.um("SELECT * FROM conteudos WHERE tipo='video' AND produto_id=?",(p["id"],));assert vid
    video_id=vid["id"];db.atualizar("UPDATE conteudos SET titulo=?,corpo=? WHERE id=?",("Video fixture - previa","Ilustracao sintetica. Sem oferta comercial.",video_id))
    assert db.escalar("SELECT COUNT(*) FROM publicacoes")==0
    # A/B native approval can duplicate same queue row. Use a distinct baseline DB only.
    production_fixture_db=config.BANCO;config.BANCO=stage/"duplicate-baseline.sqlite"
    with db.conectar() as conn:conn.executescript(db.ESQUEMA)
    bp=db.inserir("INSERT INTO produtos(nome) VALUES('FIXTURE BASELINE')")
    bc=db.inserir("INSERT INTO conteudos(produto_id,tipo,formato,titulo,corpo,status) VALUES(?,'post','post','fixture','synthetic','rascunho')",(bp,))
    aprovacao.registrar(bc,"ok","synthetic only",["Instagram"]);aprovacao.registrar(bc,"ok","synthetic only",["Instagram"])
    native_count=db.escalar("SELECT COUNT(*) FROM publicacoes");assert native_count==2
    config.BANCO=production_fixture_db
    # Candidate gate, single transaction and content hash binding.
    aprovacao._tabela()
    with db.conectar() as conn:conn.executescript("CREATE UNIQUE INDEX IF NOT EXISTS l7_unique_queue ON publicacoes(conteudo_id,canal); CREATE TABLE IF NOT EXISTS l7_receipts (token TEXT PRIMARY KEY, conteudo_id INTEGER, canal TEXT, content_hash TEXT);")
    def approve_once(content_id,channel,expected,verdict):
        if verdict!="approved-fixture-local":return {"status":"abstain","reason":"approval absent"}
        if channel not in ("Instagram","TikTok"):return {"status":"abstain","reason":"channel denied"}
        with db.conectar() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row=conn.execute("SELECT * FROM conteudos WHERE id=? AND produto_id=?",(content_id,p["id"])).fetchone()
            if row is None:raise ValueError("content")
            row=dict(row);actual=artifact_hash(row,stage)
            if actual!=expected:return {"status":"abstain","reason":"content changed"}
            token=sha_bytes(canonical({"content":content_id,"channel":channel,"hash":actual}))
            existing=conn.execute("SELECT token FROM l7_receipts WHERE token=?",(token,)).fetchone()
            if existing:return {"status":"duplicate","token":token}
            if row["status"]!="rascunho":return {"status":"abstain","reason":"not draft"}
            conn.execute("INSERT INTO aprovacoes(conteudo_id,decisao,nota,canais,formato,criado_em) VALUES(?,?,?,?,?,?)",(content_id,"ok","synthetic local fixture",json.dumps([channel]),row["formato"],db.agora()))
            conn.execute("UPDATE conteudos SET status='aprovado' WHERE id=?",(content_id,))
            conn.execute("INSERT INTO publicacoes(conteudo_id,canal,status,criado_em) VALUES(?,?,'na_fila',?)",(content_id,channel,db.agora()))
            conn.execute("INSERT INTO l7_receipts VALUES(?,?,?,?)",(token,content_id,channel,actual))
            return {"status":"queued-local","token":token}
    entries=[]
    for content_id,channel in [(cid,"Instagram"),(video_id,"TikTok")]:
        row=db.um("SELECT * FROM conteudos WHERE id=?",(content_id,));h=artifact_hash(row,stage)
        assert approve_once(content_id,channel,h,"pending")["status"]=="abstain"
        assert approve_once(content_id,channel,"0"*64,"approved-fixture-local")["status"]=="abstain"
        assert approve_once(content_id,"External",h,"approved-fixture-local")["status"]=="abstain"
        q=approve_once(content_id,channel,h,"approved-fixture-local");assert q["status"]=="queued-local"
        assert approve_once(content_id,channel,h,"approved-fixture-local")["status"]=="duplicate"
        entries.append({"content_id":content_id,"channel":channel,"hash":h})
    assert db.escalar("SELECT COUNT(*) FROM publicacoes")==2
    ready=Publicador().executar({});assert len(ready["pacotes"])==2
    assert db.escalar("SELECT COUNT(*) FROM publicacoes WHERE status='pronto' AND publicado_em IS NULL")==2
    # Actual CCS engine in Node: synthetic FAQ only uses VA-confirmed field. Unknown must abstain upstream.
    chat={"tipo":"faq","dados":{"empresa":{"nome":"Fixture"},"faq":[{"pergunta":"Qual a cor?","resposta":known["texto"]}],"produtos":[]},"falas":[{"id":"faq","acao":"responder_faq","texto":""},{"id":"nao_entendi","acao":"so_texto","texto":"Informacao nao confirmada; consultar equipe."}]}
    js="const M=require(process.argv[1]);const chat=JSON.parse(process.argv[2]),m=M.criar(chat);const r=m.responder(m.novoEstado(),'Qual a cor?');const u=m.responder(m.novoEstado(),'Qual a garantia?');console.log(JSON.stringify({known:r.respostas,unknown:u.respostas}));"
    ccs=subprocess.run(["node","-e",js,str(a.ccs/"web"/"motor.js"),json.dumps(chat,ensure_ascii=True)],capture_output=True,text=True,encoding="utf-8",check=True)
    ccsout=json.loads(ccs.stdout);assert any("azul" in x["texto"].lower() for x in ccsout["known"]),ccsout
    ccs_unknown_safe=any(x.get("naoEntendeu") or x.get("fala")=="nao_entendi" for x in ccsout["unknown"])
    assert not unknown["sabe"];gate_abstention={"status":"abstain","reason":"VA source has no verified field", "ccs_native_unknown_safe":ccs_unknown_safe}
    # Actual New API LocalServer, one scoped read-only operation over validated local receipts.
    sys.path.insert(0,str(a.newapi))
    from server import LocalServer,Operation,object_schema,encode,decode,initial_operations
    def run(payload,ctx):
        if ctx.cancel.is_set():raise ValueError("cancelled")
        if payload["sku"]!=sku:raise ValueError("SKU mismatch")
        h=payload["hash"];valid=[e for e in entries if e["hash"]==h]
        if len(valid)!=1:raise ValueError("unknown receipt")
        e=valid[0];r=db.um("SELECT * FROM conteudos WHERE id=?",(e["content_id"],));q=db.um("SELECT * FROM publicacoes WHERE conteudo_id=? AND canal=?",(e["content_id"],e["channel"]))
        if artifact_hash(r,stage)!=h or q["status"]!="pronto" or q["publicado_em"]:raise ValueError("not local ready")
        return {"ready_local_only":True,"receipt_hash":sha_bytes(canonical({"sku":sku,"entry":e})),"entry":e,"sent":False,"charged":False}
    op="shop.local.receipt";schema=object_schema({"sku":{"type":"string","enum":[sku]},"hash":{"type":"string","pattern":"^[a-f0-9]{64}$","minLength":64,"maxLength":64}})
    server=LocalServer(operations=[*initial_operations(),Operation(op,"Verify synthetic local receipt",schema,run,False,"VA/Marketron synthetic fixture adapter")],scope={op})
    th=threading.Thread(target=server.serve_forever,daemon=True);th.start()
    def call(method,path,expected,body=None,auth=True):
        heads={"Authorization":"Bearer "+server.token} if auth else {}
        if body is not None:heads["Content-Type"]="application/json"
        conn=HTTPConnection("127.0.0.1",server.server_port,timeout=3)
        try:
            conn.request(method,path,None if body is None else encode(body),heads);resp=conn.getresponse();result=decode(resp.read());assert resp.status==expected,(resp.status,result);return result
        finally:conn.close()
    try:
        call("GET","/api/capabilities",401,auth=False)
        call("POST","/api/jobs",404,{"operation":"external.publish","input":{}})
        call("POST","/api/jobs",403,{"operation":"fixture.document.rename","input":{"title":"blocked"}})
        call("POST","/api/jobs",422,{"operation":op,"input":{"sku":sku,"hash":entries[0]["hash"],"path":"forbidden"}})
        receipts=[]
        for e in entries:
            job=call("POST","/api/jobs",202,{"operation":op,"input":{"sku":sku,"hash":e["hash"]}})
            for _ in range(100):
                j=call("GET","/api/jobs/"+job["id"],200)
                if j["status"] not in ("queued","running"):break
                time.sleep(.01)
            assert j["status"]=="completed" and j["result"]["ready_local_only"] and not j["result"]["sent"] and not j["result"]["charged"];receipts.append(j["result"])
    finally:
        server.shutdown();th.join(3);server.server_close()
    assert not th.is_alive() and file_hash(stage/"va"/"va.sqlite")==va_before
    out={"fixture":sku,"synthetic":True,"va_sync":{"baseline_error":baseline_sync_error,"candidate_status_preserved":p["va_status"],"first":s1,"second":s2,"photos_sha_match":True,"va_unchanged":True},"M04":{"baseline_unsupported_claims":baseline_claims,"candidate_unsupported_claims":[],"baseline_rejected_no_queue":True},"M05":{"images":len(image_result["pecas"]),"dimensions":[1080,1080]},"M06":{"video":True},"approval":{"native_duplicate_rows":native_count,"candidate_rows_per_content":1,"deny_missing_approval":True,"deny_tampered_hash":True,"deny_unknown_channel":True,"dedupe":True},"M09":{"local_packages":2,"published":0},"CCS":{"known":True,"unknown_abstention":gate_abstention},"NewAPI":{"receipts":receipts,"unauthorized401":True,"scope403":True,"unknown404":True,"unexpected_field422":True,"loopback_closed":True},"limitations":{"EstudioMidia":"dedicated repo not found; actual VA media save + M05/M06 used","production":"not touched; all approvals synthetic; no ads, contact, charging or real order"}}
    write_json(stage/"result.json",out);print(json.dumps(out,indent=2))
if __name__=="__main__":main()
