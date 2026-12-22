import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from marketron import config
from marketron.core.layout_learning import LayoutLearning,auditar,contexto
from marketron.core.rede import Rede
from marketron.core.servidor import Aplicacao
from marketron.motores.m05_designer import montar_anuncio

def asset(i,n):
    # Distinct project IDs; no real commercial copy or people.
    return {'id':i,'nome':('Chave Peça ' * n).strip(),'marca':f'Teste-{i:02}',
            'fotos':'["placa.jpg"]','fotos_lista':['placa.jpg'],'estilo_anuncio':'clean'}

class TestLayout(unittest.TestCase):
    def test_reais_auditorias_particao_projeto_e_baseline_forte(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);Image.new('RGB',(100,80),(200,201,203)).save(folder/'placa.jpg')
            with patch.object(config,'DIR_FOTOS',folder):
                rede=Rede(folder,'marketron')
                learner=LayoutLearning(rede)
                train=[asset(i,n) for i,n in enumerate((4,4,4,7,7,7),1)]
                rows=[auditar(p,'banner',montar_anuncio) for p in train]
                for p,r in zip(train,rows):learner.record(p['id'],contexto(p,'banner'),r)
                fixed=max(('equilibrada','texto','foto'),key=lambda k:sum(r[k] for r in rows))
                self.assertIsNone(learner.record(train[0]['id'],contexto(train[0],'banner'),rows[0]))
                self.assertEqual(rede.resumo()['experiencias'],6)
                totals={'escolha_original':0,'fixa_melhor_treino':0,'aprendida':0,'sugestoes':0}
                holdout=[{**asset(i,n),'nome':(name+' ')*n} for i,(n,name) in enumerate(
                    [(4,'Placa Peça'),(4,'Caixa Peça'),(4,'Trava Peça'),
                     (7,'Placa Peça'),(7,'Caixa Peça'),(7,'Trava Peça')],20)]
                learner=LayoutLearning(Rede(folder,'marketron'))
                for p in holdout:
                    r=auditar(p,'banner',montar_anuncio)
                    choice=learner.recommend(p['id'],contexto(p,'banner'),'foto')
                    totals['escolha_original']+=r['foto']
                    totals['fixa_melhor_treino']+=r[fixed]
                    totals['aprendida']+=r[choice['composicao']]
                    totals['sugestoes']+=choice['estado']=='sugestao_tecnica'
                self.assertEqual(totals,{'escolha_original':3,'fixa_melhor_treino':6,'aprendida':6,'sugestoes':3})
                self.assertEqual(learner.recommend(train[-1]['id'],contexto(train[-1],'banner'),'foto')['estado'],'sem_suporte')
                self.assertEqual(learner.recommend(999,contexto(train[-1],'story'),'foto')['estado'],'sem_suporte')
                self.assertEqual(len(rede.pacote()['experiences']),6)
                self.assertNotIn('Chave',str(rede.pacote()))
                print('MARKETRON_HOLDOUT',totals)

    def test_real_entry_no_draft_writes(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);Image.new('RGB',(100,80),(201,201,203)).save(folder/'placa.jpg')
            with patch.object(config,'DIR_FOTOS',folder),patch.object(config,'DIR_DADOS',folder),patch('marketron.core.servidor.db') as db:
                db.um.return_value=asset(42,7)
                app=Aplicacao.__new__(Aplicacao)
                self.assertIn('erro',app.aprendizado_layout({'produto_id':42,'formato':'banner'}))
                r=app.aprendizado_layout({'produto_id':42,'formato':'banner','medir':True,'estilo_anuncio':'clean'})
                self.assertTrue(r['ok'],r);self.assertFalse(r['enviado'])
                self.assertEqual(r['sugestao_previa']['estado'],'sem_suporte')
                self.assertEqual(r['auditoria'],{'equilibrada':True,'texto':True,'foto':False})
                db.inserir.assert_not_called();db.atualizar.assert_not_called()

    def test_live_loopback_http(self):
        import http.client,json
        from marketron.core import db
        from marketron.core.servidor import iniciar_em_segundo_plano
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)
            Image.new('RGB',(100,80),(201,201,203)).save(folder/'placa.jpg')
            with patch.object(config,'DIR_FOTOS',folder),patch.object(config,'DIR_DADOS',folder),patch.object(config,'BANCO',folder/'test.sqlite'):
                server,thread=iniciar_em_segundo_plano(0)
                try:
                    pid=db.inserir('INSERT INTO produtos(nome,fotos) VALUES (?,?)',(asset(42,7)['nome'],'["placa.jpg"]'))
                    c=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=10)
                    body=json.dumps({'produto_id':pid,'formato':'banner','medir':True,'estilo_anuncio':'clean'})
                    c.request('POST','/api/estudio/aprender-layout',body,{'Content-Type':'application/json'})
                    r=c.getresponse();self.assertEqual(r.status,200)
                    result=json.loads(r.read());self.assertTrue(result['ok'],result)
                    self.assertFalse(result['enviado'])
                    self.assertEqual(db.escalar('SELECT COUNT(*) FROM conteudos'),0)
                    c.close()
                finally:
                    server.shutdown();thread.join();server.server_close()
