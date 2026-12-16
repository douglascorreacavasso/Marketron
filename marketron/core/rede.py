"""Grafo especializado V0.2: observação, avaliação e exportação local.
Inspirado nos nós/arestas ponderados do LAB Arch-Neural de Douglas Corrêa Cavasso.
Não executa código aprendido e não afirma treinamento de rede profunda.
"""
import hashlib
import hmac
import json
import math
import os
import sqlite3
import uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

def agora():
    return datetime.now(timezone.utc).isoformat()

def serial(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)

def digest(x):
    return hashlib.sha256(serial(x).encode()).hexdigest()

class Rede:
    def __init__(self,pasta,namespace):
        self.namespace=namespace
        self.pasta=Path(pasta)
        self.pasta.mkdir(parents=True,exist_ok=True)
        self.path=self.pasta/"rede-especializada.sqlite"
        with closing(self.conectar()) as c,c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS meta(chave TEXT PRIMARY KEY,valor TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS nos(id TEXT PRIMARY KEY,tipo TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS arestas(origem TEXT REFERENCES nos(id),destino TEXT REFERENCES nos(id),
                relacao TEXT,peso REAL NOT NULL,suporte INTEGER NOT NULL,PRIMARY KEY(origem,destino,relacao));
            CREATE TABLE IF NOT EXISTS experiencias(id TEXT PRIMARY KEY,chave TEXT UNIQUE NOT NULL,servico TEXT NOT NULL,
                contexto TEXT NOT NULL,entrada_hash TEXT NOT NULL,saida_hash TEXT NOT NULL,
                estado TEXT NOT NULL,origem TEXT NOT NULL,criado_em TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS avaliacoes(evento TEXT PRIMARY KEY REFERENCES experiencias(id),
                nota INTEGER NOT NULL CHECK(nota IN (-1,1)),criado_em TEXT NOT NULL);
            """)
            c.execute("INSERT OR IGNORE INTO meta VALUES('namespace',?)",(namespace,))
            c.execute("INSERT OR IGNORE INTO meta VALUES('segredo_local',?)",(os.urandom(32).hex(),))
            if c.execute("SELECT valor FROM meta WHERE chave='namespace'").fetchone()[0]!=namespace:
                raise ValueError("Banco de outra especialidade.")
            self._key=bytes.fromhex(c.execute("SELECT valor FROM meta WHERE chave='segredo_local'").fetchone()[0])
    def conectar(self):
        c=sqlite3.connect(self.path,timeout=15)
        c.execute("PRAGMA foreign_keys=ON")
        return c
    def _hash(self,x):
        return hmac.new(self._key,serial(x).encode(),hashlib.sha256).hexdigest()
    @staticmethod
    def _no(c,id,tipo):
        c.execute("INSERT OR IGNORE INTO nos VALUES(?,?)",(id,tipo))
    @staticmethod
    def _aresta(c,a,b,t,p):
        c.execute("""INSERT INTO arestas VALUES(?,?,?,?,1) ON CONFLICT(origem,destino,relacao)
            DO UPDATE SET peso=(peso*suporte+excluded.peso)/(suporte+1),suporte=suporte+1""",(a,b,t,p))
    def observar(self,servico,entrada,saida,estado="observed",origem="local",chamada_id=None):
        if estado not in ("observed","failed","cancelled","inconclusive") or origem not in ("local","externa"):
            raise ValueError("Estado ou origem inválida.")
        if not isinstance(servico,str) or not 1<=len(servico)<=128:
            raise ValueError("Serviço inválido.")
        if chamada_id is not None and (not isinstance(chamada_id,str) or not 1<=len(chamada_id)<=128):
            raise ValueError("Identificador de chamada inválido.")
        ah,bh=self._hash(entrada),self._hash(saida)
        contexto=digest([self.namespace,servico])
        chave=self._hash([origem,chamada_id or uuid.uuid4().hex])
        with closing(self.conectar()) as c,c:
            c.execute("BEGIN IMMEDIATE")
            old=c.execute("SELECT id,servico,entrada_hash,saida_hash,estado FROM experiencias WHERE chave=?",(chave,)).fetchone()
            if old:
                if old[1:]!=(servico,ah,bh,estado):
                    raise ValueError("Identificador de chamada já usado com conteúdo diferente.")
                return old[0]
            eid=uuid.uuid4().hex
            c.execute("INSERT INTO experiencias VALUES(?,?,?,?,?,?,?,?,?)",(eid,chave,servico,contexto,ah,bh,estado,origem,agora()))
            s="servico:"+servico;e="evento:"+eid;k="estado:"+estado
            for id,t in [(s,"servico"),(e,"experiencia"),(k,"estado")]:self._no(c,id,t)
            self._aresta(c,s,e,"uso",0)
            self._aresta(c,e,k,"resultado",0)
        return eid
    def avaliar(self,eid,nota):
        # Avaliação humana explícita; não equivale a validação científica.
        if type(nota) is not int or nota not in (-1,1):raise ValueError("Nota deve ser -1 ou 1.")
        with closing(self.conectar()) as c,c:
            c.execute("BEGIN IMMEDIATE")
            row=c.execute("SELECT servico,estado FROM experiencias WHERE id=?",(eid,)).fetchone()
            if not row or row[1]!="observed":raise ValueError("Somente execução observada pode receber avaliação.")
            old=c.execute("SELECT nota FROM avaliacoes WHERE evento=?",(eid,)).fetchone()
            if old:
                if old[0]!=nota:raise ValueError("Avaliação já registrada; revisão versionada pendente.")
                return False
            c.execute("INSERT INTO avaliacoes VALUES(?,?,?)",(eid,nota,agora()))
            s="servico:"+row[0];a="avaliacao:operador"
            self._no(c,a,"avaliacao")
            self._aresta(c,s,a,"feedback",nota)
        return True
    def resumo(self):
        with closing(self.conectar()) as c:
            return {"experiencias":c.execute("SELECT COUNT(*) FROM experiencias").fetchone()[0],
                "nos":c.execute("SELECT COUNT(*) FROM nos").fetchone()[0],
                "arestas":c.execute("SELECT COUNT(*) FROM arestas").fetchone()[0],
                "feedbacks": [{"servico":s[8:],"peso":p,"suporte":n} for s,p,n in c.execute("SELECT origem,peso,suporte FROM arestas WHERE relacao='feedback' ORDER BY origem")]}
    def pacote(self):
        with closing(self.conectar()) as c:
            rows=c.execute("""SELECT e.id,e.servico,e.contexto,e.estado,a.nota FROM experiencias e
                LEFT JOIN avaliacoes a ON a.evento=e.id ORDER BY e.criado_em,e.id LIMIT 10001""").fetchall()
        if len(rows)>10000:raise ValueError("Limite de 10000 eventos; paginação de exportação pendente.")
        services=sorted({r[1] for r in rows})
        if len(services)>100:raise ValueError("Limite de 100 serviços.")
        return {"schema_version":"1.0","namespace":self.namespace,"pack_id":uuid.uuid4().hex,"created_at":agora(),
                "capabilities":[{"service":s,"version":"0.2.0"} for s in services],
                "experiences":[{"event_id":i,"service":s,"context_hash":ctx,"outcome":st,"recipe_version":None,
                                "metrics":{} if nota is None else {"avaliacao_operador":nota}}
                               for i,s,ctx,st,nota in rows]}
    def exportar(self,destino):
        # Sem sobrescrever arquivos e sem enviar pela rede.
        with Path(destino).open("x",encoding="utf-8") as f:
            json.dump(self.pacote(),f,ensure_ascii=False,indent=2)
    def executar(self,servico,funcao,entrada,origem="local",chamada_id=None):
        try:
            saida=funcao(entrada)
        except Exception as exc:
            self.observar(servico,entrada,{"classe":type(exc).__name__},"failed",origem,chamada_id)
            raise
        eid=self.observar(servico,entrada,saida,"observed",origem,chamada_id)
        return saida,eid
