// Node 22+ sin dependencias: CHROMIUM_PATH=/ruta/chrome node factory/tests/browser_pilot.mjs
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import {existsSync} from 'node:fs';
import {mkdtemp,readFile,mkdir,writeFile,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {setTimeout as wait} from 'node:timers/promises';
const target=new URL('../products/psicologia/index.html',import.meta.url), evidence=new URL('../evidence/psicologia.png',import.meta.url);
const binary=[process.env.CHROMIUM_PATH,'C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe','/usr/bin/chromium','/usr/bin/google-chrome','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'].find(x=>x&&existsSync(x));
assert(binary,'Define CHROMIUM_PATH con un ejecutable Chromium');
const profile=await mkdtemp(join(process.env.TMPDIR||tmpdir(),'umbral-'));
const proc=spawn(binary,['--headless=new','--disable-background-networking','--no-first-run','--remote-debugging-port=0',`--user-data-dir=${profile}`,'about:blank'],{stdio:'ignore'});
const stopped=once(proc,'exit'); let socket;
try{
 let port;for(let i=0;i<100&&!port;i++){try{port=(await readFile(join(profile,'DevToolsActivePort'),'utf8')).split('\n')[0].trim()}catch{await wait(100)}}assert(port,'No se inició Chromium');
 const root=`http://127.0.0.1:${port}`, page=(await (await fetch(root+'/json/list')).json()).find(t=>t.type==='page');
 console.log((await (await fetch(root+'/json/version')).json()).Browser);
 socket=new WebSocket(page.webSocketDebuggerUrl);await Promise.race([once(socket,'open'),wait(5000).then(()=>{throw Error('Falló la conexión DevTools: '+page.webSocketDebuggerUrl)})]);let seq=0;const calls=new Map(),errors=[],external=[];
 socket.onmessage=e=>{const m=JSON.parse(e.data);if(m.id){const handlers=calls.get(m.id);if(handlers){calls.delete(m.id);m.error?handlers[1](Error(m.error.message)):handlers[0](m.result)}}if(m.method==='Runtime.exceptionThrown'||m.method==='Log.entryAdded'&&m.params.entry.level==='error')errors.push(m.params);if(m.method==='Network.requestWillBeSent'&&/^https?:/.test(m.params.request.url))external.push(m.params.request.url)};
 function c(method,params={}){return new Promise((res,rej)=>{const id=++seq;const timer=setTimeout(()=>rej(Error('Tiempo agotado: '+method+' '+JSON.stringify(params))),6000);calls.set(id,[x=>{clearTimeout(timer);res(x)},x=>{clearTimeout(timer);rej(x)}]);socket.send(JSON.stringify({id,method,params}))})}
 async function ev(expression){const r=await c('Runtime.evaluate',{expression,returnByValue:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.text);return r.result.value}
 async function click(selector){const [x,y]=await ev(`(()=>{const el=document.querySelector(${JSON.stringify(selector)});el.scrollIntoView({block:'center'});const r=el.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()`);for(const type of ['mousePressed','mouseReleased'])await c('Input.dispatchMouseEvent',{type,x,y,button:'left',clickCount:1})}
 async function key(key,code){for(const type of ['keyDown','keyUp'])await c('Input.dispatchKeyEvent',{type,key,code:key,windowsVirtualKeyCode:code,nativeVirtualKeyCode:code,...(key==='Enter'&&type==='keyDown'?{text:'\r',unmodifiedText:'\r'}:{})})}
 await Promise.all(['Page','Network','Runtime','Log'].map(x=>c(x+'.enable')));await c('Network.emulateNetworkConditions',{offline:true,latency:0,downloadThroughput:0,uploadThroughput:0});
 for(const width of [320,390,660,768,1024,1440]){
 await c('Emulation.setDeviceMetricsOverride',{width,height:900,deviceScaleFactor:1,mobile:false});await c('Page.navigate',{url:target.href});for(let i=0;i<100;i++){if(await ev("document.readyState==='complete'&&!!document.querySelector('#titular')"))break;await wait(20)}
 assert(await ev("document.documentElement.lang==='es'&&!document.querySelector('script,form,input,textarea,iframe')"));assert(await ev('document.documentElement.scrollWidth<=document.documentElement.clientWidth'),`Desborde a ${width}`);
 if(width===1440){await ev('scrollTo(0,0)');await mkdir(new URL('../evidence/',import.meta.url),{recursive:true});await writeFile(evidence,Buffer.from((await c('Page.captureScreenshot',{format:'png'})).data,'base64'))}
 await click('.portada button');assert(await ev("document.querySelector('#muestra').matches(':popover-open')"));for(const n of [1,2]){await click(`#muestra details:nth-of-type(${n}) summary`);assert(await ev(`document.querySelector('#muestra details:nth-of-type(${n})').open&&document.querySelectorAll('#muestra details[open]').length===1`))}
 assert(await ev("document.querySelector('#muestra').scrollWidth===document.querySelector('#muestra').clientWidth"));await key('Escape',27);assert(!await ev("document.querySelector(':popover-open')!==null"));await click('.portada button');await click('#muestra button');assert(!await ev("!!document.querySelector(':popover-open')"));
 await click('nav a[href="#enfoque"]');assert.equal(await ev('location.hash'),'#enfoque');await click('nav a[href="#preguntas"]');assert.equal(await ev('location.hash'),'#preguntas');for(const n of [1,2,3]){const s=`#preguntas details:nth-of-type(${n})`;await click(s+' summary');assert(await ev(`document.querySelector('${s}').open`));await key('Enter',13);assert(!await ev(`document.querySelector('${s}').open`))}await click('footer a');assert.equal(await ev('location.hash'),'#inicio');console.log(`${width}px OK: navegación, FAQ, muestra, teclado y ancho`);
 }
 assert.deepEqual(errors,[]);assert.deepEqual(external,[]);console.log('Sin errores ni solicitudes HTTP(S). Captura: '+evidence.href);
}catch(err){console.error(err);process.exitCode=1}finally{
 if(socket?.readyState===WebSocket.OPEN) socket.send(JSON.stringify({id:999999,method:'Browser.close'}));
 await Promise.race([stopped,wait(2000)]);
 if(proc.exitCode===null&&proc.signalCode===null) proc.kill();
 socket?.close();proc.unref();
 await Promise.race([rm(profile,{recursive:true,force:true,maxRetries:0}).catch(()=>console.warn('Perfil temporal aún bloqueado; se conserva en scratch.')),wait(2000).then(()=>console.warn('Límite de limpieza del perfil temporal.'))]);
}
// Some Windows Chromium builds keep the DevTools transport alive after close.
process.exit(process.exitCode??0);
