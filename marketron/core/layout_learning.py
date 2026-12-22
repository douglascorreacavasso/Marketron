"""Opt-in local learning about rendering checks, never about people or ads."""
from contextlib import closing
import json

MODES=('equilibrada','texto','foto')
CAP=512
MIN_CONTEXT=3

def contexto(p,formato):
    # No content is stored; only geometry and bin of required layout space.
    sizes=[len(str(p.get(k) or '')) for k in ('nome','marca','slogan','cta')]
    n=sizes[0]+sizes[1]+sizes[2]+sizes[3]
    return json.dumps([formato,min(6,n//30),bool(p.get('exibir_preco',True)),
                       bool(p.get('fotos_lista')),bool(p.get('paleta_anuncio'))],separators=(',',':'))

def auditar(p,formato,render):
    result={}
    for mode in MODES:
        with render({**p,'composicao':mode},formato,7,0) as image:
            audit=image.info.get('auditoria_visual')
            if not isinstance(audit,dict) or audit.get('estado') not in ('ok','revisar'):
                raise ValueError('Auditoria técnica incompleta')
            result[mode]=audit['estado']=='ok'
    return result

class LayoutLearning:
    def __init__(self,rede):
        self.rede=rede
        with closing(rede.conectar()) as db,db:
            db.execute('''CREATE TABLE IF NOT EXISTS layout_qa_v1(
                project_hash TEXT NOT NULL, context TEXT NOT NULL, results TEXT NOT NULL,
                PRIMARY KEY(project_hash,context))''')

    def record(self,project,context,results):
        if set(results)!=set(MODES) or any(type(v)!=bool for v in results.values()):
            raise ValueError('Ajuste só aceita resultados completos da auditoria')
        key=self.rede._hash(['layout-qa-v1',int(project)])
        body=json.dumps(results,sort_keys=True,separators=(',',':'))
        with closing(self.rede.conectar()) as db,db:
            db.execute('BEGIN IMMEDIATE')
            inserted=db.execute('INSERT OR IGNORE INTO layout_qa_v1 VALUES (?,?,?)',(key,context,body)).rowcount
            count=db.execute('SELECT COUNT(*) FROM layout_qa_v1').fetchone()[0]
            if count>CAP:db.execute('DELETE FROM layout_qa_v1 WHERE rowid IN (SELECT rowid FROM layout_qa_v1 ORDER BY rowid LIMIT ?)',(count-CAP,))
        if not inserted:return None
        return self.rede.observar('layout-qa-v1',context,results,'observed',
                                   chamada_id=self.rede._hash([key,context,results]))

    def recommend(self,project,context,baseline):
        key=self.rede._hash(['layout-qa-v1',int(project)])
        with closing(self.rede.conectar()) as db,db:
            data=[json.loads(r[0]) for r in db.execute(
                'SELECT results FROM layout_qa_v1 WHERE context=? AND project_hash<>?',(context,key))]
        n=len(data)
        if n<MIN_CONTEXT:return {'estado':'sem_suporte','composicao':baseline,'suporte':n}
        counts={m:sum(r[m] for r in data) for m in MODES}
        best=max(MODES,key=lambda m:(counts[m],m==baseline))
        uplift=(counts[best]-counts[baseline])/(n+2)
        # Keep the user's draft choice unless there is meaningful paired evidence.
        if counts[best]<2 or uplift<.15:
            return {'estado':'manter','composicao':baseline,'suporte':n}
        return {'estado':'sugestao_tecnica','composicao':best,'suporte':n,
                'frequencia_suavizada':(counts[best]+1)/(n+2),
                'aviso':'Comparação técnica local; renderize e confira antes de usar.'}
