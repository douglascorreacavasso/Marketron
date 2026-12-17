"""Executa módulos reais de seis auxiliares; relatório limita conclusões à evidência."""
import sys,json,importlib.util,subprocess,traceback
from pathlib import Path
from collections import Counter
from PIL import Image
import numpy as np
import cv2
R=Path(sys.argv[1]).resolve();O=R/"evidencia";O.mkdir(exist_ok=True)
def load(name,path):
    s=importlib.util.spec_from_file_location(name,R/path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def write(name,d):(O/name).write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8")
report={"modulos":{},"telas":{},"padroes_layout":{},"limite":"Capturas reais em Linux virtual; sem reconstrução física 3D ou homologação Windows. Comparação CIS com si mesma é controle de medição, não aprovação visual."}
def attempt(name,fn):
    try:report["modulos"][name]={"estado":"executado","resultado":fn()}
    except Exception:report["modulos"][name]={"estado":"falhou","erro":traceback.format_exc()}
cis=load("cis","cis/comparar_capturas.py")
oc=load("oc","ocrota/programa/motores/contour_observation.py")
vo=load("vo","votra/votra/optics.py")
mrc=load("mrc","mrc/programa/ferramentas/pattern_refinement.py")
rip=load("rip","rip/scripts/auditar_protocolos.py")
sys.path.insert(0,str(R/"ota"))
from ota.surface_observation import inspect_surface
for app in ("pesquisador","criador","publicador","analista","foton","marketron"):
    path=O/(app+".png")
    if not path.exists():continue
    rgb=np.asarray(Image.open(path).convert("RGB"));h,w=rgb.shape[:2]
    # Native ROI, explicitly classified as a UI surface, not physical material.
    roi=[0,0,min(w,256),min(h,256)]
    _,ota=inspect_surface(rgb,roi,confirmed=True)
    patch=np.ascontiguousarray(rgb[:min(h,256),:min(w,256)])
    shape=oc.observe_shape(patch,mode="plane")
    gray=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY).astype(np.float32)/255
    detail=mrc.detail(gray,np.ones(gray.shape,bool))
    same=cis.comparar(path,path)
    report["telas"][app]={"CIS_controle_mae":same["mae_rgb_0_255"],"OTA_roi":ota,
        "OCROTA":{"segmentation":shape["segmentation"],"depth_kind":shape["depth_kind"]},
        "VOTRA":vo.localized_optical_quality(rgb),"MRC":{k:v for k,v in detail.items() if k not in ("fine","middle")},
        "RIP":rip.audit(R/("gerente" if app=="marketron" else app),"desktop")}
counts=Counter()
for p in O.glob("*-layout.json"):
    for screen in json.loads(p.read_text(encoding="utf-8")):
        flags=[w for w in screen["widgets"] if w["clipped"] or w["compressed"]]
        report["padroes_layout"][screen["screen"]]=flags
        for f in flags:counts[f["class"]]+=1
report["recorrencia"]=dict(counts)
def studio():
    raw=O/"marketron-dom.json"
    if not raw.exists():raise ValueError("DOM ausente")
    js="const fs=require('fs'),c=require(process.argv[1]),core=require(process.argv[2]);const p=c.preview(JSON.parse(fs.readFileSync(process.argv[3],'utf8')));fs.writeFileSync(process.argv[4],JSON.stringify(p,null,2));const html=core.exportHtml(p.cells);fs.writeFileSync(process.argv[5],typeof html==='string'?html:JSON.stringify(html));"
    subprocess.run(["node","-e",js,str(R/"ripstudio/src/core/webcapture.js"),str(R/"ripstudio/src/core/core.js"),str(raw),str(O/"ripstudio-celulas.json"),str(O/"ripstudio-reconstrucao.html")],check=True)
    return {"celulas":len(json.loads((O/"ripstudio-celulas.json").read_text())["cells"]),"limite":"reconstrução geométrica de células, não aplicativo funcional"}
attempt("RIP Studio",studio)
for name in ("CIS","OTA","OCROTA","VOTRA","MRC","RIP"):
    report["modulos"][name]={"estado":"executado" if report["telas"] else "sem_captura","telas":len(report["telas"])}
anterior=R/"anterior/documentos/capturas/rodada-visual"
comparacoes={}
for novo in sorted(O.glob("*.png")):
    velho=anterior/novo.name
    if velho.exists() and novo.name!="fixture-foton.png":
        with Image.open(velho) as x,Image.open(novo) as y:
            same=x.size==y.size
        if same:
            d=cis.salvar(velho,novo,O/(novo.stem+"-diferencas.json"),O/(novo.stem+"-diferencas.png"))
            comparacoes[novo.name]={"estado":"comparado","mae_rgb":d["mae_rgb_0_255"],"pixels_diferentes_pct":d["pixels_diferentes_pct"]}
        else:comparacoes[novo.name]={"estado":"dimensoes_diferentes_sem_redimensionar"}
report["comparacoes_cis"]=comparacoes
report["limite"]+=" Diferença entre temas não mede melhoria; aceite exige controles e revisão."
write("auditoria.json",report)
print("Capturas avaliadas:",len(report["telas"]),"Padrões:",dict(counts))
