// Executar: node testes/test_onda_narracao.cjs
const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const fonte = fs.readFileSync(path.join(__dirname,"../programa/marketron/interface/app.js"),"utf8");
const codigo = fonte.split("/* BEGIN NARRACAO_PCM */")[1].split("/* END NARRACAO_PCM */")[0];
const {analisarWavNarracao,limiteInicioNarracao,narracaoCabe,posicaoArrasteVoz} = new Function(codigo+";return {analisarWavNarracao,limiteInicioNarracao,narracaoCabe,posicaoArrasteVoz};")();
function wav(canais=1,taxa=44100,n=4410,opostos=false) {
  const b = new ArrayBuffer(44+n*canais*2), d=new DataView(b);
  const tag=(p,s)=>[...s].forEach((c,i)=>d.setUint8(p+i,c.charCodeAt(0)));
  tag(0,"RIFF");d.setUint32(4,b.byteLength-8,true);tag(8,"WAVE");tag(12,"fmt ");
  d.setUint32(16,16,true);d.setUint16(20,1,true);d.setUint16(22,canais,true);
  d.setUint32(24,taxa,true);d.setUint32(28,taxa*canais*2,true);d.setUint16(32,canais*2,true);d.setUint16(34,16,true);
  tag(36,"data");d.setUint32(40,n*canais*2,true);
  for(let i=0;i<n;i++)for(let c=0;c<canais;c++)d.setInt16(44+(i*canais+c)*2,opostos&&c===1?-16384:16384,true);
  return b;
}
let testes=0;
for(const canais of [1,2]){
  const a=analisarWavNarracao(wav(canais));
  assert.equal(a.duracao,.1);assert.equal(a.amostras,4410);assert.equal(a.canais,canais);
  assert(a.picos.every(p=>p===.5));testes++;
}
assert(analisarWavNarracao(wav(2,44100,4410,true)).picos.every(p=>p===0));testes++;
for(const b of [new ArrayBuffer(20),wav(3),wav(1,48000),wav(1,44100,0),wav().slice(0,-2)]){
  assert.throws(()=>analisarWavNarracao(b));testes++;
}
for(const [total,inicio,n,ok] of [[6.4,6.3,4410,true],[6.4,6.3,4411,false],[9,1.2,44100,true],[9,-1,4410,false],[9,.05,4410,false],[6.4,6.4,4410,false]]){
  assert.equal(narracaoCabe(total,inicio,n),ok);testes++;
}
assert.equal(limiteInicioNarracao(6.4,4410),6.3);testes++;
assert.equal(limiteInicioNarracao(6.4,4411),6.2);testes++;
const longo = wav(1,44100,44100*45);
assert.throws(()=>analisarWavNarracao(longo));testes++;
assert.equal(analisarWavNarracao(longo,60).duracao,45);testes++;
assert.equal(analisarWavNarracao(wav(1,44100,44100*60),60).duracao,60);testes++;
assert.throws(()=>analisarWavNarracao(wav(1,44100,44100*60+1),60));testes++;
assert.throws(()=>analisarWavNarracao(wav(),90));testes++;
for (const [inicio,dx,w,total,n,esperado] of [
  [0,100,1000,10,44100,1],[2,-500,1000,10,44100,0],
  [2,999,1000,10,44100,9],[0,14,1000,10,44100,.1],
  [0,100,0,10,44100,null],[0,100,1000,6.4,44100*7,null],
  [0,1000,1000,6.4,4411,6.2],[0,NaN,1000,10,44100,null],
  [0,100,1000,6.4,44100*6.4,0]
]) { assert.equal(posicaoArrasteVoz(inicio,dx,w,total,n),esperado);testes++; }
const original = wav(1,44100,44100);
const trecho = analisarWavNarracao(original,30,.2,.5);
assert.equal(trecho.amostras,13230); assert.equal(trecho.duracao,.3); assert.equal(trecho.duracaoOriginal,1); testes++;
assert.equal(analisarWavNarracao(original,30,.5).amostras,22050);testes++;
for(const [a,b] of [[.5,.2],[0,1.01],[.001,.5],[-.1,.5],[.2,.2]]) {
  assert.throws(()=>analisarWavNarracao(original,30,a,b));testes++;
}
assert(narracaoCabe(.5,.2,trecho.amostras));testes++;
assert.equal(narracaoCabe(.5,.3,trecho.amostras),false);testes++;
console.log(testes+" verificações aprovadas");
