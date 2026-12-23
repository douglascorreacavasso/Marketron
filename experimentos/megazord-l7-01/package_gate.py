import argparse,os,sys,json,hashlib,sqlite3,threading,time
from pathlib import Path
from http.client import HTTPConnection
p=argparse.ArgumentParser();p.add_argument("--stage",type=Path,required=True);p.add_argument("--marketron",type=Path,required=True);p.add_argument("--newapi",type=Path,required=True);a=p.parse_args();stage=a.stage.resolve()
os.environ["MARKETRON_DADOS"]=str(stage/"marketron-data");os.environ["MARKETRON_SAIDAS"]=str(stage/"marketron-output");sys.dont_write_bytecode=True;sys.path.insert(0,str(a.marketron))
from marketron import config
from marketron.core import db
import marketron.motores.m09_publicador as M09
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
old=db.consultar("SELECT * FROM publicacoes WHERE status='pronto'");assert len(old)==2
baseline=sum(len([f for f in Path(x["resultado"].removeprefix("Pacote em ")).iterdir() if f.suffix.lower() in ('.jpg','.png','.mp4')]) for x in old);assert baseline==0
source=Path(M09.__file__).read_text(encoding='utf-8')
begin=source.index('            imagem = publicacao["arquivo"]');end=source.index('            db.atualizar(\n',begin)
patch=Path(__file__).with_name("m09_fragment.txt").read_text(encoding="utf-8")
candidate=source[:begin]+patch+source[end:];candidate=candidate.replace("from pathlib import Path","from pathlib import Path\nimport hashlib,json,shutil")
exec(compile(candidate,"M09-local-package-candidate","exec"),M09.__dict__)
r=M09.Publicador().executar({});assert len(r["pacotes"])==2
entries=[]
for row in db.consultar("SELECT p.*,c.arquivo FROM publicacoes p JOIN conteudos c ON c.id=p.conteudo_id WHERE p.status='pronto'"):
    dir=Path(row["resultado"].removeprefix("Pacote em "));m=json.loads((dir/"manifest.json").read_text());asset=dir/m["asset"]["file"];assert asset.is_file() and sha(asset)==m["asset"]["sha256"]==sha(row["arquivo"]);assert m["local_only"] and not m["sent"]
    entries.append({"publication_id":row["id"],"media_sha256":sha(asset),"manifest_sha256":sha(dir/"manifest.json"),"kind":asset.suffix,"bytes":asset.stat().st_size})
# Negative out-of-scope fixture in separate DB and output, never reads external content.
origdb=config.BANCO;origout=config.DIR_SAIDAS;config.BANCO=stage/"package-negative.sqlite";config.DIR_SAIDAS=stage/"negative-output"
with db.conectar() as c:c.executescript(db.ESQUEMA)
pid=db.inserir("INSERT INTO produtos(nome) VALUES('fixture')")
cid=db.inserir("INSERT INTO conteudos(produto_id,tipo,titulo,corpo,arquivo,status) VALUES(?,'video','fixture','fixture',?,'aprovado')",(pid,str(stage/"result.json")))
qid=db.inserir("INSERT INTO publicacoes(conteudo_id,canal,status) VALUES(?,'TikTok','na_fila')",(cid,))
deny=M09.Publicador().executar({});assert db.um("SELECT status FROM publicacoes WHERE id=?",(qid,))["status"]=="bloqueado" and not deny["pacotes"]
config.BANCO=origdb;config.DIR_SAIDAS=origout
# Real New API verifies portable package manifest and files, not original content alone.
sys.path.insert(0,str(a.newapi));from server import LocalServer,Operation,object_schema,encode,decode
def check(payload,ctx):
    row=db.um("SELECT resultado,status,publicado_em FROM publicacoes WHERE id=?",(payload["publication_id"],))
    if not row or row["status"]!="pronto" or row["publicado_em"]:raise ValueError("not ready")
    dir=Path(row["resultado"].removeprefix("Pacote em ")).resolve();dir.relative_to(config.DIR_SAIDAS.resolve())
    mf=dir/"manifest.json";m=json.loads(mf.read_text());asset=dir/m["asset"]["file"];asset.resolve().relative_to(dir)
    if sha(mf)!=payload["manifest_sha256"] or sha(asset)!=m["asset"]["sha256"]:raise ValueError("integrity")
    return {"verified_portable_package":True,"manifest_sha256":sha(mf),"asset_sha256":sha(asset),"sent":False,"charged":False}
op="shop.local.package.verify";schema=object_schema({"publication_id":{"type":"integer","minimum":1,"maximum":100},"manifest_sha256":{"type":"string","pattern":"^[a-f0-9]{64}$","minLength":64,"maxLength":64}})
sv=LocalServer(operations=[Operation(op,"Verify portable local package",schema,check,False,"Marketron M09 local synthetic candidate")],scope={op});t=threading.Thread(target=sv.serve_forever,daemon=True);t.start()
def job(payload):
    def call(method,url,body=None):
        c=HTTPConnection("127.0.0.1",sv.server_port,timeout=3)
        try:
            c.request(method,url,None if body is None else encode(body),{"Authorization":"Bearer "+sv.token,"Content-Type":"application/json"});r=c.getresponse();return decode(r.read())
        finally:c.close()
    j=call("POST","/api/jobs",{"operation":op,"input":payload})
    for _ in range(100):
        x=call("GET","/api/jobs/"+j["id"])
        if x["status"] not in ("queued","running"):return x
        time.sleep(.01)
    raise ValueError("timeout")
try:
    for e in entries:
        j=job({"publication_id":e["publication_id"],"manifest_sha256":e["manifest_sha256"]});assert j["status"]=="completed" and j["result"]["verified_portable_package"]
    bad=job({"publication_id":entries[0]["publication_id"],"manifest_sha256":"0"*64});assert bad["status"]=="failed"
finally:
    sv.shutdown();t.join(3);sv.server_close()
assert not t.is_alive()
result={"baseline_media_files":baseline,"candidate_assets":entries,"portable_packages":len(entries),"negative_outside_path_blocked":True,"real_api_portable_receipts":2,"tampered_manifest_rejected":True,"published":0,"charged":0}
(stage/"package-result.json").write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
