'use strict';
const {app,BrowserWindow,session}=require('electron'),fs=require('fs'),p=require('path'),assert=require('assert/strict'),crypto=require('crypto')
const root=p.resolve(process.env.L701_TEST_STAGE),url='http://127.0.0.1:'+process.env.L701_MARKETRON_PORT,profile=p.join(root,'electron-profile');
for(const k of ['userData','appData','documents','downloads','temp','sessionData','logs']){let d=p.join(profile,k);fs.mkdirSync(d,{recursive:true});app.setPath(k,d)}
const checks=[],ck=(name,v)=>{assert(v,name);checks.push(name)};const t=setTimeout(()=>app.exit(1),70000);
app.whenReady().then(async()=>{try{
 const external=[],errors=[];
 session.defaultSession.webRequest.onBeforeRequest({urls:['http://*/*','https://*/*','ws://*/*','wss://*/*']},(d,cb)=>{let allowed=d.url.startsWith(url+'/');if(!allowed)external.push(d.url);cb({cancel:!allowed})});
 const win=new BrowserWindow({show:false,width:1440,height:1180,webPreferences:{contextIsolation:true,sandbox:true,nodeIntegration:false,offscreen:true,backgroundThrottling:false}});
 let latestFrame=null;win.webContents.on('paint',(_event,_dirty,img)=>{latestFrame=img});
 win.webContents.on('console-message',(_event,d)=>{if(d.level==='error'||d.level===3)errors.push(d.message)});
 await win.loadURL(url+'/');
 const run=s=>win.webContents.executeJavaScript(s);const wait=async(cond)=>{for(let i=0;i<420;i++){if(await run(cond))return;await new Promise(r=>setTimeout(r,45))}throw Error('timeout '+cond)};
 const req=(path,data,header=true)=>run('(async()=>{const r=await fetch('+JSON.stringify(path)+', {method:"POST",headers:'+JSON.stringify(header?{"Content-Type":"application/json","X-L7-Local-UI":"1"}:{"Content-Type":"application/json"})+',body:'+JSON.stringify(JSON.stringify(data))+'});return {code:r.status,data:await r.json()}})()');
 const state=()=>run('fetch("/api/l7-local/status").then(r=>r.json())');
 const capture=async(name,scroll)=>{await run(scroll);await run('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(true))))');latestFrame=null;win.webContents.invalidate();for(let i=0;i<80&&!latestFrame;i++)await new Promise(r=>setTimeout(r,25));await new Promise(r=>setTimeout(r,500));assert(latestFrame);fs.writeFileSync(p.join(root,name),latestFrame.toPNG())};
 await wait('!document.getElementById("splash") && document.getElementById("l7-local-panel")&&!document.getElementById("l7-local-panel").hidden');
 ck('native splash removed before interaction',await run('!document.getElementById("splash")'));
 await run('document.querySelector("[data-secao=catalogo]").click()');await wait('document.getElementById("secao-catalogo").classList.contains("ativa")');
 ck('native Marketron catalog panel visible',await run('document.getElementById("l7-local-panel").getBoundingClientRect().height>0'));
 ck('empty campaign state',(await state()).phase==='empty');
 await run('document.getElementById("l7-local-draft").click()');
 ck('UI refuses draft without confirmation',await run('document.getElementById("l7-local-msg").textContent.includes("Confirme")'));
 ck('POST missing same-origin UI intent header rejected',(await req('/api/l7-local/draft',{confirmed:true},false)).code===403);
 ck('noncandidate mutation blocked',(await req('/api/produtos',{nome:"forbidden"})).code===403);
 await run('document.getElementById("l7-local-confirm-draft").click();document.getElementById("l7-local-draft").click()');await wait('document.getElementById("l7-local-phase").textContent==="draft"');
 const draft=await state();ck('UI creates draft with linked campaign and SHA',draft.campaign_id>0&&/^[a-f0-9]{64}$/.test(draft.hash)&&draft.published===0&&draft.charged===0);
 await wait('document.getElementById("l7-local-image").naturalWidth===1080');
 ck('real preview image loaded',await run('document.getElementById("l7-local-image").naturalHeight===1080'));
 let imgUrl=draft.media_url;assert(imgUrl.startsWith('/saida/'));const asset=p.resolve(root,'marketron-output',decodeURIComponent(imgUrl.slice(7)));assert(asset.startsWith(p.join(root,'marketron-output')+p.sep));const good=fs.readFileSync(asset);
 await wait('document.getElementById("resumo-catalogo").textContent.includes("1 produto")');ck('native catalog refreshed after draft',true);await capture('proof-draft.png','document.getElementById("l7-local-panel").scrollIntoView({block:"start"})');
 await run('document.getElementById("l7-local-approve").click()');ck('UI approval needs explicit checkbox',await run('document.getElementById("l7-local-msg").textContent.includes("Confirme")'));
 ck('wrong approval SHA refused',(await req('/api/l7-local/approve',{confirmed:true,hash:'0'.repeat(64)})).code===409);
 ck('missing confirmed refused',(await req('/api/l7-local/approve',{confirmed:false,hash:draft.hash})).code===422);
 // Tamper one synthetic byte after the approved view, then restore exact bytes after rejection.
 try{const corrupt=Buffer.from(good);corrupt[corrupt.length-5]^=1;fs.writeFileSync(asset,corrupt);await run('document.getElementById("l7-local-confirm-hash").click();document.getElementById("l7-local-approve").click()');await wait('document.getElementById("l7-local-msg").textContent.includes("recusou")');ck('tampered asset refused at approval', (await state()).phase==='draft');}finally{fs.writeFileSync(asset,good)}
 await run('document.getElementById("l7-local-approve").click()');await wait('document.getElementById("l7-local-phase").textContent==="ready-local"');
 const result=await state();ck('UI local receipt hash-bound',result.receipt.approval_hash===draft.hash&&result.receipt.ready_local_only&&result.receipt.sent===false&&result.receipt.charged===false);
 ck('asset digest preserved',crypto.createHash('sha256').update(good).digest('hex')===result.receipt.asset_sha256);
 await wait('document.getElementById("l7-local-msg").textContent.includes("Pacote local verificado")');await capture('proof-ready.png','document.getElementById("l7-local-panel").scrollIntoView({block:"start"})');
 const dup=await req('/api/l7-local/approve',{confirmed:true,hash:draft.hash});ck('duplicate approval returns existing receipt',dup.code===200&&dup.data.duplicate===true&&dup.data.receipt.manifest_sha256===result.receipt.manifest_sha256);
 const repeat=await req('/api/l7-local/draft',{confirmed:true});ck('duplicate draft returns existing campaign',repeat.code===200&&repeat.data.duplicate===true&&repeat.data.campaign_id===draft.campaign_id);
 await win.reload();await wait('!document.getElementById("splash")&&document.getElementById("l7-local-phase").textContent==="ready-local"');ck('UI reload retains same campaign and receipt',(await state()).receipt.manifest_sha256===result.receipt.manifest_sha256);
 ck('no renderer external requests',external.length===0);
 // Native app may log a 403/409 from intentional negative controls; count separately.
 fs.writeFileSync(p.join(root,'ui-proof.json'),JSON.stringify({checks,passed:checks.length,receipt:result.receipt,campaign:draft.campaign_id,content:draft.content_id,external_requests:external.length,console_error_messages:errors.length},null,2));
 clearTimeout(t);app.exit(0);
 }catch(e){console.error(e.stack);clearTimeout(t);app.exit(1)}})
