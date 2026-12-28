"use strict";
const G=require("./R17/motores/grafo_aprendizado");
let input="";
process.stdin.setEncoding("utf8");
process.stdin.on("data",x=>{input+=x;if(input.length>4_000_000)process.exit(2)});
process.stdin.on("end",()=>{try{
 const q=JSON.parse(input);
 if(!/^[a-f0-9]{64}$/.test(q.project)||!["learn","rank"].includes(q.action)||typeof q.source!=="string")throw Error("contract");
 if(q.state&&q.state.projeto!==q.project)throw Error("foreign state");
 const store={raw:q.state?JSON.stringify(q.state):null,getItem(){return this.raw},setItem(k,v){this.raw=v}};
 const g=new G(q.project,{armazenamento:store,tarefa:"marketron-factual-drafts"});
 if(q.action==="learn"){
  if(typeof q.target!=="string"||typeof q.accepted!=="boolean"||!/^[a-f0-9]{64}$/.test(q.receipt))throw Error("feedback");
  g.registrar(q.source,"shortcut:"+q.target,q.target,q.accepted,1,{scope:"reviewed draft"},q.receipt);
 }
 console.log(JSON.stringify({ok:true,state:JSON.parse(store.raw||JSON.stringify(g.dados)),stats:g.estatisticas(),ranking:g.sugerir(q.source,50)}));
 }catch(e){console.log(JSON.stringify({ok:false,error:String(e.message)}));process.exitCode=1;}});
