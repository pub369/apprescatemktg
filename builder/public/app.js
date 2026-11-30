'use strict';
const $ = id => document.getElementById(id);
let busy = false, ready = false, projectFiles = {};
function controls() {
  $('message').disabled = busy || !ready;
  $('send').disabled = $('message').disabled || !$('message').value.trim();
  $('reset').disabled = busy || !ready;
  $('export').disabled = busy || !ready || !Object.keys(projectFiles).length;
  $('retry').disabled = busy;
}
async function request(endpoint, body) {
  const result = await fetch('/api/' + endpoint, {method: body ? 'POST' : 'GET', mode:'same-origin', credentials:'same-origin', cache:'no-store', redirect:'error', signal:AbortSignal.timeout(endpoint === 'chat' ? 210000 : 20000), ...(body && {headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})});
  if (!result.ok) {const detail = await result.json().catch(()=>({})); throw new Error(typeof detail.error === 'string' ? detail.error : 'No se pudo completar la solicitud.');}
  return result;
}
function message(role, text) {
  const row = document.createElement('div'), who = document.createElement('strong'), content = document.createElement('p');
  row.className = role === 'user' ? 'entry user' : 'entry';
  who.textContent = role === 'user' ? 'Tú' : 'Asistente'; content.textContent = text;
  row.append(who,content); $('history').append(row); $('history').scrollTop = $('history').scrollHeight;
}
function history(entries) {
  $('history').replaceChildren();
  if (!entries.length) {const p=document.createElement('p');p.className='hint';p.textContent='¿Qué sitio quieres crear? Cuéntame de qué trata y a quién va dirigido.'; $('history').append(p);}
  for(const entry of entries) message(entry.role,entry.content);
}
async function load() {
  if(busy) return;
  busy=true; ready=false; controls(); $('retry').hidden=true; $('status').textContent='Conectando con el taller…';
  try {const state=await (await request('state')).json(); history(state.history); showProject(state); ready=true; $('status').textContent='Sesión temporal conectada.';}
  catch { $('status').textContent='No se pudo recuperar la sesión.'; $('retry').hidden=false; }
  finally { busy=false; controls(); }
}
$('retry').addEventListener('click',load); $('message').addEventListener('input',controls);

// Parse in a disconnected template: no document loads while we remove navigation.
// The backend already escapes project fields. Only static layout and basic SVG
// reach the permissionless frame; preserve the original files for export.
function previewDocument(html) {
  const template=document.createElement('template'); template.innerHTML=html;
  const tags=new Set('style main header footer nav aside section article div span small strong b em i ul ol li h1 h2 h3 h4 h5 h6 p a br hr figure figcaption blockquote pre code table thead tbody tr th td svg g path rect circle ellipse line polygon polyline'.split(' '));
  const attrs=new Set('id class lang dir style role aria-hidden aria-label viewBox fill stroke stroke-width stroke-linecap stroke-linejoin d transform x y width height rx ry cx cy r x1 x2 y1 y2 points'.split(' '));
  for(const el of template.content.querySelectorAll('*')) {
    if(!tags.has(el.localName)){el.remove();continue;}
    for(const a of [...el.attributes]) if(!attrs.has(a.name)) el.removeAttributeNode(a);
  }
  return `<!doctype html><html lang="es"><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"><meta name="viewport" content="width=device-width,initial-scale=1"></head><body>${template.innerHTML}</body></html>`;
}
$('desktop').onclick=() => device(false); $('mobile').onclick=() => device(true);
function device(narrow) {
  $('frame').classList.toggle('narrow',narrow); $('desktop').setAttribute('aria-pressed',String(!narrow)); $('mobile').setAttribute('aria-pressed',String(narrow));
}
function pane(files) {
  $('files-area').hidden=!files; $('preview-area').hidden=files;
  $('code').setAttribute('aria-pressed',String(files)); $('view').setAttribute('aria-pressed',String(!files));
}
function showProject({project,preview,files}) {
  projectFiles=files || {}; const names=Object.keys(projectFiles), prior=$('files').value;
  $('project').textContent=project?.title || 'Tu proyecto'; $('frame').hidden=!preview; $('placeholder').hidden=!!preview;
  if(preview) $('frame').srcdoc=previewDocument(preview); else $('frame').removeAttribute('srcdoc');
  $('files').replaceChildren(...names.map(name=>new Option(name,name)));
  if(names.includes(prior)) $('files').value=prior; else if(names.includes('index.html')) $('files').value='index.html';
  $('source').textContent=projectFiles[$('files').value] || ''; $('code').disabled=!names.length;
  if(!names.length) pane(false);
}
$('files').onchange=()=>{ $('source').textContent=projectFiles[$('files').value] || ''; };
$('code').onclick=()=>pane(true); $('view').onclick=()=>pane(false);
async function run(label, action) {
  if(!ready || busy) return; busy=true; controls(); $('status').textContent=label;
  try { $('status').textContent=await action(); }
  catch(e) { $('status').textContent=(e.name==='TimeoutError'?'Se agotó el tiempo de espera.':e instanceof TypeError?'No se pudo conectar con el taller.':e.message)+' Puedes volver a intentarlo.'; }
  finally { busy=false; controls(); }
}
$('compose').onsubmit=async event=>{
  event.preventDefault(); const text=$('message').value.trim(); if(!text || busy || !ready)return;
  await run('El asistente está preparando una respuesta…',async()=>{
    const state=await (await request('chat',{message:text})).json(); showProject(state);
    $('history').querySelector('.hint')?.remove(); message('user',text);message('assistant',state.reply);$('message').value='';return 'Respuesta recibida.';
  }); $('message').focus({preventScroll:true});
};
$('reset').onclick=()=>{
  if(!confirm('¿Empezar un proyecto nuevo? Se borrarán la conversación y los archivos de esta sesión.'))return;
  run('Iniciando un proyecto nuevo…',async()=>{
    await request('new',{}); showProject({}); history([]); $('message').value='';return 'Proyecto nuevo. Describe tu idea.';
  });
};
$('export').onclick=()=>run('Preparando la descarga…',async()=>{
  const res=await request('export');if(!/^application\/zip\b/i.test(res.headers.get('content-type') || ''))throw new Error('No se recibió un archivo ZIP.');
  const url=URL.createObjectURL(await res.blob());const link=document.createElement('a');link.href=url;link.download='proyecto.zip';link.click();setTimeout(()=>URL.revokeObjectURL(url),1500);return 'Descarga iniciada.';
});
load();
