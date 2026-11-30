"""Loopback development server. Run `python -m builder.server` from repo root."""
import copy
from collections import deque
from http.client import LineTooLong
from dataclasses import dataclass, field, fields
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import os
from pathlib import Path
import re
import secrets
import socket
import threading
from time import monotonic

if __package__:
    from . import render
else:
    import render

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = {'/':'index.html', '/index.html':'index.html', '/crea-con-ia/':'builder/public/index.html',
          '/crea-con-ia/app.js':'builder/public/app.js', '/crea-con-ia/builder.css':'builder/public/builder.css'}
for name in ('style.css','visit-counter.js','descargas.html','img/portada.gif','img/web1.png','img/web3.png','img/wwwforja.png','img/apprescate-sello.png',
             'downloads/plantilla-web-gratis.html','downloads/plantilla-pasteleria.html','downloads/diagnostico-marca.csv','downloads/plan-marketing.csv','downloads/plantilla-foda.csv',
             'downloads/factory/psicologia/1.0.0/vista.html','downloads/factory/psicologia/1.0.0/psicologia.zip'):
    PUBLIC['/'+name]=name
TYPES={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.gif':'image/gif','.png':'image/png','.zip':'application/zip','.csv':'text/csv; charset=utf-8'}
COOKIE='apprescates_builder'
PHONE=re.compile(r'(?<!\S)https://wa\.me/([1-9][0-9]{7,14})(?=\s|$)')

@dataclass(frozen=True)
class Limits:
    header_bytes:int=16384
    body_bytes:int=8192
    message_chars:int=2000
    history_pairs:int=8
    threads:int=10
    sessions:int=48
    ttl:float=1800.
    socket_seconds:float=8.
    model_seconds:float=150.
    model_slots:int=1
    window:float=600.
    requests:int=900
    ip_requests:int=600
    global_calls:int=40
    ip_calls:int=24
    session_calls:int=12

    def __post_init__(self):
        for f in fields(self):
            n=getattr(self,f.name)
            if type(n) not in ((int,) if f.type is int else (int,float)) or not math.isfinite(n) or n<=0: raise ValueError('Límite inválido: '+f.name)

    @classmethod
    def environment(cls):
        return cls(**{f.name:f.type(os.environ['BUILDER_'+f.name.upper()]) for f in fields(cls) if 'BUILDER_'+f.name.upper() in os.environ})

@dataclass
class Session:
    seen:float=field(default_factory=monotonic)
    project:dict|None=None
    phone:str|None=None
    history:list=field(default_factory=list)
    pending:str=''
    calls:int=0
    busy:bool=False

class Problem(Exception):
    def __init__(self,status,message): self.status=status; self.message=message

def demand(ok,status,msg):
    if not ok: raise Problem(status,msg)

def unique(pairs):
    out=dict(pairs)
    if len(out)!=len(pairs): raise ValueError('Duplicado')
    return out

class LocalServer(ThreadingHTTPServer):
    daemon_threads=True
    request_queue_size=12
    def __init__(self,port,model,limits):
        self.model=model; self.limits=limits
        self.lock=threading.RLock(); self.sessions={}; self.rates={}; self.deadlines={}; self.rejected=set()
        self.workers=threading.BoundedSemaphore(limits.threads); self.models=threading.BoundedSemaphore(limits.model_slots)
        super().__init__(('127.0.0.1',port), Handler)

    def rate(self, keys):
        now=monotonic()
        with self.lock:
            for key,n in keys:
                q=self.rates.setdefault(key,deque())
                while q and q[0] <= now-self.limits.window: q.popleft()
                if len(q)>=n: return False
            for key,_ in keys: self.rates[key].append(now)
            return True

    def service_actions(self):
        now=monotonic()
        with self.lock:
            for k,v in list(self.sessions.items()):
                if not v.busy and now-v.seen >= self.limits.ttl: del self.sessions[k]
            for k,q in list(self.rates.items()):
                if not q or q[-1]<=now-self.limits.window: del self.rates[k]
            for sock,end in list(self.deadlines.items()):
                if now>=end:
                    try: sock.shutdown(socket.SHUT_RDWR)
                    except OSError: pass
                    del self.deadlines[sock]

    def process_request(self,sock,addr):
        l=self.limits; sock.settimeout(l.socket_seconds)
        allowed=self.rate([('http',l.requests),(('http',addr[0]),l.ip_requests)])
        if not self.workers.acquire(False):
            try: sock.sendall(b'HTTP/1.0 429 Too Many Requests\r\nConnection: close\r\nContent-Length: 0\r\n\r\n')
            except OSError: pass
            self.shutdown_request(sock); return
        with self.lock:
            self.deadlines[sock]=monotonic()+l.socket_seconds
            if not allowed: self.rejected.add(sock)
        try: super().process_request(sock,addr)
        except BaseException:
            with self.lock: self.deadlines.pop(sock,None); self.rejected.discard(sock)
            self.workers.release(); raise

    def process_request_thread(self,sock,addr):
        try: super().process_request_thread(sock,addr)
        finally:
            with self.lock: self.deadlines.pop(sock,None); self.rejected.discard(sock)
            self.workers.release()

    def handle_error(self,*args): pass  # no request data or exception details logged

    def session(self,token):
        now=monotonic()
        with self.lock:
            s=self.sessions.get(token)
            if s and not s.busy and now-s.seen>=self.limits.ttl:
                del self.sessions[token]; s=None
            if s is not None:
                s.seen=now; return s,None
            demand(len(self.sessions)<self.limits.sessions,429,'Hay demasiadas sesiones. Intenta más tarde.')
            token=secrets.token_urlsafe(32); s=Session(); self.sessions[token]=s
            return s,token

    def generate(self,s,message,ip):
        l=self.limits
        with self.lock:
            demand(not s.busy,409,'Ya hay una generación en curso.')
            demand(s.calls<l.session_calls,429,'Llegaste al límite de esta sesión.')
            demand(self.models.acquire(False),429,'El modelo está ocupado. Intenta más tarde.')
            if not self.rate([('model',l.global_calls),(('model',ip),l.ip_calls)]):
                self.models.release(); raise Problem(429,'Se alcanzó el límite temporal del modelo.')
            s.busy=True; s.calls+=1; current=copy.deepcopy(s.project); pending=s.pending
        ready=threading.Event(); answers=[]
        context=((pending+'\nRespuesta: '+message) if pending else message)[-2400:]
        def work():
            try: answers.append(self.model(context,current))
            except Exception: pass
            finally: self.models.release(); ready.set()
        try:
            try: threading.Thread(target=work,daemon=True).start()
            except RuntimeError:
                self.models.release(); raise Problem(503,'No se pudo iniciar el modelo.')
            demand(ready.wait(l.model_seconds),504,'El modelo local superó el tiempo disponible.')
            demand(bool(answers),502,'El modelo local no respondió. Comprueba el servicio y vuelve a intentar.')
            result=answers[0]; phone=s.phone; link=PHONE.search(message)
            if link: phone=link.group(1)
            try:
                if type(result) is not dict: raise ValueError()
                if set(result)=={'question'}:
                    reply=render.text(result['question'],650); project=s.project
                    next_pending=(context+'\nPregunta: '+reply)[-l.message_chars:]
                elif set(result)=={'project'}:
                    project=render.project(result['project']); next_pending=''
                    reply='Proyecto actualizado. Puedes revisar la vista previa o descargar el ZIP.'
                    if not phone and 'whatsapp' in context.casefold():
                        reply+=' Para activar WhatsApp, envía tu enlace https://wa.me/ seguido del número internacional, sin + ni espacios.'
                else: raise ValueError()
            except ValueError: raise Problem(502,'La respuesta del modelo no tiene el formato esperado.') from None
            with self.lock:
                s.project=project; s.phone=phone; s.pending=next_pending
                s.history=(s.history+[{'role':'user','content':message},{'role':'assistant','content':reply}])[-2*l.history_pairs:]
                return self.state(s,reply)
        finally:
            with self.lock: s.busy=False; s.seen=monotonic()

    def state(self,s,reply=None):
        with self.lock:
            p=s.project; phone=s.phone; history=list(s.history)
        preview,files=render.artifacts(p,phone) if p else ('',{})
        return dict(project=p,preview=preview,files=files)|({'history':history} if reply is None else {'reply':reply})

class Handler(BaseHTTPRequestHandler):
    server_version='Builder'; sys_version=''; protocol_version='HTTP/1.0'
    def parse_request(self):
        # The stdlib limits each line and the number of fields. Also cap their
        # cumulative size before parsing/allocating the full header block.
        stream=self.rfile
        class HeaderReader:
            remaining=self.server.limits.header_bytes-len(self.raw_requestline)
            def readline(reader,limit):
                if reader.remaining<1: raise LineTooLong('header')
                data=stream.readline(min(limit,reader.remaining+1)); reader.remaining-=len(data)
                if reader.remaining<0: raise LineTooLong('header')
                return data
        self.rfile=HeaderReader()
        try: return super().parse_request()
        finally: self.rfile=stream
    def log_message(self,*args): pass
    def send_error(self,code,message=None,explain=None): self.respond(code,{'error':'Solicitud no válida.'})
    def respond(self,code,data,mime='application/json; charset=utf-8',download=False,home=False):
        if not isinstance(data,bytes): data=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(code); self.send_header('Content-Type',mime); self.send_header('Content-Length',str(len(data)))
        for k,v in {'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer','Cross-Origin-Resource-Policy':'same-origin','X-Frame-Options':'SAMEORIGIN','Connection':'close'}.items(): self.send_header(k,v)
        self.close_connection=True
        scripts="'self' 'unsafe-inline'" if home else "'self'"
        self.send_header('Content-Security-Policy',f"default-src 'none'; script-src {scripts}; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-src 'self' about:; font-src 'self'; frame-ancestors 'self'; base-uri 'none'; form-action 'none'; object-src 'none'")
        token=getattr(self,'newtoken',None)
        if token: self.send_header('Set-Cookie',f'{COOKIE}={token}; Path=/api/; SameSite=Strict; HttpOnly')
        if download: self.send_header('Content-Disposition','attachment; filename="proyecto.zip"')
        self.end_headers(); self.wfile.write(data)

    def body(self):
        demand(not self.headers.get_all('Transfer-Encoding') and not self.headers.get_all('Content-Encoding'),400,'Codificación no admitida.')
        demand(len(self.headers.get_all('Content-Type',[]))==1 and self.headers.get_content_type()=='application/json',415,'Se requiere JSON.')
        lens=self.headers.get_all('Content-Length',[])
        demand(len(lens)==1 and re.fullmatch(r'[0-9]{1,10}',lens[0]),400,'Falta la longitud válida.')
        n=int(lens[0]); demand(n<=self.server.limits.body_bytes,413,'El mensaje es demasiado grande.')
        raw=self.rfile.read(n); demand(len(raw)==n,400,'Solicitud incompleta.')
        try: data=json.loads(raw.decode('utf-8'),object_pairs_hook=unique)
        except (ValueError,RecursionError): raise Problem(400,'JSON no válido.') from None
        demand(type(data) is dict,400,'Se esperaba un objeto JSON.'); return data

    def handle_route(self):
        with self.server.lock:
            demand(self.connection not in self.server.rejected,429,'Demasiadas solicitudes. Intenta más tarde.')
        host=self.headers.get_all('Host',[]); port=self.server.server_address[1]
        demand(host in ([f'127.0.0.1:{port}'],[f'localhost:{port}']),403,'Origen no permitido.')
        path=self.path.partition('?')[0]; is_post=self.command=='POST'
        if is_post:
            demand(self.headers.get_all('Origin',[])==['http://'+host[0]],403,'Origen no permitido.')
            demand(path in ('/api/chat','/api/new'),404,'Ruta no disponible.')
            data=self.body()
            if path=='/api/chat':
                demand(data.keys()=={'message'},400,'Envía solo el campo message.')
                try: msg=render.text(data['message'],self.server.limits.message_chars)
                except ValueError: raise Problem(400,'Escribe un mensaje válido y breve.') from None
            else: demand(not data,400,'Se esperaba un objeto vacío.')
        elif path in PUBLIC:
            file=ROOT/PUBLIC[path]
            demand(file.resolve()==file and file.is_file(),404,'Recurso no disponible.')
            return self.respond(200,file.read_bytes(),TYPES[file.suffix],home=path in ('/','/index.html','/descargas.html'))
        elif path=='/api/health': return self.respond(200,{'ok':True})
        else: demand(path in ('/api/state','/api/export'),404,'Ruta no disponible.')
        tokens=re.findall(r'(?:^|;\s*)'+COOKIE+r'=([\w-]{43})(?=;|$)',self.headers.get('Cookie',''),re.ASCII)
        s,self.newtoken=self.server.session(tokens[0] if len(tokens)==1 else '')
        if path=='/api/chat':
            with self.server.lock: self.server.deadlines[self.connection]=monotonic()+self.server.limits.model_seconds+self.server.limits.socket_seconds
            return self.respond(200,self.server.generate(s,msg,self.client_address[0]))
        if path=='/api/new':
            with self.server.lock:
                demand(not s.busy,409,'Espera a que termine la generación.')
                s.project=None; s.pending=''; s.phone=None; s.history=[]
        state=self.server.state(s)
        if path=='/api/export':
            demand(state['project'] is not None,404,'Aún no hay un proyecto para descargar.')
            return self.respond(200,render.archive(state['files']),'application/zip',True)
        self.respond(200,state)

    def dispatch(self):
        try: self.handle_route()
        except Problem as e: self.respond(e.status,{'error':e.message})
        except OSError: pass
        except Exception: self.respond(500,{'error':'No fue posible completar la solicitud.'})
    do_GET=do_POST=dispatch


def make_server(port=18764,model=None,limits=None):
    if model is None:
        if __package__: from .model import generate
        else: from model import generate
        model=generate
    return LocalServer(port,model,limits or Limits.environment())

if __name__=='__main__':
    with make_server() as httpd:
        print('Builder local: http://127.0.0.1:18764/crea-con-ia/',flush=True)
        try: httpd.serve_forever(poll_interval=.2)
        except KeyboardInterrupt: pass
