"""Run the actual Marketron UI in an isolated, local-only stage."""
import os,sys,pathlib,json,subprocess,hashlib,sqlite3,threading
from contextlib import closing
W=pathlib.Path(__file__).resolve().parent
ROOT=W.parent.parent
# Supply explicit paths via environment or use this single E: QA workspace layout.
STAGE=pathlib.Path(os.environ.get("L701_TEST_STAGE",str(ROOT.parent/"proof-r2-ui"))).resolve()
CANDIDATE=ROOT
VA_ROOT=pathlib.Path(os.environ.get("L701_VA_ROOT",str(ROOT.parent/"va"/"PROGRAMA_V1")))
CCS=pathlib.Path(os.environ.get("L701_CCS_JS",str(ROOT.parent/"ccs"/"PROGRAMA_V1"/"web"/"motor.js")))
API_ROOT=pathlib.Path(os.environ.get("L701_NEWAPI_ROOT",str(ROOT.parent/"newapi"/"programa"/"candidato")))
ELECTRON=pathlib.Path(os.environ.get("L701_ELECTRON",r"E:\L7-02-RIP-CONTROLLER-R2-20261223\electron\electron.exe"))
assert not STAGE.exists() and CANDIDATE.joinpath("marketron","core","l7_controller.py").is_file()
STAGE.mkdir();(STAGE/"scope.txt").write_text("marketron-l701-synthetic-v2",encoding="utf8")
sys.dont_write_bytecode=True
os.environ.update(MARKETRON_L701_FIXTURE="1",MARKETRON_DADOS=str(STAGE/"marketron-data"),MARKETRON_SAIDAS=str(STAGE/"marketron-output"),MARKETRON_VA=str(STAGE/"va"/"va.sqlite"),OMP_NUM_THREADS="2",OPENBLAS_NUM_THREADS="2")
sys.path.insert(0,str(VA_ROOT));sys.path.insert(0,str(CANDIDATE));sys.path.insert(0,str(API_ROOT))
from server import LocalServer
import server as api
from va.banco import Banco
from va import midia,respostas
from marketron.core import l7_controller as ctl,db
from marketron.core.servidor import iniciar_em_segundo_plano
state=ctl.configure(STAGE,api,(Banco,midia,respostas),CCS)
sv,th=iniciar_em_segundo_plano(0)
try:
    negatives=[]
    a=ctl.api_call("GET","/api/capabilities",authorized=False)[0];assert a==401;negatives.append("missing bearer 401")
    a=ctl.api_call("POST","/api/jobs",{"operation":"external.publish","input":{}})[0];assert a==404;negatives.append("external.publish absent 404")
    a=ctl.api_call("POST","/api/jobs",{"operation":ctl.DRAFT_OP,"input":{"fixture":ctl.SKU,"path":"forbidden"}})[0];assert a==422;negatives.append("extra field 422")
    env=dict(os.environ,L701_TEST_STAGE=str(STAGE),L701_MARKETRON_PORT=str(sv.server_port))
    p=subprocess.run([str(ELECTRON),str(W/"ui-test.cjs"),"--disable-gpu"],env=env,cwd=STAGE,capture_output=True,text=True,encoding="utf8",errors="replace",timeout=90)
    print(p.stdout);print(p.stderr[:2000]);assert p.returncode==0,p.returncode
    ui=json.loads((STAGE/"ui-proof.json").read_text(encoding="utf8"))
    counts={k:db.escalar("SELECT COUNT(*) FROM "+k) for k in ("produtos","campanhas","conteudos","publicacoes","aprovacoes","contatos")}
    assert counts=={"produtos":1,"campanhas":1,"conteudos":1,"publicacoes":1,"aprovacoes":1,"contatos":0},counts
    assert db.escalar("SELECT COUNT(*) FROM publicacoes WHERE status='pronto' AND publicado_em IS NULL")==1
    assert db.escalar("SELECT COUNT(*) FROM campanhas WHERE orcamento=0 AND nivel_automacao=0 AND status='planejada'")==1
    assert ctl.digest(state["va_file"])==state["va_hash"] and len(state["native_calls"])==2
    with closing(sqlite3.connect(f"file:{state['va_file'].as_posix()}?mode=ro",uri=True)) as c:assert c.execute("SELECT COUNT(*) FROM clientes").fetchone()[0]==0
    _,events=ctl.api_call("GET","/api/events")
    seq=[e["event"] for e in events["events"]];assert seq.count("completed")==4 and seq.count("failed")==2,seq
    proof={"schema":"marketron.l7-01.native-ui-proof.v2","fixture":ctl.SKU,"ui":ui,"negative_api":negatives,"native_calls":state["native_calls"],"events":seq,"database_counts":counts,"va_hash_preserved":True,"published":0,"charged":0,"scope":"actual Marketron catalogue HTML/JS + native Python server -> authenticated New API closed ops -> VA/Marketron M04/M05/CCS/M09 -> local package; one fixed synthetic fixture; no production, no commerce, no external publish or charge"}
    (STAGE/"proof.json").write_bytes(ctl.canonical(proof));print("PASS",ctl.digest(STAGE/"proof.json"))
finally:
    sv.shutdown();sv.server_close();th.join(3);ctl.close()
