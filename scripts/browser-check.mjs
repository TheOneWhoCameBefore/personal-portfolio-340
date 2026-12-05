import fs from 'node:fs/promises';
import syncfs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import {spawn} from 'node:child_process';
import {fileURLToPath,pathToFileURL} from 'node:url';
const root = fileURLToPath(new URL('../',import.meta.url));
const site = path.join(root,'site');
const submission = JSON.parse(await fs.readFile(path.join(root,'content','final-submission.json'),'utf8'));
const pdfOnly = process.argv.includes('--pdf');
const fileOnly = process.argv.includes('--file-only');
const shots = path.join(root,'tmp','final-browser-screenshots');
await fs.mkdir(shots,{recursive:true});
const browserCandidates = ['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'];
const executable = browserCandidates.find(p=>syncfs.existsSync(p));
if (!executable) throw new Error('An installed Chrome or Edge browser is required.');
const mime={'.html':'text/html; charset=utf-8','.css':'text/css; charset=utf-8','.svg':'image/svg+xml','.csv':'text/csv; charset=utf-8','.cir':'text/plain; charset=utf-8','.png':'image/png','.jpg':'image/jpeg'};
const server=http.createServer(async(req,res)=>{
  try{
    const pathname=decodeURIComponent(new URL(req.url,'http://localhost').pathname);
    const target=path.resolve(site,'.'+pathname+(pathname.endsWith('/')?'index.html':''));
    if(!target.startsWith(site+path.sep)){res.writeHead(403);res.end();return;}
    const bytes=await fs.readFile(target);
    res.writeHead(200,{'Content-Type':mime[path.extname(target)]||'application/octet-stream','Cache-Control':'no-store'});
    res.end(bytes);
  }catch{res.writeHead(404);res.end('Not found');}
});
await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
const origin='http://127.0.0.1:'+server.address().port;
const profile=path.join(root,'tmp','browser-'+(pdfOnly?'pdf':'qa')+'-'+Date.now());
await fs.mkdir(profile,{recursive:true});
const proc=spawn(executable,['--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check','--disable-extensions','--disable-background-networking','--disable-component-update','--disable-sync','--metrics-recording-only','--remote-debugging-address=127.0.0.1','--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],{windowsHide:true,stdio:['ignore','ignore','pipe']});
let launchError=null;
proc.on('error',e=>{launchError=e;});
proc.stderr.on('data',()=>{});
const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms));
let client=null;
try{
  let debugPort;
  for(let i=0;i<120;i++){
    if(launchError)throw launchError;
    try{debugPort=(await fs.readFile(path.join(profile,'DevToolsActivePort'),'utf8')).split(/\r?\n/)[0];if(debugPort)break;}catch{}
    if(proc.exitCode!==null)throw new Error('Browser exited with code '+proc.exitCode);
    await sleep(100);
  }
  if(!debugPort)throw new Error('Browser debugging endpoint did not start.');
  const targets=await(await fetch('http://127.0.0.1:'+debugPort+'/json/list')).json();
  const target=targets.find(x=>x.type==='page');
  const ws=new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((resolve,reject)=>{ws.addEventListener('open',resolve,{once:true});ws.addEventListener('error',reject,{once:true});});
  let serial=0;const pending=new Map(),listeners=new Map();
  ws.addEventListener('message',event=>{
    const message=JSON.parse(event.data);
    if(message.id){const p=pending.get(message.id);if(p){pending.delete(message.id);message.error?p.reject(new Error(JSON.stringify(message.error))):p.resolve(message.result);}}
    else if(message.method){for(const fn of listeners.get(message.method)||[])fn(message.params);}
  });
  client={
    send(method,params={}){return new Promise((resolve,reject)=>{const id=++serial;pending.set(id,{resolve,reject});ws.send(JSON.stringify({id,method,params}));setTimeout(()=>{if(pending.has(id)){pending.delete(id);reject(new Error('CDP timeout: '+method));}},30000).unref();});},
    on(method,fn){if(!listeners.has(method))listeners.set(method,[]);listeners.get(method).push(fn);},
    once(method){return new Promise(resolve=>{const fn=params=>{listeners.set(method,listeners.get(method).filter(x=>x!==fn));resolve(params);};this.on(method,fn);});},
    close(){ws.close();}
  };
  await client.send('Page.enable');
  await client.send('Runtime.enable');
  await client.send('Log.enable');
  await client.send('Network.enable');
  const errors=[];let current='';
  client.on('Runtime.exceptionThrown',p=>errors.push({page:current,type:'exception',message:p.exceptionDetails.text}));
  client.on('Log.entryAdded',p=>{if(p.entry.level==='error')errors.push({page:current,type:'console',message:p.entry.text});});
  client.on('Network.loadingFailed',p=>{if(!p.canceled)errors.push({page:current,type:'network',message:p.errorText});});
  const evaluate=async expression=>{
    const result=await client.send('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true});
    if(result.exceptionDetails)throw new Error(result.exceptionDetails.text);
    return result.result.value;
  };
  async function navigate(relative){
    current=relative;
    const loaded=client.once('Page.loadEventFired');
    await client.send('Page.navigate',{url:relative.startsWith('file:')?relative:origin+'/'+relative});
    await Promise.race([loaded,sleep(15000).then(()=>{throw new Error('Load timeout '+relative);})]);
    await evaluate("Promise.race([Promise.all(Array.from(document.images).map(i=>{i.loading='eager';return i.decode().catch(()=>{});})).then(()=>document.fonts.ready),new Promise(r=>setTimeout(r,12000))]).then(()=>{window.scrollTo({top:0,left:0,behavior:'instant'});return true;})");
  }
  if(fileOnly){
    await client.send('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
    const results=[];
    for(const route of ['index.html','ecen340/index.html','artifacts/receiver-pcb/index.html','review.html']){
      await navigate(pathToFileURL(path.join(site,route)).href);
      const state=JSON.parse(await evaluate("JSON.stringify({title:document.title,protocol:location.protocol,brokenImages:Array.from(document.images).filter(i=>!i.complete||!i.naturalWidth).map(i=>i.getAttribute('src')),background:getComputedStyle(document.body).backgroundColor})"));
      results.push({page:route,...state});
    }
    const report={contentDate:submission.dateISO,passed:!errors.length&&results.every(x=>x.protocol==='file:'&&!x.brokenImages.length&&(x.page==='review.html'?x.background==='rgb(237, 240, 237)':x.background==='rgb(247, 246, 240)')),errors,results,scope:'Direct local-file opening of home, collection, PCB, and print views; CSS and images. Remote course upload/reviewer access remains untested.'};
    await fs.writeFile(path.join(root,'review','final-file-access-validation.json'),JSON.stringify(report,null,2));
    console.log(JSON.stringify(report,null,2));
    if(!report.passed)process.exitCode=1;
  }else if(pdfOnly){
    await client.send('Emulation.setDeviceMetricsOverride',{width:1200,height:1000,deviceScaleFactor:1,mobile:false});
    await navigate('review.html');
    const broken = await evaluate("Array.from(document.images).filter(i=>!i.naturalWidth).map(i=>i.src)");
    if (broken.length || errors.length) throw new Error("Print source failed to load: " + JSON.stringify({broken, errors}));
    await client.send('Emulation.setEmulatedMedia',{media:'print'});
    const result=await client.send('Page.printToPDF',{printBackground:true,preferCSSPageSize:true,displayHeaderFooter:true,headerTemplate:'<span></span>',footerTemplate:'<div style="width:100%;padding:0 16mm;font-family:Arial,sans-serif;font-size:10px;color:#49595a;display:flex;justify-content:space-between"><span>Joshua Svenson / EC EN 340</span><span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>',generateTaggedPDF:true,generateDocumentOutline:true});
    const output=path.join(root,'output','pdf',submission.pdf);
    await fs.mkdir(path.dirname(output),{recursive:true});
    const bytes=Buffer.from(result.data,'base64');
    await fs.writeFile(output,bytes);
    const report={contentDate:submission.dateISO,output:'output/pdf/'+submission.pdf,bytes:bytes.length,renderer:path.basename(executable),source:'site/review.html',headerFooter:'Custom course/page numbering only; no URL/date header',tagged:true,errors};
    await fs.writeFile(path.join(root,'review','final-pdf-export.json'),JSON.stringify(report,null,2));
    console.log(JSON.stringify(report,null,2));
    if(errors.length)process.exitCode=1;
  }else{
    const routes=[['home','index.html'],['collection','ecen340/index.html'],['simulation','artifacts/receiver-simulation/index.html'],['breadboard','artifacts/receiver-breadboard/index.html'],['pcb','artifacts/receiver-pcb/index.html'],['led','artifacts/led-characterization/index.html'],['review','review.html']];
    const results=[];
    for(const viewport of [{name:'desktop',width:1440,height:1000,mobile:false},{name:'mobile',width:390,height:844,mobile:true},{name:'narrow',width:320,height:720,mobile:true}]){
      await client.send('Emulation.setDeviceMetricsOverride',{width:viewport.width,height:viewport.height,deviceScaleFactor:1,mobile:viewport.mobile});
      for(const[name,route]of routes){
        console.log("Checking " + viewport.name + " " + route); await navigate(route);
        const state=await evaluate("JSON.stringify({title:document.title,width:innerWidth,scrollWidth:document.documentElement.scrollWidth,h1:document.querySelectorAll('h1').length,main:document.querySelectorAll('main').length,brokenImages:Array.from(document.images).filter(i=>!i.complete||!i.naturalWidth).map(i=>i.getAttribute('src')),details:document.querySelectorAll('details').length})");
        const parsed=JSON.parse(state);
        const failures=[];
        if(parsed.scrollWidth>parsed.width+1)failures.push('Page has horizontal overflow.');
        if(parsed.h1!==1||parsed.main!==1)failures.push('Unexpected primary heading or landmark count.');
        if(parsed.brokenImages.length)failures.push('Broken images: '+parsed.brokenImages.join(','));
        const contrasts=JSON.parse(await evaluate(String.raw`JSON.stringify((()=>{
const rgb=s=>{const m=s.match(/[\d.]+/g);return m?m.map(Number):[0,0,0];};
const lum=v=>{const c=v.slice(0,3).map(x=>{x/=255;return x<=.04045?x/12.92:Math.pow((x+.055)/1.055,2.4);});return .2126*c[0]+.7152*c[1]+.0722*c[2];};
const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT),bad=[];let n;
while(n=walker.nextNode()){const t=n.textContent.trim(),e=n.parentElement;if(!t||!e||e.closest('[aria-hidden="true"],script,style'))continue;const r=e.getBoundingClientRect(),c=getComputedStyle(e);if(!r.width||!r.height||c.visibility==='hidden')continue;let p=e,bg;while(p){const color=rgb(getComputedStyle(p).backgroundColor);if(color.length<4||color[3]>.99){bg=color;break;}p=p.parentElement;}bg=bg||[255,255,255];const l1=lum(rgb(c.color)),l2=lum(bg),ratio=(Math.max(l1,l2)+.05)/(Math.min(l1,l2)+.05);const large=parseFloat(c.fontSize)>=24||(parseFloat(c.fontSize)>=18.66&&parseInt(c.fontWeight)>=700);if(ratio<(large?3:4.5))bad.push({text:t.slice(0,65),ratio:Math.round(ratio*100)/100,color:c.color});}
return bad;
})())`));
        if(contrasts.length)failures.push('Text contrast findings: '+JSON.stringify(contrasts));
        results.push({page:route,viewport:viewport.name,...parsed,failures});
        if(viewport.name!=='narrow'){
          const shot=await client.send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
          await fs.writeFile(path.join(shots,name+'-'+viewport.name+'.png'),Buffer.from(shot.data,'base64'));
        }
        if(viewport.name==='desktop'&&parsed.details){
          await evaluate("document.querySelector('summary').focus();true");
          await client.send('Input.dispatchKeyEvent',{type:'keyDown',key:' ',code:'Space',windowsVirtualKeyCode:32});
          await client.send('Input.dispatchKeyEvent',{type:'keyUp',key:' ',code:'Space',windowsVirtualKeyCode:32});
          const opened=await evaluate("document.querySelector('details').open");
          if(!opened)results.at(-1).failures.push('Details failed to open with the keyboard.');
        }
      }
    }
    await client.send('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
    await navigate('index.html');
    await client.send('Input.dispatchKeyEvent',{type:'keyDown',key:'Tab',code:'Tab',windowsVirtualKeyCode:9});
    await client.send('Input.dispatchKeyEvent',{type:'keyUp',key:'Tab',code:'Tab',windowsVirtualKeyCode:9});
    const focus=JSON.parse(await evaluate("JSON.stringify({text:document.activeElement.textContent.trim(),className:document.activeElement.className,top:document.activeElement.getBoundingClientRect().top,outline:getComputedStyle(document.activeElement).outlineStyle})"));
    if(focus.className!=='skip-link'||focus.top<0||focus.outline==='none')errors.push({type:'keyboard',message:'Skip link focus failed',details:focus});
    await client.send('Emulation.setEmulatedMedia',{features:[{name:'prefers-reduced-motion',value:'reduce'}]});
    const reducedMotion=await evaluate("getComputedStyle(document.documentElement).scrollBehavior==='auto'");
    if(!reducedMotion)errors.push({type:'motion',message:'Reduced motion not honored.'});
    const report={contentDate:submission.dateISO,passed:!errors.length&&!results.some(x=>x.failures.length),renderer:path.basename(executable),pagesChecked:routes.length,viewportChecks:results.length,keyboardSkipLink:focus,keyboardDetails:'Space key tested on all four artifact pages',reducedMotion,errors,results,limitations:'DOM contrast and keyboard checks are targeted checks, not a complete WCAG or screen-reader audit. Remote reviewer/LMS access is not tested.'};
    await fs.writeFile(path.join(root,'review','final-browser-validation.json'),JSON.stringify(report,null,2));
    console.log(JSON.stringify({passed:report.passed,pagesChecked:report.pagesChecked,viewportChecks:report.viewportChecks,keyboardSkipLink:focus,reducedMotion,errors,failures:results.filter(x=>x.failures.length)},null,2));
    if(!report.passed)process.exitCode=1;
  }
}finally{
  if(client)client.close();
  proc.kill();
  server.closeAllConnections();
  await new Promise(resolve=>server.close(resolve));
}
