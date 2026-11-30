// Run: node builder/test_ui.mjs (install playwright-core outside the repo and
// set PLAYWRIGHT_CORE to its package directory if it is not on the module path).
import assert from 'node:assert/strict';
import http from 'node:http';
import {readFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {setTimeout as delay} from 'node:timers/promises';
const {chromium} = createRequire(import.meta.url)(process.env.PLAYWRIGHT_CORE || 'playwright-core');
const empty = {project:null, preview:'', files:{}, history:[]};
const initial = {...empty, history:[{role:'assistant',content:'Conversación recuperada.'}]};
let state = initial, postCount = 0, resets = 0, firstChat = true, failState = true;
const generated = {project:{title:'Café Sur'}, preview:'<!doctype html><style>h1{color:green}</style><h1>Café Sur</h1><a href="https://example.invalid/reservar">Reservar</a>', files:{'index.html':'<h1>Café Sur</h1>','style.css':'h1{color:green}'}};
const assets = {'/crea-con-ia/':['./public/index.html','text/html'], '/crea-con-ia/app.js':['./public/app.js','text/javascript'], '/crea-con-ia/builder.css':['./public/builder.css','text/css'], '/style.css':['../style.css','text/css']};
const server = http.createServer(async(req,res)=>{
  const path = new URL(req.url,'http://localhost').pathname;
  const json = (status,data)=>{res.writeHead(status,{'content-type':'application/json'});res.end(JSON.stringify(data));};
  if (path==='/api/state') {if(failState){failState=false;return json(503,{});}return json(200,state);}
  if (path==='/api/chat' || path==='/api/new') {
    const parts=[]; for await(const part of req)parts.push(part);
    assert.equal(req.method,'POST');const body=JSON.parse(Buffer.concat(parts));
    if(path==='/api/new'){assert.deepEqual(body,{});resets++;state=empty;return json(200,{});}
    postCount++;assert.deepEqual(body,{message:'Crear un café'});await delay(300);
    if(firstChat){firstChat=false;return json(503,{});}
    state={...generated,history:[...initial.history,{role:'user',content:body.message},{role:'assistant',content:'Cambio aplicado.'}]};return json(200,{...generated,reply:'Cambio aplicado.'});
  }
  if(path==='/api/export'){res.writeHead(200,{'Content-Type':'application/zip','Content-Disposition':'attachment; filename=proyecto.zip'});return res.end(Buffer.concat([Buffer.from('PK\x05\x06','binary'),Buffer.alloc(18)]));}
  if(assets[path]){const [file,type]=assets[path];try{const bytes=await readFile(new URL(file,import.meta.url));res.writeHead(200,{'content-type':type+'; charset=utf-8'});return res.end(bytes);}catch{}}
  res.writeHead(404);res.end();
});
await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
let browser;
try {
  browser=await chromium.launch(process.env.CHROME_PATH?{executablePath:process.env.CHROME_PATH}:{channel:'chrome'});
  const page=await browser.newPage({viewport:{width:1280,height:900}}); page.setDefaultTimeout(4500);
  const errors=[],external=[]; page.on('pageerror',e=>errors.push(e.message));
  const origin=`http://127.0.0.1:${server.address().port}`;
  await page.route('**/*',route=>{if(new URL(route.request().url()).origin!==origin){external.push(route.request().url());return route.abort();}return route.continue();});
  const response=await page.goto(origin+'/crea-con-ia/'); assert.equal(response.status(),200,'Builder document must exist');
  await page.getByRole('button',{name:'Reintentar conexión'}).click();
  await page.getByText('Conversación recuperada.').waitFor();
  console.log('PASS: recovery from initial error and restored chat');
  const btn=name=>page.getByRole('button',{name,exact:true});
  const input=page.getByLabel('Tu mensaje');
  assert(await btn('Descargar ZIP').isDisabled());
  await input.fill('Crear un café');await btn('Enviar').click();
  await page.waitForFunction(()=>document.querySelector('#message').disabled);
  assert(await btn('Nuevo proyecto').isDisabled());
  await page.getByText(/No se pudo completar/).waitFor();
  assert.equal(await input.inputValue(),'Crear un café');
  await btn('Enviar').click();await page.getByText('Cambio aplicado.').waitFor();
  assert.equal(postCount,2);assert.equal(await page.getByText('Crear un café',{exact:true}).count(),1);
  await page.frameLocator('iframe').getByRole('heading',{name:'Café Sur'}).waitFor();
  assert.equal(await page.locator('iframe').getAttribute('sandbox'),'');
  assert.equal(await page.frameLocator('iframe').getByText('Reservar').getAttribute('href'),null);
  await page.frameLocator('iframe').getByText('Reservar').click();
  assert.equal(page.frames()[1].url(),'about:srcdoc');
  await btn('Archivos').click();await page.locator('#source').waitFor();
  assert.equal(await page.locator('#source').innerText(),'<h1>Café Sur</h1>');
  await page.getByLabel('Archivo del proyecto').selectOption('style.css');assert.equal(await page.locator('#source').innerText(),'h1{color:green}');
  const downloaded=page.waitForEvent('download'); await btn('Descargar ZIP').click();const zip=await downloaded;
  assert.equal(zip.suggestedFilename(),'proyecto.zip');assert.equal((await readFile(await zip.path())).subarray(0,2).toString(),'PK');
  page.once('dialog',d=>d.dismiss());await btn('Nuevo proyecto').click();assert.equal(resets,0);
  page.once('dialog',d=>d.accept());await btn('Nuevo proyecto').click();await page.getByText(/¿Qué sitio quieres crear/).waitFor();assert.equal(resets,1);assert(await btn('Descargar ZIP').isDisabled());
  console.log('PASS: loading, retry without duplicate messages, preview isolation, source selection, ZIP and reset');
  state={...generated,history:[]};await page.reload();await page.frameLocator('iframe').getByText('Café Sur').waitFor();
  const frame=page.locator('iframe'), chat=page.locator('.chat'), output=page.locator('.output');
  assert((await output.boundingBox()).x >= (await chat.boundingBox()).x + (await chat.boundingBox()).width,'desktop columns');
  const full=(await frame.boundingBox()).width;await btn('Móvil').click();assert((await frame.boundingBox()).width<full);await btn('Escritorio').click();assert.equal((await frame.boundingBox()).width,full);
  for(const width of [768,390,320]){await page.setViewportSize({width,height:800});assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'no horizontal overflow at '+width);assert((await output.boundingBox()).y >= (await chat.boundingBox()).y + (await chat.boundingBox()).height,'stacked at '+width);}
  assert.deepEqual(errors,[]);assert.deepEqual(external,[]);assert.equal(await page.evaluate(()=>localStorage.length+sessionStorage.length),0);
  console.log('PASS: desktop, mobile preview size, stacked 768/390/320px, no external requests, storage or JS errors');
  const home=await readFile(new URL('../index.html',import.meta.url),'utf8');
  for(const [host,expected] of [[origin,1],['https://example.test',0]]){
    await page.route(host+'/',r=>r.fulfill({contentType:'text/html',body:home}));
    await page.goto(host+'/',{waitUntil:'domcontentloaded'});
    assert.equal(await page.locator('.nav-links a[href="/crea-con-ia/"]').count(),expected,'development-only homepage link');
  }
  console.log('PASS: homepage link exists only on loopback');
} catch(error){console.error(error.message);process.exitCode=1;} finally {await browser?.close();server.closeAllConnections();await new Promise(r=>server.close(r));}
