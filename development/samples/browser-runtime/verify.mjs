// Original MIT. Local CDP integration gate; no browser-manager installation claim.
// https://chromedevtools.github.io/devtools-protocol/tot/Input/
// https://chromedevtools.github.io/devtools-protocol/tot/Emulation/
import fs from 'node:fs/promises';
import path from 'node:path';
import http from 'node:http';
import {spawn} from 'node:child_process';
import {createHash} from 'node:crypto';
import {once} from 'node:events';
const args=process.argv.slice(2);
function arg(n){const i=args.indexOf(n);if(i<0||!args[i+1])throw Error(`Missing ${n}`);return args[i+1];}
const repo=path.resolve(arg('--repository')), root=path.resolve(arg('--root')), chrome=path.resolve(arg('--chrome'));
const profile=path.join(root,'profile'), checks=[], consoleErrors=[], pageRequests=[], exceptions=[];
let server,child,ws,cdp,next=0,closed=false,ownedRoot=false;
const pending=new Map();
const sha=async p=>createHash('sha256').update(await fs.readFile(p)).digest('hex');
const timeout=(promise,ms,label)=>Promise.race([promise,new Promise((_,reject)=>{const t=setTimeout(()=>reject(Error(label)),ms);t.unref();})]);
function need(ok,label,details){if(!ok)throw Error(label);checks.push({name:label,passed:true,...(details?{details}: {})});}
async function evalPage(expression){const r=await cdp('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));return r.result.value;}
async function key(key,code,vk,shift=false){await cdp('Input.dispatchKeyEvent',{type:'keyDown',key,code,windowsVirtualKeyCode:vk,modifiers:shift?8:0,...(key==='Enter'?{text:'\r',unmodifiedText:'\r'}:{})});await cdp('Input.dispatchKeyEvent',{type:'keyUp',key,code,windowsVirtualKeyCode:vk,modifiers:shift?8:0});await evalPage('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');}
async function waitReady(){await evalPage(`new Promise((resolve,reject)=>{let n=0;const t=setInterval(()=>{if(document.documentElement.dataset.referenceReady==='true'){clearInterval(t);resolve(true)}else if(++n>200){clearInterval(t);reject(Error('reference startup'))}},20)})`);}
async function screenshot(name){const r=await cdp('Page.captureScreenshot',{format:'png'});await fs.writeFile(path.join(root,name),Buffer.from(r.data,'base64'));}
async function main(){
 const norm=p=>p.toLowerCase();
 if(norm(root)===norm(repo)||norm(root).startsWith(norm(repo+path.sep))||norm(repo).startsWith(norm(root+path.sep)))throw Error('external root required');
 for(let cursor=root;;){const item=await fs.lstat(cursor);if(item.isSymbolicLink())throw Error('linked root');const parent=path.dirname(cursor);if(parent===cursor)break;cursor=parent;}
 const marker=JSON.parse(await fs.readFile(path.join(root,'.devtools-web-owned.json'),'utf8'));
 if(marker.owner!=='DevTools local browser gate'||path.resolve(marker.root)!==root||!/^[-a-f0-9]{36}$/.test(marker.nonce))throw Error('owned root marker missing');
 for(const output of ['result.json','failure.json','chrome.stdout.txt','chrome.stderr.txt','profile']){try{await fs.lstat(path.join(root,output));throw Error('existing output '+output);}catch(e){if(e.code!=='ENOENT')throw e;}}
 ownedRoot=true;need(true,'external owned new root');
 const files=new Map(), sources=[];
 for(const name of ['index.html','style.css','app.js','bootstrap.js','messages.js']){const p=path.join(repo,'development/examples/accessible-web',name);files.set('/'+name,{data:await fs.readFile(p),mime:name.endsWith('.html')?'text/html':name.endsWith('.css')?'text/css':'text/javascript'});sources.push({path:path.relative(repo,p).replaceAll('\\','/'),sha256:await sha(p)});}
 for(const name of ['font.woff2','check.svg'])files.set('/'+name,{data:await fs.readFile(path.join(root,'media',name)),mime:name.endsWith('woff2')?'font/woff2':'image/svg+xml'});
 server=http.createServer((req,res)=>{const pathname=new URL(req.url,'http://127.0.0.1').pathname;const entry=files.get(pathname);if(!entry){res.writeHead(404);res.end();return}res.writeHead(200,{'Content-Type':entry.mime,'Cache-Control':'no-store'});res.end(entry.data);});
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));const origin=`http://127.0.0.1:${server.address().port}`;
 const stderr=await fs.open(path.join(root,'chrome.stderr.txt'),'wx'),stdout=await fs.open(path.join(root,'chrome.stdout.txt'),'wx');
 child=spawn(chrome,['--headless=new','--remote-debugging-port=0',`--user-data-dir=${profile}`,'--no-first-run','--no-default-browser-check','--disable-background-networking','--disable-component-update','--disable-sync','--disable-default-apps','--disable-extensions','--metrics-recording-only','--disable-breakpad','--mute-audio','about:blank'],{stdio:['ignore',stdout.fd,stderr.fd],windowsHide:true});
 await stdout.close();await stderr.close();child.on('error',error=>{exceptions.push(error.message)});
 let port;
 for(let i=0;i<200;i++){try{port=(await fs.readFile(path.join(profile,'DevToolsActivePort'),'utf8')).split('\n')[0];break}catch{};if(child.exitCode!==null)throw Error(`Chrome exited ${child.exitCode}`);await new Promise(r=>setTimeout(r,50));}
 if(!port||!/^\d+$/.test(port)||Number(port)<1||Number(port)>65535)throw Error('Chrome debugging port absent');
 const pages=await fetch(`http://127.0.0.1:${port}/json/list`).then(r=>r.json());const page=pages.find(x=>x.type==='page');if(!page)throw Error('Owned page absent');
 const endpoint=new URL(page.webSocketDebuggerUrl);if(endpoint.protocol!=='ws:'||endpoint.hostname!=='127.0.0.1'||endpoint.port!==port||!endpoint.pathname.startsWith('/devtools/page/'))throw Error('Unexpected debugging endpoint');ws=new WebSocket(endpoint);await timeout(once(ws,'open'),5000,'CDP open');
 cdp=(method,params={})=>{const id=++next;return timeout(new Promise((resolve,reject)=>{pending.set(id,{resolve,reject});ws.send(JSON.stringify({id,method,params}));}),10000,method);};
 ws.addEventListener('message',async event=>{const m=JSON.parse(event.data);if(m.id){const p=pending.get(m.id);if(p){pending.delete(m.id);m.error?p.reject(Error(JSON.stringify(m.error))):p.resolve(m.result)}return;}
  if(m.method==='Runtime.exceptionThrown')exceptions.push(m.params.exceptionDetails.text);
  if(m.method==='Runtime.consoleAPICalled'&&m.params.type==='error')consoleErrors.push(m.params.args.map(a=>a.value||a.description).join(' '));
  if(m.method==='Network.requestWillBeSent')pageRequests.push(m.params.request.url);
  if(m.method==='Fetch.requestPaused'){try{const u=new URL(m.params.request.url);await cdp(u.origin===origin?'Fetch.continueRequest':'Fetch.failRequest',{requestId:m.params.requestId,...(u.origin===origin?{}:{errorReason:'BlockedByClient'})});}catch(e){exceptions.push(e.message)}}
 });
 await cdp('Runtime.enable');await cdp('Page.enable');await cdp('Network.enable');await cdp('Fetch.enable',{patterns:[{urlPattern:'*',requestStage:'Request'}]});
 await cdp('Page.navigate',{url:origin+'/index.html'});await waitReady();
 const version=await cdp('Browser.getVersion');
 need(await evalPage('document.documentElement.lang==="en"&&document.title==="Offline Reference Lab"'),'actual original DOM initialized');
 await key('Tab','Tab',9);need(await evalPage('document.activeElement.classList.contains("skip")'),'browser Tab reaches skip link');
 await key('Tab','Tab',9);need(await evalPage('document.activeElement.id==="language"'),'browser Tab reaches language selector');
 await key('Tab','Tab',9);need(await evalPage('document.activeElement.id==="tab-overview"'),'browser Tab reaches selected tab');
 await key('ArrowRight','ArrowRight',39);need(await evalPage('document.activeElement.id==="tab-checklist"&&!document.getElementById("checklist").hidden&&document.getElementById("overview").hidden'),'browser ArrowRight changes tab and panel');
 await key('Home','Home',36);need(await evalPage('document.activeElement.id==="tab-overview"'),'browser Home returns first tab');
 await key('End','End',35);need(await evalPage('document.activeElement.id==="tab-checklist"'),'browser End selects last tab');await key('Home','Home',36);
 await evalPage('document.getElementById("open-note").focus()');await key('Enter','Enter',13);
 need(await evalPage('document.getElementById("project-note").open&&document.activeElement.id==="close-note"'),'actual native dialog opens with focus');
 need(await evalPage('(()=>{document.getElementById("name").focus();return document.activeElement.id!=="name"})()'),'native modal makes background controls inert');await key('Tab','Tab',9);await key('Tab','Tab',9);need(await evalPage('document.activeElement.id==="close-note"'),'native modal focus returns after browser chrome cycle');
 await key('Escape','Escape',27);await evalPage('new Promise(r=>setTimeout(r,30))');need(await evalPage('!document.getElementById("project-note").open&&document.activeElement.id==="open-note"'),'native Escape closes and restores focus');
 for(const locale of ['en','de','es','fr']){const title=await evalPage(`(()=>{const s=document.getElementById('language');s.value=${JSON.stringify(locale)};s.dispatchEvent(new Event('change',{bubbles:true}));return [document.documentElement.lang,document.title]})()`);need(title[0]===locale&&title[1].length>0,`actual ${locale} dictionary render`);}
 need(await evalPage(`(()=>{const n=document.getElementById('name');n.value='<img src=x onerror=alert(1)>';n.dispatchEvent(new Event('input',{bubbles:true}));return document.getElementById('status').textContent.includes('<img')&&!document.getElementById('status').querySelector('img')})()`),'browser user text remains inert');
 await cdp('Emulation.setEmulatedMedia',{features:[{name:'forced-colors',value:'active'},{name:'prefers-reduced-motion',value:'reduce'}]});
 need(await evalPage('matchMedia("(forced-colors: active)").matches&&matchMedia("(prefers-reduced-motion: reduce)").matches'),'forced colors and reduced motion emulated');
 need(await evalPage('getComputedStyle(document.documentElement).scrollBehavior==="auto"'),'reduced-motion computed style');
 await cdp('Emulation.setEmulatedMedia',{features:[]});
 await evalPage('document.documentElement.style.zoom="2"');
 need(await evalPage('getComputedStyle(document.documentElement).zoom==="2"&&document.documentElement.scrollWidth<=innerWidth+1'),'200 percent CSS zoom has no horizontal overflow');
 await evalPage('document.documentElement.style.zoom=""');
 const scriptPath=path.join(repo,'development/templates/userscripts/example.user.js'), script=await fs.readFile(scriptPath,'utf8');sources.push({path:path.relative(repo,scriptPath).replaceAll('\\','/'),sha256:await sha(scriptPath)});
 const declared=script.match(/^\/\/ @match\s+(https:\/\/example\.com\/\*)$/m);if(!declared)throw Error('Unsupported test-host match declaration');const declaredUrl=new URL(declared[1].slice(0,-1));const hostAllows=value=>{const u=new URL(value);return u.origin===declaredUrl.origin&&!u.username&&!u.password&&u.pathname.startsWith(declaredUrl.pathname)};if(hostAllows('https://example.com/owned')){await evalPage(script);await evalPage(script);}need(await evalPage('document.querySelectorAll("#devtools-original-example").length===1'),'real userscript DOM injection is idempotent');
 await evalPage('document.querySelector("#devtools-original-example button").click()');need(await evalPage('document.querySelector("#devtools-original-example [role=status]").textContent.includes("No data was sent")'),'userscript actual button behavior');
 await evalPage('document.getElementById("devtools-original-example").remove()');need(await evalPage('!document.getElementById("devtools-original-example")'),'owned userscript DOM removal');
 const cssPath=path.join(repo,'development/samples/userstyle/offline-example.user.css'), css=await fs.readFile(cssPath,'utf8');sources.push({path:path.relative(repo,cssPath).replaceAll('\\','/'),sha256:await sha(cssPath)});
 const match=css.match(/@-moz-document domain\("example\.com"\) \{([\s\S]*)\}\s*$/);need(!!match,'manager CSS domain wrapper recognized as data');
 // The manager-only wrapper is parsed by this explicit host adapter, not Chrome.
 await evalPage(`(()=>{const s=document.createElement('style');s.id='owned-userstyle';s.textContent=${JSON.stringify(match[1])};document.head.append(s)})()`);
 need(await evalPage('getComputedStyle(document.body).backgroundColor==="rgb(245, 246, 248)"'),'original userstyle inner rules affect actual computed style');
 await evalPage('document.getElementById("owned-userstyle").remove()');need(await evalPage('getComputedStyle(document.body).backgroundColor!=="rgb(245, 246, 248)"'),'owned userstyle removal restores original style');
 for(const denied of ['https://example.com.evil/','http://example.com/','https://other.invalid/']){if(hostAllows(denied))await evalPage(script);}need(await evalPage('!document.getElementById("devtools-original-example")'),'explicit test-host scope negatives do not inject DOM');
 const media=await evalPage(`(async()=>{const f=new FontFace('OwnedJetBrains','url(/font.woff2)');await f.load();document.fonts.add(f);const c=document.createElement('canvas');c.width=300;c.height=80;const x=c.getContext('2d');x.font='24px OwnedJetBrains';const a=x.measureText('iiii').width,b=x.measureText('WWWW').width;x.fillText('DevTools 123',0,32);const pixels=x.getImageData(0,0,300,80).data;let ink=0;for(let i=3;i<pixels.length;i+=4)if(pixels[i])ink++;const image=new Image();image.src='/check.svg';await image.decode();x.clearRect(0,0,300,80);x.drawImage(image,0,0);let iconPixels=0;const icon=x.getImageData(0,0,30,30).data;for(let i=3;i<icon.length;i+=4)if(icon[i])iconPixels++;const sample=document.createElement('span');sample.style.fontFamily='OwnedJetBrains';sample.textContent='Owned font';document.body.append(sample);const computed=getComputedStyle(sample).fontFamily.includes('OwnedJetBrains');sample.remove();return {fontLoaded:f.status==='loaded'&&document.fonts.check('24px OwnedJetBrains'),mono:Math.abs(a-b)<.01,computed,ink,iconWidth:image.naturalWidth,iconPixels}})()`);
 need(media.fontLoaded&&media.mono&&media.computed&&media.ink>20,'pinned local font loads and renders monospace pixels',media);need(media.iconWidth>0&&media.iconPixels>10,'pinned local SVG decodes and renders pixels');
 await screenshot('browser.png');need(exceptions.length===0&&consoleErrors.length===0,'no page exceptions or console errors');
 need(pageRequests.every(u=>new URL(u).origin===origin),'page requested only owned localhost resources');
 await fs.writeFile(path.join(root,'result.json'),JSON.stringify({valid:false,nonce:marker.nonce,checks,version,sources,media,consoleErrors,exceptions,pageRequests,limitations:['CDP/browser events, not physical keyboard or screen reader certification','CSS zoom, not browser chrome zoom','Explicit DOM/style injection; no manager grant/storage/installation proof','Page interception and isolated profile, not an OS network sandbox']},null,2));
 const exited=once(child,'exit');await cdp('Browser.close');closed=true;
 await timeout(exited,5000,'Chrome exit');
 ws.close();await new Promise(resolve=>server.close(resolve));server=null;
 const actualRoot=await fs.realpath(root),actualProfile=await fs.realpath(profile);const rootStat=await fs.lstat(root),profileStat=await fs.lstat(profile);if(rootStat.isSymbolicLink()||profileStat.isSymbolicLink()||actualProfile.toLowerCase()!==path.join(actualRoot,'profile').toLowerCase())throw Error('Profile cleanup target changed');await fs.rm(actualProfile,{recursive:true,maxRetries:5,retryDelay:100});
 const result=JSON.parse(await fs.readFile(path.join(root,'result.json'),'utf8'));result.valid=true;result.profileDeleted=true;result.chromeExitCode=child.exitCode;result.serverClosed=true;await fs.writeFile(path.join(root,'result.json'),JSON.stringify(result,null,2));
 console.log(`Local browser passed ${checks.length} checks: ${root}/result.json`);
}
try{await main()}catch(error){if(ownedRoot)await fs.writeFile(path.join(root,'failure.json'),JSON.stringify({valid:false,error:error.stack,checks,exceptions,consoleErrors},null,2),{flag:'wx'});console.error(error);process.exitCode=1;}finally{
 if(ws&&ws.readyState===WebSocket.OPEN)ws.close();
 if(child&&child.exitCode===null){const killer=spawn('taskkill.exe',['/PID',String(child.pid),'/T','/F'],{stdio:'ignore',windowsHide:true});await timeout(once(killer,'exit'),5000,'owned Chrome cleanup').catch(()=>{});}
 if(server)await new Promise(resolve=>server.close(resolve));
}
