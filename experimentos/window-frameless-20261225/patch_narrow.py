"""Marketron 25/12/2026: only CArchive launcher replacement, never install."""
from PyInstaller.archive.readers import CArchiveReader
from pathlib import Path
import argparse, hashlib, struct, marshal, types, zlib, json, sys
pin="4fcc15910c2cc2535fe3a4910956ced2c5ec2d3018d40ccc67846c5887bb44cd"
def sha(x):return hashlib.sha256(x).hexdigest()
def norm(c):return c.replace(co_filename="",co_consts=tuple(norm(v) if isinstance(v,types.CodeType) else v for v in c.co_consts))
def patch(src,original_source,candidate_source,out):
 raw=src.read_bytes();assert sha(raw)==pin and not out.exists()
 r=CArchiveReader(str(src));old_code=marshal.loads(r.extract("run_marketron"))
 assert norm(old_code)==norm(compile(original_source.read_bytes(),"source","exec",optimize=0))
 new_code=marshal.dumps(compile(candidate_source.read_text(encoding="utf-8"),old_code.co_filename,"exec",optimize=0))
 packed=zlib.compress(new_code,9)
 cl=r._COOKIE_LENGTH;cf=r._COOKIE_FORMAT;tf=r._TOC_ENTRY_FORMAT;tl=r._TOC_ENTRY_LENGTH
 magic,plen,toff,tlen,pyv,lib=struct.unpack(cf,raw[r._end_offset-cl:r._end_offset])
 assert r._end_offset==len(raw) and pyv==sys.version_info.major*100+sys.version_info.minor==314
 st=r._start_offset;toc=bytearray(raw[st+toff:st+toff+tlen]);pos=0;hits=0
 while pos<len(toc):
  el,eo,dl,ul,flag,typ=struct.unpack(tf,toc[pos:pos+tl]);name=bytes(toc[pos+tl:pos+el]).rstrip(b'\0').decode("utf-8")
  if name=="run_marketron":
   assert flag==1 and typ==b"s";toc[pos:pos+tl]=struct.pack(tf,el,toff,len(packed),len(new_code),1,typ);hits+=1
  pos+=el
 assert pos==len(toc) and hits==1
 new_toff=toff+len(packed);new_plen=new_toff+tlen+cl
 new_raw=raw[:st+toff]+packed+toc+struct.pack(cf,magic,new_plen,new_toff,tlen,pyv,lib)
 out.write_bytes(new_raw)
 nr=CArchiveReader(str(out));assert nr._start_offset==st and nr.options==r.options
 assert set(nr.toc)==set(r.toc) and nr.extract("run_marketron")==new_code
 other=0
 for k in r.toc:
  if k=="run_marketron":continue
  oi=r.toc[k];ni=nr.toc[k];assert oi==ni
  assert raw[st+oi[0]:st+oi[0]+oi[1]]==new_raw[st+ni[0]:st+ni[0]+ni[1]]
  assert r.extract(k)==nr.extract(k);other+=1
 assert raw[:st+toff]==new_raw[:st+toff]
 return {"original_sha":sha(raw),"candidate_sha":sha(new_raw),"other_entries_exact":other,"prefix_PE_payload_exact":True,"pyz_raw_equal":r.extract("PYZ.pyz")==nr.extract("PYZ.pyz"),"all_options_exact":True}
if __name__=="__main__":
 a=argparse.ArgumentParser()
 for k in ("original-exe","original-source","candidate-source","output"):a.add_argument("--"+k,type=Path,required=True)
 x=a.parse_args();print(json.dumps(patch(x.original_exe,x.original_source,x.candidate_source,x.output)))
