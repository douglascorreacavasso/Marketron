"""L7-01 candidate: opt-in isolated synthetic catalogue, no external commerce."""
from __future__ import annotations
import base64,hashlib,json,os,re,sqlite3,threading,time,subprocess
from contextlib import closing
from pathlib import Path
from http.client import HTTPConnection
from . import db,produtos,aprovacao
from .. import config
from ..integracoes import va as va_bridge

SKU="L7-UI-FIXTURE-002"; CHANNEL="Instagram"; DRAFT_OP="shop.local.campaign.draft"; APPROVE_OP="shop.local.campaign.package"
STATE=None
LOCK=threading.RLock()
def sha(data):return hashlib.sha256(data).hexdigest()
def canonical(data):return json.dumps(data,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()
def digest(path):return sha(Path(path).read_bytes())
def active():return STATE is not None
def checked_output(raw):
    path=Path(raw).resolve()
    path.relative_to(config.DIR_SAIDAS.resolve())
    if not path.is_file():raise ValueError("Arquivo ausente")
    return path
def artefact(row):
    asset=checked_output(row["arquivo"])
    return sha(canonical({"id":row["id"],"campanha":row["campanha_id"],"canal":CHANNEL,"titulo":row["titulo"],"corpo":row["corpo"],"formato":row["formato"],"asset_sha256":digest(asset)}))
def status():
    row=db.um("SELECT * FROM l7_ui_state WHERE fixture=?",(SKU,))
    if not row:return {"phase":"empty","published":0,"charged":0}
    c=db.um("SELECT * FROM conteudos WHERE id=?",(row["content_id"],))
    path=checked_output(c["arquivo"]);url="/saida/"+path.relative_to(config.DIR_SAIDAS.resolve()).as_posix()
    out={"phase":row["phase"],"hash":row["draft_hash"],"content_id":c["id"],"campaign_id":c["campanha_id"],"title":c["titulo"],"body":c["corpo"],"media_url":url,"published":0,"charged":0,"channel":CHANNEL}
    if row["receipt"]:out["receipt"]=json.loads(row["receipt"])
    return out
def configure(stage,api,va_modules,ccs_path):
    global STATE
    if STATE is not None:raise ValueError("Já configurado")
    stage=Path(stage).resolve()
    if os.environ.get("MARKETRON_L701_FIXTURE")!="1" or not stage.is_dir() or (stage/"scope.txt").read_text(encoding="utf8")!="marketron-l701-synthetic-v2" or config.DIR_DADOS.resolve()!=stage/"marketron-data" or config.DIR_SAIDAS.resolve()!=stage/"marketron-output" or Path(os.environ.get("MARKETRON_VA","")).resolve()!=stage/"va"/"va.sqlite":raise ValueError("Perfil sintético obrigatório")
    from PIL import Image,ImageDraw
    from io import BytesIO
    # These are source modules from the pinned VA repo, not a production DB.
    Banco,midia,respostas=va_modules
    va_file=stage/"va"/"va.sqlite";va_file.parent.mkdir()
    sample=Image.new("RGB",(800,600),"#e6f1ed");d=ImageDraw.Draw(sample)
    d.rounded_rectangle((128,130,672,485),radius=30,fill="#27674e",outline="#184832",width=7)
    for x in (155,424):d.rounded_rectangle((x,166,x+220,448),radius=20,fill="#cae8d7",outline="#184832",width=5)
    d.text((140,515),"FIXTURE AUTORAL - NAO E OFERTA",fill="#173b2b")
    bio=BytesIO();sample.save(bio,format="PNG")
    rel=midia.salvar_arquivo(str(stage/"va"/"fotos"),SKU,"data:image/png;base64,"+base64.b64encode(bio.getvalue()).decode(),"verde.png")
    b=Banco(str(va_file))
    pid=b.inserir("produtos",{"sku":SKU,"titulo":"Organizador Verde FIXTURE","tipo":"outro","categoria":"organizador","marca":"FIXTURE AUTORAL","descricao":"Modelo geométrico verde com dois compartimentos, apenas ilustrativo.","atributos":{"cor":"verde"},"preco":0,"estoque":0,"fotos":[rel],"sites":[],"status":"ativo"})
    known=respostas.responder(b,"Qual a cor?",pid);unknown=respostas.responder(b,"Qual a garantia?",pid)
    assert known["sabe"] and "verde" in known["texto"].lower() and not unknown["sabe"]
    assert b.um("SELECT COUNT(*) AS n FROM clientes")["n"]==0
    b.con.commit();b.con.close()
    va_hash=digest(va_file)
    # Isolate native VA fallback to prevent accidentally reading any production DB.
    va_bridge.CAMINHOS_PADRAO=[]
    config.PECAS=[{**piece,"candidatos":[]} for piece in config.PECAS]
    db.inicializar(com_exemplo=False)
    assert va_bridge.caminho_banco()==va_file
    produtos.migrar();aprovacao._tabela()
    with closing(db.conectar()) as c:
        with c:
            c.executescript("CREATE UNIQUE INDEX IF NOT EXISTS l7_ui_queue_unique ON publicacoes(conteudo_id,canal); CREATE TABLE IF NOT EXISTS l7_ui_state(fixture TEXT PRIMARY KEY,content_id INTEGER,draft_hash TEXT,phase TEXT,receipt TEXT)")
    STATE={"stage":stage,"va_file":va_file,"va_hash":va_hash,"pid":pid,"photo":rel,"ccs":Path(ccs_path),"known":known["texto"],"unknown_abstain":not unknown["sabe"],"native_calls":[],"api":api}
    def draft_runner(payload,ctx):
        assert payload=={"fixture":SKU}
        with LOCK:
            if ctx.cancel.is_set():raise ValueError("cancelled")
            current=status()
            if current["phase"]!="empty":
                return {**current,"duplicate":True}
            assert digest(va_file)==va_hash
            assert db.escalar("SELECT COUNT(*) FROM campanhas")==0 and db.escalar("SELECT COUNT(*) FROM publicacoes")==0
            sync=produtos.sincronizar();assert sync["criados"]==1
            prod=db.um("SELECT * FROM produtos WHERE sku=?",(SKU,))
            assert prod["va_id"]==pid and prod["va_status"]=="ativo" and not prod["preco"] and not prod["estoque"]
            original=stage/"va"/"fotos"/rel;dest=config.DIR_FOTOS/rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(original.read_bytes());assert digest(dest)==digest(original)
            campaign=db.inserir("INSERT INTO campanhas(nome,produto_id,objetivo,status,nivel_automacao,orcamento,criado_em) VALUES(?,?,?,'planejada',0,0,?)",("Campanha sintética L7-01 R2",prod["id"],"Validação local sem oferta",db.agora()))
            from ..motores import m04_redator as M04,m05_designer as M05
            before=M04._carregar_frases;old_calls=M05.CHAMADAS
            try:
                M04._carregar_frases=lambda:{"aberturas":["Prévia do {produto}."],"beneficios":["tem cor verde","tem dois compartimentos","tem forma geométrica"],"provas":["ilustração sintética autoral"],"chamadas":["NÃO É OFERTA. Somente prévia local."],"hashtags":["#fixture","#simulacao","#rascunho"]}
                m=M04.Redator().executar({"produto_id":prod["id"],"campanha_id":campaign,"tipos":["post"],"quantidade":1,"canais":[CHANNEL]})
                cid=m["conteudos"][0]["id"]
                c=db.um("SELECT corpo FROM conteudos WHERE id=?",(cid,))
                body=c["corpo"].replace("Consulte o preço na loja.","Demonstração sem preço.")
                assert not any(t in body.lower() for t in ("garantia","rastrei","frete","nota fiscal","pronta entrega","compre"))
                db.atualizar("UPDATE conteudos SET titulo=?,corpo=? WHERE id=?",("Organizador verde — SIMULAÇÃO, NÃO À VENDA",body,cid))
                M05.CHAMADAS=["Prévia local"]
                img=M05.Designer().executar({"produto_id":prod["id"],"formatos":["feed"]})
                assert len(img["pecas"])==1
            finally:
                M04._carregar_frases=before;M05.CHAMADAS=old_calls
            c=db.um("SELECT * FROM conteudos WHERE id=?",(cid,));asset=checked_output(c["arquivo"])
            from PIL import Image,ImageDraw,ImageFont
            with Image.open(asset) as im:
                assert im.size==(1080,1080);im=im.convert("RGB")
                draw=ImageDraw.Draw(im);draw.rectangle((0,0,1080,62),fill="#102b21")
                try:font=ImageFont.truetype("arial.ttf",32)
                except OSError:font=ImageFont.load_default()
                draw.text((25,12),"SIMULACAO AUTORAL - NAO A VENDA",fill="#ffffff",font=font)
                # Remove native price, solicitation and malformed empty channel label in the local fixture only.
                draw.rectangle((0,810,1080,1080),fill="#102b21")
                draw.text((75,850),"PREVIA TECNICA | SEM PRECO",fill="#d3f5e2",font=font)
                draw.text((75,925),"LOCAL - NENHUM ENVIO",fill="#ffffff",font=font)
                water=asset.with_name("fixture-local.jpg");im.save(water,"JPEG",quality=92)
            db.atualizar("UPDATE conteudos SET arquivo=? WHERE id=?",(str(water),cid))
            c=db.um("SELECT * FROM conteudos WHERE id=?",(cid,));h=artefact(c)
            chat={"tipo":"faq","dados":{"empresa":{"nome":"Fixture"},"faq":[{"pergunta":"Qual a cor?","resposta":STATE["known"]}],"produtos":[]},"falas":[{"id":"faq","acao":"responder_faq","texto":""},{"id":"nao_entendi","acao":"so_texto","texto":"Informacao nao confirmada; consultar equipe."}]}
            js="const M=require(process.argv[1]);const m=M.criar(JSON.parse(process.argv[2]));console.log(JSON.stringify({known:m.responder(m.novoEstado(),'Qual a cor?').respostas,unknown:m.responder(m.novoEstado(),'Qual a garantia?').respostas}));"
            proc=subprocess.run(["node","-e",js,str(STATE["ccs"]),json.dumps(chat,ensure_ascii=True)],capture_output=True,text=True,encoding="utf8",timeout=8,check=True)
            cs=json.loads(proc.stdout);assert any("verde" in x["texto"].lower() for x in cs["known"]) and STATE["unknown_abstain"]
            with closing(db.conectar()) as conn:
                with conn:conn.execute("INSERT INTO l7_ui_state VALUES(?,?,?,'draft',NULL)",(SKU,cid,h))
            STATE["native_calls"].append({"operation":DRAFT_OP,"va_sync":sync,"M04":1,"M05":1,"image_dimensions":[1080,1080],"CCS_known":True,"unknown_abstain":True,"source_photo_match":True})
            assert db.escalar("SELECT COUNT(*) FROM publicacoes")==0 and digest(va_file)==va_hash
            return {**status(),"duplicate":False}
    def approve_runner(payload,ctx):
        with LOCK:
            if ctx.cancel.is_set():raise ValueError("cancelled")
            row=db.um("SELECT * FROM l7_ui_state WHERE fixture=?",(SKU,))
            if not row or payload["hash"]!=row["draft_hash"]:raise ValueError("hash de prévia recusado")
            c=db.um("SELECT * FROM conteudos WHERE id=?",(row["content_id"],));h=artefact(c)
            if h!=row["draft_hash"]:raise ValueError("conteúdo alterado após prévia")
            if row["phase"]=="ready-local":
                existing=json.loads(row["receipt"])
                q=db.um("SELECT * FROM publicacoes WHERE id=?",(existing["publication_id"],))
                _verify(q,c,h,expected=existing)
                return {**status(),"duplicate":True}
            with closing(db.conectar()) as conn:
                with conn:
                    conn.execute("BEGIN IMMEDIATE")
                    q=conn.execute("SELECT id FROM publicacoes WHERE conteudo_id=? AND canal=?",(c["id"],CHANNEL)).fetchone()
                    if not q:
                        if c["status"]!="rascunho":raise ValueError("rascunho inválido")
                        conn.execute("INSERT INTO aprovacoes(conteudo_id,decisao,nota,canais,formato,criado_em) VALUES(?,?,?,?,?,?)",(c["id"],"ok","CONFIRMAÇÃO SINTÉTICA LOCAL HASH "+h,json.dumps([CHANNEL]),c["formato"],db.agora()))
                        conn.execute("UPDATE conteudos SET status='aprovado' WHERE id=?",(c["id"],))
                        conn.execute("INSERT INTO publicacoes(conteudo_id,canal,status,criado_em) VALUES(?,?,'na_fila',?)",(c["id"],CHANNEL,db.agora()))
                    conn.execute("UPDATE l7_ui_state SET phase='queued-local' WHERE fixture=?",(SKU,))
            # Scope is exactly one synthetic publication; refuse other rows.
            assert db.escalar("SELECT COUNT(*) FROM publicacoes")==1
            from ..motores.m09_publicador import Publicador
            p=Publicador().executar({});assert len(p["pacotes"])==1
            q=db.um("SELECT * FROM publicacoes WHERE conteudo_id=? AND canal=?",(c["id"],CHANNEL));receipt=_verify(q,c,h)
            with closing(db.conectar()) as conn:
                with conn:conn.execute("UPDATE l7_ui_state SET phase='ready-local',receipt=? WHERE fixture=?",(json.dumps(receipt),SKU))
            STATE["native_calls"].append({"operation":APPROVE_OP,"M09":1,"local_package":True})
            assert digest(va_file)==va_hash and db.escalar("SELECT COUNT(*) FROM publicacoes WHERE publicado_em IS NOT NULL")==0
            return {**status(),"duplicate":False}
    def _verify(q,c,h,expected=None):
        assert q["status"]=="pronto" and not q["publicado_em"]
        folder=Path(q["resultado"].removeprefix("Pacote em ")).resolve();folder.relative_to(config.DIR_SAIDAS.resolve())
        mf=folder/"manifest.json";m=json.loads(mf.read_text(encoding="utf8"));asset=(folder/m["asset"]["file"]).resolve();asset.relative_to(folder)
        assert m["local_only"] and not m["sent"] and m["content_id"]==c["id"] and m["channel"]==CHANNEL
        assert digest(asset)==m["asset"]["sha256"]==digest(checked_output(c["arquivo"])) and digest(folder/"texto.txt")==m["text_sha256"] and (folder/"texto.txt").read_text(encoding="utf8")==c["corpo"]
        out={"publication_id":q["id"],"approval_hash":h,"manifest_sha256":digest(mf),"asset_sha256":digest(asset),"text_sha256":m["text_sha256"],"ready_local_only":True,"sent":False,"charged":False}
        if expected is not None and out!=expected:raise ValueError("recibo alterado")
        return out
    operations=[
        api.Operation(DRAFT_OP,"Draft synthetic local campaign",api.object_schema({"fixture":{"type":"string","enum":[SKU]}}),draft_runner,False,"fixed authored synthetic fixture"),
        api.Operation(APPROVE_OP,"Package preapproved local hash",api.object_schema({"fixture":{"type":"string","enum":[SKU]},"hash":{"type":"string","pattern":"^[a-f0-9]{64}$","minLength":64,"maxLength":64},"confirmed":{"type":"boolean","enum":[True]}}),approve_runner,False,"fixed authored synthetic local-only package")
    ]
    svr=api.LocalServer(0,operations=operations,scope=[x.id for x in operations]);t=threading.Thread(target=svr.serve_forever,daemon=True);t.start();STATE.update(server=svr,thread=t)
    return STATE
def api_call(method,url,body=None,authorized=True):
    if not active():raise ValueError("disabled")
    server=STATE["server"];headers={"Authorization":"Bearer "+server.token} if authorized else {}
    if body is not None:headers["Content-Type"]="application/json"
    conn=HTTPConnection("127.0.0.1",server.server_port,timeout=6)
    try:
        conn.request(method,url,None if body is None else canonical(body),headers);r=conn.getresponse();return r.status,json.loads(r.read())
    finally:conn.close()
def route(method,path,data):
    if not active():return (200,{"enabled":False}) if method=="GET" and path=="/api/l7-local/status" else (404,{"erro":"Candidato desativado"})
    if method=="GET" and path=="/api/l7-local/status":return 200,status()
    op=None
    if method=="POST" and path=="/api/l7-local/draft" and type(data) is dict and set(data)=={"confirmed"} and data["confirmed"] is True:op=DRAFT_OP;inp={"fixture":SKU}
    elif method=="POST" and path=="/api/l7-local/approve" and type(data) is dict and set(data)=={"hash","confirmed"} and data["confirmed"] is True and isinstance(data["hash"],str) and re.fullmatch("[a-f0-9]{64}",data["hash"]):op=APPROVE_OP;inp={"fixture":SKU,**data}
    if not op:return 422,{"erro":"Confirmação ou contrato inválido"}
    # Explicit UI operations are serialized by underlying New API job worker.
    s,j=api_call("POST","/api/jobs",{"operation":op,"input":inp})
    if s!=202:return s,{"erro":"New API recusou"}
    for _ in range(300):
        s,r=api_call("GET","/api/jobs/"+j["id"])
        if s!=200:break
        if r["status"]=="completed":return 200,{**r["result"],"job_id":j["id"]}
        if r["status"] not in ("queued","running"):return 409,{"erro":"New API recusou a ação; nenhuma publicação externa","job_id":j["id"]}
        time.sleep(.04)
    return 504,{"erro":"A operação ainda não foi comprovada"}
def close():
    if active():STATE["server"].shutdown();STATE["server"].server_close();STATE["thread"].join(3)
