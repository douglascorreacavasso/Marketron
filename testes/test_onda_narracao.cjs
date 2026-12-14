// Executar: node testes/test_onda_narracao.cjs
const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const fonte = fs.readFileSync(path.join(__dirname,"../marketron/interface/app.js"),"utf8");
const codigo = fonte.split("/* BEGIN NARRACAO_PCM */")[1].split("/* END NARRACAO_PCM */")[0];
const {analisarWavNarracao,limiteInicioNarracao,narracaoCabe} = new Function(codigo+";return {analisarWavNarracao,limiteInicioNarracao,narracaoCabe};")();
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
console.log(testes+" verificações aprovadas");
