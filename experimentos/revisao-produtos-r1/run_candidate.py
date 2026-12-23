"""Isolated Marketron candidate runner; no VA production writes or publication."""
import argparse, os, sys, hashlib, json, html, shutil, subprocess
from pathlib import Path
from collections import Counter
from PIL import Image,ImageDraw,ImageFont
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1<<20),b''):h.update(chunk)
    return h.hexdigest()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,required=True);ap.add_argument('--repo',type=Path,required=True);ap.add_argument('--stage',type=Path,required=True);ap.add_argument('--selection',type=Path,required=True);a=ap.parse_args()
    if a.stage.exists() and any(a.stage.iterdir()):raise ValueError('stage must be empty')
    a.stage.mkdir(parents=True,exist_ok=True)
    os.environ['MARKETRON_DADOS']=str(a.stage/'data');os.environ['MARKETRON_SAIDAS']=str(a.stage/'outputs')
    sys.dont_write_bytecode=True;sys.path.insert(0,str(a.repo))
    from marketron import config
    from marketron.core import db
    from marketron.motores.m05_designer import montar_anuncio
    from marketron.motores.m06_videomaker import Videomaker
    selection=json.loads(a.selection.read_text(encoding='utf-8-sig'))
    if not selection:raise ValueError('selection empty')
    inventory=[]
    for p in sorted(a.source.rglob('*')):
        if p.is_file():inventory.append({'path':p.relative_to(a.source).as_posix(),'bytes':p.stat().st_size,'ext':p.suffix.lower(),'status':'metadata_only_unreviewed'})
    selected=set()
    for item in selection:
        item['evidence']=[]
        for rel in item.pop('files'):
            p=(a.source/rel).resolve();p.relative_to(a.source.resolve())
            if p.suffix.lower() not in ('.png','.jpg','.jpeg','.avif'):raise ValueError('image only')
            h=digest(p);selected.add(p.relative_to(a.source.resolve()).as_posix())
            item['evidence'].append({'source':p.relative_to(a.source.resolve()).as_posix(),'sha256':h})
            dest=config.DIR_FOTOS/(h+p.suffix.lower());dest.parent.mkdir(parents=True,exist_ok=True)
            with Image.open(p) as im:im.convert('RGB').save(dest,format='PNG' if p.suffix.lower()=='.png' else 'JPEG')
            item['evidence'][-1]['preview']=dest.relative_to(a.stage).as_posix()
        item['price']=None;item['stock']=None;item['sku']=None;item['approval']='pending';item['published']=False
    for row in inventory:
        if row['path'] in selected:row['status']='selected_visual_review'
    (a.stage/'inventory.json').write_text(json.dumps(inventory,ensure_ascii=False,indent=2),encoding='utf-8')
    with db.conectar() as conn:conn.executescript(db.ESQUEMA)
    drafts=a.stage/'drafts';drafts.mkdir()
    for item in selection:
        photos=[Path(e['preview']).name for e in item['evidence']]
        prod={'nome':item['name'],'marca':'PREVIA - IMAGEM IA' if item['provenance']=='AI' else 'PREVIA - FOTO FORNECIDA','fotos_lista':photos,'preco':0,'preco_promocional':0}
        item['drafts']=[]
        for fmt in config.FORMATOS_ANUNCIO:
            dest=drafts/(item['id']+'-'+fmt+'.jpg');im=montar_anuncio(prod,fmt,51,0);im.save(dest,quality=91)
            assert im.size==(config.FORMATOS_ANUNCIO[fmt]['largura'],config.FORMATOS_ANUNCIO[fmt]['altura'])
            item['drafts'].append({'format':fmt,'platform':config.FORMATOS_ANUNCIO[fmt]['plataformas'],'path':dest.relative_to(a.stage).as_posix(),'dimensions':list(im.size)})
        if item['provenance']=='photo':
            # stage-only SQLite row; no live catalog or publication
            ident=db.inserir("INSERT INTO produtos(nome,marca,preco,preco_promocional,estoque,fotos,origem) VALUES(?,?,?,?,?,?,?)",(prod['nome'],prod['marca'],0,0,0,json.dumps(photos),'private_candidate'))
            result=Videomaker().executar({'produto_id':ident})
            if result.get('video'):
                video=Path(result['video']);item['video']=video.relative_to(a.stage).as_posix()
                ffprobe=shutil.which('ffprobe')
                if ffprobe:
                    p=subprocess.run([ffprobe,'-v','error','-select_streams','v:0','-show_entries','stream=width,height,codec_name:format=duration','-of','json',str(video)],capture_output=True,text=True,check=True)
                    item['video_probe']=json.loads(p.stdout)
    assert db.escalar('SELECT COUNT(*) FROM publicacoes')==0
    (a.stage/'catalog.json').write_text(json.dumps(selection,ensure_ascii=False,indent=2),encoding='utf-8')
    summary={'file_count':len(inventory),'extensions':dict(Counter(x['ext'] for x in inventory)),'selected_images':len(selected),'unreviewed':len(inventory)-len(selected),'candidates':len(selection),'draft_images':sum(len(x['drafts']) for x in selection),'videos':sum(bool(x.get('video')) for x in selection),'publications':0}
    (a.stage/'result.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    payload=json.dumps(selection,ensure_ascii=False).replace('<','\\u003c')
    portal=PORTAL.replace('/*CATALOG*/[]',payload)
    (a.stage/'feedback.html').write_text(portal,encoding='utf-8')
    print(json.dumps(summary))
PORTAL="""<!doctype html><html lang=pt-BR><meta charset=utf-8><title>Marketron | Revisao privada</title><style>body{font:16px system-ui;background:#0b1424;color:#e9f2ff;padding:24px}article{border:1px solid #2b5b8c;background:#162944;margin:20px 0;padding:16px;border-radius:12px}figure{display:inline-block;width:200px;margin:7px;vertical-align:top}img{width:200px;height:220px;object-fit:contain;background:#09121f}textarea{display:block;width:95%;height:65px;background:#213955;color:white}select,button{background:#2b5783;color:white;padding:8px}a{color:#72deff}.danger{color:#fbd274}video{max-height:360px;display:block}</style><h1>Marketron | Laboratorio de anuncios</h1><p class=danger>Privado, rascunhos. Nenhuma publicacao, estoque ou preco confirmado. IA ilustrativa nao comprova identidade do produto.</p><div id=list></div><button id=export>Exportar pareceres em JSON</button><script>const rows=/*CATALOG*/[];const list=document.querySelector('#list');function el(tag,t){const e=document.createElement(tag);if(t)e.textContent=t;return e}for(const x of rows){const a=el('article');a.append(el('h2',x.name),el('p',x.provenance+' | '+x.confidence+' | '+x.details),el('p','Preco/estoque/SKU: desconhecidos.'));if(x.official){let l=el('a','Referencia oficial');l.href=x.official;l.target='_blank';a.append(l)}for(const p of [...x.evidence.map(e=>({path:e.preview,format:'Referencia'})),...x.drafts]){let f=el('figure'),i=el('img');i.src=p.path;f.append(i,el('figcaption',p.format+' '+(p.platform||'')));a.append(f)}if(x.video){let v=el('video');v.src=x.video;v.controls=true;a.append(v)}let t=el('p',x.caption);a.append(t);let select=el('select');select.id=x.id+'-verdict';for(const v of ['pendente','aprovado visualmente','reprovar','revisar'])select.append(new Option(v,v));let note=el('textarea');note.id=x.id+'-note';note.placeholder='Ajuste especifico do item';a.append(select,note);list.append(a)}document.querySelector('#export').onclick=()=>{const items=rows.map(x=>({id:x.id,referenceHashes:x.evidence.map(e=>e.sha256),verdict:document.getElementById(x.id+'-verdict').value,note:document.getElementById(x.id+'-note').value}));const data={schema:'marketron-feedback-v1',items,publishAuthorized:false,trainingApplied:false};let a=el('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));a.download='marketron-feedback.json';a.click()};</script></html>"""
if __name__=='__main__':main()