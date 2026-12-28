"""CAIN R24 fallback for M04 local draft diversity, no external action."""
import hashlib,json,math,os,sqlite3,subprocess
from contextlib import closing
from pathlib import Path
from . import db
from .util import similaridade

ENGINE=Path(__file__).resolve().parent.parent/'cain24'
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def call(script,payload):
    p=subprocess.run([os.environ.get('CAIN_NODE','node'),str(ENGINE/script)],input=json.dumps(payload,ensure_ascii=False),encoding='utf8',capture_output=True,timeout=8,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if p.returncode:raise ValueError('CAIN indisponivel')
    out=json.loads(p.stdout)
    if not out.get('ok'):raise ValueError('CAIN recusou')
    return out
def connect():
    p=db.config.DIR_DADOS/'cain24';p.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(p/'experience.sqlite')
    c.execute('CREATE TABLE IF NOT EXISTS graph(project TEXT PRIMARY KEY,state TEXT NOT NULL)')
    c.execute('CREATE TABLE IF NOT EXISTS receipts(receipt TEXT PRIMARY KEY,project TEXT,source TEXT,style TEXT,conteudo_id INTEGER,original_max REAL,verdict TEXT)')
    return c
def state(c,project):
    row=c.execute('SELECT state FROM graph WHERE project=?',(project,)).fetchone()
    return json.loads(row[0]) if row else None
def fields(p):
    out={}
    for key,label in [('nome','Produto'),('descricao','Descrição cadastrada'),('marca','Marca'),('categoria','Categoria'),('sku','Código cadastrado')]:
        v=p.get(key)
        if isinstance(v,str) and v.strip() and len(v.strip())<=1000:out[label]=v.strip()
    if 'Produto' not in out:return {}
    try:
        price,promo=float(p.get('preco') or 0),float(p.get('preco_promocional') or 0)
        money=lambda v:'R$ '+f'{v:,.2f}'.replace(',','X').replace('.',',').replace('X','.')
        if math.isfinite(price) and price>0:
            out['Preço cadastrado']=money(price)
            if math.isfinite(promo) and 0<promo<price:out['Preço promocional cadastrado']=money(promo)
    except (TypeError,ValueError):pass
    return out
def act(id,requires,assign):
    return {'id':id,'role':id,'requires':requires,'delta':[],'assign':assign}
def render(f,order,style):
    pairs=list(f.items())
    if style=='qa':
        body='\n\n'.join(f'{label}?\n{value}' for label,value in (pairs[i] for i in order))
    elif style=='ficha':
        body='Ficha do produto\n'+'\n'.join(f'• {label}: {value}' for label,value in (pairs[i] for i in order))
    else:
        body='Dados cadastrados\n\n'+'\n\n'.join(f'[{label}]\n{value}' for label,value in (pairs[i] for i in order))
    return {'titulo':f['Produto']+' — '+('Perguntas e respostas' if style=='qa' else 'Ficha do produto'),'corpo':body+'\n\nConfira as informações cadastradas.'}
def propor(produto,tipo,anteriores):
    f=fields(produto)
    if len(f)<2:return None
    project=digest(['Marketron',produto['id']]);source='redator:'+str(tipo)
    styles=['qa','ficha','card']
    try:
        with closing(connect()) as c,c:
            g=state(c,project)
            if g:
                rank=call('ccs-graph.cjs',{'action':'rank','project':project,'source':source,'state':g})['ranking']
                order=[x['destino'] for x in rank if x['acertos']>x['erros']]
                styles.sort(key=lambda v:order.index(v) if v in order else 100)
        n=len(f)
        actions=[act('style_'+str(i),[[0,0,0]],[[0,i+1]]) for i in range(len(styles))]
        actions.extend(act('fact_'+str(i),[[0,1,len(styles)],[i+1,0,0]],[[i+1,1]]) for i in range(n))
        alternatives=[]
        for i,style in enumerate(styles):
            target=[[0,i+1,i+1]]+[[j+1,1,1] for j in range(n)]
            q={'version':3,'goal':'plan','id':'m04-'+digest([tipo,style,list(f)])[:16],'context':{'domain':'marketron-draft','initial':[0]*(n+1),'limits':[len(styles)]+[1]*n,'target':target,'actions':actions,'horizon':16},'constraints':{'budget':1024,'alternatives':1}}
            r=call('bridge-r24.cjs',{'action':'request','request':q})['result']
            if type(r.get('used')) is not int or not 0<=r['used']<=1024:continue
            for a in r.get('alternatives',[]):
                path=a.get('path',[])
                if len(path)!=n+1 or path[0]!='style_'+str(i) or a.get('state')!=[i+1]+[1]*n:continue
                # Each fact is consumed once, only after choosing one format; replay proof.
                if any(not isinstance(x,str) or not x.startswith('fact_') for x in path[1:]):continue
                order=[int(x[5:]) for x in path[1:]]
                if set(order)!=set(range(n)) or len(order)!=n:continue
                material=render(f,order,style)
                if not all(v in material['corpo'] for v in f.values()):continue
                score=max((similaridade(material['corpo'],old) for old in anteriores),default=0)
                if score>=0.8 or len(material['corpo'])>3000:continue
                meta={'project':project,'source':source,'style':style,'proof':'all supplied fields + replay + Jaccard <0.8','max_similarity':score,'used':r['used'],'engine':'R24','route':r.get('route'),'receipt':digest([project,source,style,path,digest(f)])}
                material['cain24']=meta;alternatives.append(material)
        # Use evidence-backed styles first; within a style, no quality claim beyond proof.
        return alternatives[0] if alternatives else None
    except (OSError,ValueError,sqlite3.Error,subprocess.TimeoutExpired):return None
def registrar(material,conteudo_id):
    """Evidence retained only after the draft has been saved. This is not campaign efficacy."""
    m=material['cain24'];project=m['project']
    try:
        with closing(connect()) as c,c:
            receipt=digest([m['receipt'],conteudo_id])
            if c.execute('SELECT 1 FROM receipts WHERE receipt=?',(receipt,)).fetchone():return True
            g=call('ccs-graph.cjs',{'action':'learn','project':project,'state':state(c,project),'source':m['source'],'target':m['style'],'receipt':receipt,'accepted':True})
            c.execute('INSERT OR REPLACE INTO graph VALUES (?,?)',(project,json.dumps(g['state'])))
            c.execute('INSERT INTO receipts VALUES (?,?,?,?,?,?,?)',(receipt,project,m['source'],m['style'],conteudo_id,m['max_similarity'],'verified_local_structure_not_marketing'))
            return True
    except (OSError,ValueError,sqlite3.Error,subprocess.TimeoutExpired):return False
