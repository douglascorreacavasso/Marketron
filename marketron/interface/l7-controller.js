"use strict";
(async()=>{
 const host=document.getElementById("l7-local-panel");if(!host)return;
 const $=id=>document.getElementById(id);
 async function request(path,data){const r=await fetch(path,data===undefined?{}:{method:"POST",headers:{"Content-Type":"application/json","X-L7-Local-UI":"1"},body:JSON.stringify(data)});const j=await r.json();if(!r.ok)throw new Error(j.erro||"Operação não confirmada");return j}
 let current=null;
 function draw(x){current=x;host.hidden=false;$("l7-local-phase").textContent=x.phase;
  $("l7-local-draft").disabled=x.phase!=="empty";$("l7-local-preview").hidden=x.phase==="empty";
  if(x.phase!=="empty"){$("l7-local-title").textContent=x.title;$("l7-local-body").textContent=x.body;$("l7-local-image").src=x.media_url;$("l7-local-hash").textContent=x.hash;$("l7-local-approve").disabled=x.phase==="ready-local";$("l7-local-receipt").textContent=x.receipt?JSON.stringify(x.receipt,null,2):"Aguardando confirmação vinculada à prévia."}
 }
 async function refreshNative(){await Promise.allSettled([carregarProdutos(),carregarCampanhas(),carregarConteudos(),carregarPainel()])}
 try{const x=await request("/api/l7-local/status");if(x.enabled===false)return;draw(x)}catch(e){return}
 $("l7-local-draft").onclick=async()=>{const b=$("l7-local-draft");if(!$("l7-local-confirm-draft").checked){$("l7-local-msg").textContent="Confirme a preparação sintética primeiro.";return}b.disabled=true;try{const x=await request("/api/l7-local/draft",{confirmed:true});draw(x);await refreshNative();$("l7-local-msg").textContent="Prévia local preparada; nenhuma publicação."}catch(e){$("l7-local-msg").textContent=e.message;b.disabled=false}};
 $("l7-local-approve").onclick=async()=>{const b=$("l7-local-approve");if(!current||!$("l7-local-confirm-hash").checked){$("l7-local-msg").textContent="Confirme a prévia e seu hash primeiro.";return}b.disabled=true;try{const x=await request("/api/l7-local/approve",{confirmed:true,hash:current.hash});draw(x);await refreshNative();$("l7-local-msg").textContent="Pacote local verificado • enviado: NÃO • cobrado: NÃO"}catch(e){$("l7-local-msg").textContent=e.message;b.disabled=false}};
})();
