"""Observação dos motores do gerente, sem interferir na aprovação/publicação."""
import json
from pathlib import Path
from .. import config
from .rede import Rede

NAMESPACE="marketron"
PREVIAS=("somente_previa","somente_previa_pipeline","modo_aula","aula","autoteste")

def rede_local():
    return Rede(config.DIR_DADOS,NAMESPACE)

def registrar_motor(identificador,contexto,status,saida):
    if any(contexto.get(k) is True for k in PREVIAS):
        return None
    estado={"ok":"observed","erro":"failed","pausado":"cancelled"}.get(status,"inconclusive")
    # Somente hashes HMAC locais; jamais exportar briefing, credenciais ou saída.
    entrada=json.dumps(contexto,ensure_ascii=False,sort_keys=True,default=str)
    resultado=json.dumps(saida,ensure_ascii=False,sort_keys=True,default=str)
    return rede_local().observar(identificador,entrada,resultado,estado)

def main():
    import argparse
    p=argparse.ArgumentParser()
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--resumo-rede",action="store_true")
    g.add_argument("--exportar-experiencias",type=Path)
    g.add_argument("--avaliar",nargs=2,metavar=("EVENTO","NOTA"))
    a=p.parse_args();r=rede_local()
    if a.exportar_experiencias:r.exportar(a.exportar_experiencias)
    elif a.avaliar:print(json.dumps({"nova_avaliacao":r.avaliar(a.avaliar[0],int(a.avaliar[1]))}))
    else:print(json.dumps(r.resumo(),ensure_ascii=False))
if __name__=="__main__":main()
