import tempfile,unittest,sqlite3,json
from contextlib import closing,ExitStack
from pathlib import Path
from unittest.mock import patch
from marketron import config
from marketron.core import db,cain24_drafts
from marketron.core.guarda import Guarda
from marketron.core.util import similaridade
from marketron.motores.m04_redator import Redator

class CAIN24M04(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(ignore_cleanup_errors=True);d=Path(self.tmp.name);self.stack=ExitStack()
  for key,value in {'DIR_DADOS':d/'dados','DIR_SAIDAS':d/'saidas','DIR_FOTOS':d/'dados'/'fotos','BANCO':d/'dados'/'marketron.db'}.items():self.stack.enter_context(patch.object(config,key,value))
  db.inicializar(com_exemplo=False);Guarda.retomar()
  self.pid=db.inserir("INSERT INTO produtos(nome,descricao,marca,categoria,sku,preco,preco_promocional,origem,criado_em) VALUES (?,?,?,?,?,?,?,?,?)",('Caneca','Material vidro transparente','Exemplo','Utensilios domesticos','QA-500',25,20,'local',db.agora()))
  self.prod=db.um("SELECT * FROM produtos WHERE id=?",(self.pid,));self.m=Redator()
 def tearDown(self):self.stack.close();self.tmp.cleanup()
 def history(self,extra=False):
  for i in range(0,60,10):
   r=self.m._gerar(self.prod,'post',i)
   db.inserir("INSERT INTO conteudos(produto_id,tipo,titulo,corpo,status,criado_em) VALUES (?,?,?,?,?,?)",(self.pid,'post',r['titulo'],r['corpo'],'rascunho',db.agora()))
  if extra:
   f=cain24_drafts.fields(self.prod)
   for style in ('qa','ficha','card'):
    r=cain24_drafts.render(f,list(range(len(f))),style)
    db.inserir("INSERT INTO conteudos(produto_id,tipo,titulo,corpo,status,criado_em) VALUES (?,?,?,?,?,?)",(self.pid,'post',r['titulo'],r['corpo'],'rascunho',db.agora()))
 def test_normal_without_cain(self):
  with patch.object(cain24_drafts,'propor',side_effect=AssertionError('normal already succeeds')):
   r=self.m.rodar({'produto_id':self.pid,'tipos':['post']})
  self.assertEqual(r['status'],'ok');self.assertEqual(len(r['saida']['conteudos']),1)
  self.assertNotIn('cain24',r['saida']['conteudos'][0]);self.assertFalse((config.DIR_DADOS/'cain24').exists())
 def test_exhausted_creates_verified_draft(self):
  self.history()
  old=[r['corpo'] for r in db.consultar('SELECT corpo FROM conteudos')]
  r=self.m.rodar({'produto_id':self.pid,'tipos':['post']})
  self.assertEqual(r['status'],'ok');self.assertEqual(len(r['saida']['conteudos']),1)
  item=r['saida']['conteudos'][0];self.assertTrue(item['cain24']['graph_recorded'])
  row=db.um('SELECT * FROM conteudos WHERE id=?',(item['id'],))
  self.assertEqual(row['status'],'rascunho');self.assertTrue(all(v in row['corpo'] for v in cain24_drafts.fields(self.prod).values()))
  self.assertLess(max(similaridade(row['corpo'],a) for a in old),.8)
  self.assertEqual(Path(row['arquivo']).read_text(encoding='utf8'),row['corpo'])
  self.assertEqual(db.escalar('SELECT COUNT(*) FROM publicacoes'),0)
  with closing(sqlite3.connect(config.DIR_DADOS/'cain24'/'experience.sqlite')) as c:
   self.assertEqual(c.execute('pragma integrity_check').fetchone()[0],'ok')
   row=c.execute('SELECT project,source,style FROM receipts').fetchone();state=json.loads(c.execute('SELECT state FROM graph').fetchone()[0])
   self.assertEqual(sum(x['acertos'] for x in state['arestas'].values()),1)
 def test_exhausted_cain_abstains_if_no_novelty(self):
  self.history(extra=True)
  r=self.m.rodar({'produto_id':self.pid,'tipos':['post']})
  self.assertEqual(r['status'],'ok');self.assertFalse(r['saida']['conteudos']);self.assertEqual(r['saida']['bloqueados'],['post'])
  with patch.dict('os.environ',{'CAIN_NODE':'node_missing_qa'}):
   self.assertIsNone(cain24_drafts.propor(self.prod,'post',[]))
if __name__=='__main__':unittest.main(verbosity=2)
