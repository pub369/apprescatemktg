"""Local-only tests. Run from repo root: python -m unittest builder.test_server -v"""
import concurrent.futures
import http.client
import json
import threading
import time
import io
import tempfile
import unittest
import zipfile
from pathlib import Path

P = dict(kind='landing', title='Café <Norte>', subtitle='Café de origen', accent='#808080', background='#bbbbbb', sections=[dict(heading='Carta', body='Café y té')], cta='Ver carta')

class RenderTests(unittest.TestCase):
    def test_offline_roundtrip(self):
        from builder import render
        preview, files = render.artifacts(P)
        self.assertIn('Café &lt;Norte&gt;', preview)
        self.assertIn('Georgia', preview)
        self.assertNotIn('<script', preview)
        self.assertIn('<svg', preview)
        self.assertIn('<style>', preview)
        self.assertIn('MIT License', files['LICENSE'])
        self.assertIn('Umbral', files['README.md'])
        self.assertNotIn('href="https:', files['index.html'])
        self.assertEqual(render.artifacts(P), (preview, files))
        archive = render.archive(files)
        self.assertEqual(archive, render.archive(files))
        with zipfile.ZipFile(io.BytesIO(archive)) as z, tempfile.TemporaryDirectory() as d:
            self.assertIsNone(z.testzip())
            self.assertEqual(set(z.namelist()), set(files))
            z.extractall(d)
            for name, text in files.items():
                self.assertEqual((Path(d)/name).read_bytes(), text.encode())

    def test_schema_is_closed(self):
        from builder import render
        for bad in [dict(accent='red'), dict(title=''), dict(title='a\x00'), dict(cta=True), dict(sections=[]), dict(url='https://example.com'), dict(subtitle='\ud800'), dict(sections=[dict(heading='x',body='y',script='z')])]:
            with self.subTest(bad=bad), self.assertRaises(ValueError): render.artifacts(P|bad)
        with self.assertRaises(ValueError): render.archive({'../bad':'x'})

    def test_layout_and_contact(self):
        from builder import render
        cafe, _ = render.artifacts(P)
        portfolio, _ = render.artifacts(P|dict(kind='portfolio',title='Mi portafolio',subtitle='Fotografía'))
        self.assertNotEqual(cafe.split('<main')[1].split('>')[0],portfolio.split('<main')[1].split('>')[0])
        self.assertIn('href="https://wa.me/56912345678"',render.artifacts(P,'56912345678')[0])
        with self.assertRaises(ValueError): render.artifacts(P,'bad/path')
        self.assertIn('WhatsApp',render.artifacts(P)[1]['README.md'])
        self.assertEqual(render.ink('#000000'),'#ffffff')
        self.assertEqual(render.ink('#bbbbbb'),'#000000')


class HttpTests(unittest.TestCase):
    def start(self, model=None, **limits):
        from builder.server import make_server, Limits
        self.calls = []
        def default(msg, current):
            self.calls.append((msg,current))
            if msg=='pregunta': return {'question':'¿Qué título quieres?'}
            return {'project':P|dict(title=msg)}
        self.s = make_server(0, model or default, Limits(**limits))
        self.port = self.s.server_address[1]
        self.host = f'127.0.0.1:{self.port}'
        t = threading.Thread(target=self.s.serve_forever, kwargs={'poll_interval':.025}, daemon=True); t.start()
        self.addCleanup(lambda:(self.s.shutdown(),self.s.server_close(),t.join(2)))

    def req(self, path, obj=None, cookie=None, headers=None, raw=None):
        method = 'GET' if obj is None and raw is None else 'POST'
        h = {'Host':self.host,'Origin':'http://'+self.host,'Content-Type':'application/json'}
        if cookie: h['Cookie'] = cookie.split(';')[0]
        h.update(headers or {})
        h = {k:v for k,v in h.items() if v is not None}
        c = http.client.HTTPConnection('127.0.0.1',self.port,timeout=3)
        try:
            c.request(method,path,body=raw if raw is not None else (json.dumps(obj) if obj is not None else None),headers=h)
            r=c.getresponse(); b=r.read(); res=json.loads(b) if r.getheader('Content-Type','').startswith('application/json') else b
            return r.status,res,r.getheader('Set-Cookie')
        finally: c.close()

    def test_isolation_edit_question_reset_export(self):
        self.start(); _,empty,a=self.req('/api/state'); self.assertIsNone(empty['project']); self.assertIn('HttpOnly',a); self.assertIn('SameSite=Strict',a)
        _,_,b=self.req('/api/state'); self.assertNotEqual(a,b)
        self.assertEqual(self.req('/api/chat',{'message':'pregunta'},a)[1]['reply'],'¿Qué título quieres?')
        _,state,_=self.req('/api/chat',{'message':'Mi café https://wa.me/56912345678'},a)
        self.assertIn('href="https://wa.me/56912345678"',state['preview']); self.assertEqual(len(self.req('/api/state',cookie=a)[1]['history']),4)
        self.req('/api/chat',{'message':'Cambia el nombre'},a); self.assertEqual(self.calls[-1][1],state['project'])
        self.assertEqual(self.req('/api/export',cookie=b)[0],404)
        self.assertEqual(self.req('/api/state',cookie=b)[1],empty)
        with zipfile.ZipFile(io.BytesIO(self.req('/api/export',cookie=a)[1])) as z: self.assertIn('Cambia el nombre',z.read('index.html').decode())
        self.assertEqual(self.req('/api/new',{},a)[0],200); self.assertEqual(self.req('/api/state',cookie=a)[1],empty)

    def test_admission_no_inference(self):
        self.start(body_bytes=128)
        for patch,status in [({'Origin':None},403),({'Origin':'http://other'},403),({'Host':'other'},403),({'Content-Type':'text/plain'},415),({'Transfer-Encoding':'chunked'},400)]:
            self.assertEqual(self.req('/api/chat',{'message':'x'},headers=patch)[0],status)
        self.assertEqual(self.req('/api/chat',raw=b'x'*129)[0],413)
        for body in (b'{',b'{"message":"also","message":"bad"}',b'{"x":3}',b'{"message":null}'):
            self.assertEqual(self.req('/api/chat',raw=body)[0],400)
        for path in ['/builder/server.py','/.git','/img/../README.txt','/api/admin','/netlify.toml']:
            self.assertEqual(self.req(path)[0],404)
        self.assertEqual(self.req('/')[0],200); self.assertEqual(self.req('/style.css?v=1')[0],200)
        self.assertEqual(self.calls,[])

    def test_reset_does_not_refill_session(self):
        self.start(session_calls=1); _,_,a=self.req('/api/state'); self.req('/api/chat',{'message':'x'},a); self.req('/api/new',{},a)
        self.assertEqual(self.req('/api/chat',{'message':'y'},a)[0],429); self.assertEqual(len(self.calls),1)

    def test_global_and_ip_model_budgets_survive_new_cookies(self):
        for options in ({'global_calls':1},{'ip_calls':1}):
            with self.subTest(options=options):
                self.start(**options); self.assertEqual(self.req('/api/chat',{'message':'a'})[0],200); self.assertEqual(self.req('/api/chat',{'message':'b'})[0],429); self.doCleanups()

    def test_headers_have_cumulative_byte_ceiling(self):
        self.start(header_bytes=1024); self.assertEqual(self.req('/api/health',headers={'X-Note':'x'*1050})[0],431)
        self.assertEqual(self.req('/api/health')[0],200)

    def test_request_budget(self):
        self.start(requests=2); self.req('/api/health'); self.req('/api/health'); self.assertEqual(self.req('/api/health')[0],429)

    def test_ttl_and_storage_limit(self):
        self.start(sessions=1, ttl=.15); _,_,a=self.req('/api/state'); self.assertEqual(self.req('/api/state')[0],429)
        self.assertEqual(self.req('/api/chat',{'message':'private'},a)[0],200)
        time.sleep(.25); self.assertEqual(len(self.s.sessions),0)
        _,state,b=self.req('/api/state',cookie=a); self.assertNotEqual(a,b); self.assertIsNone(state['project'])

    def test_model_deadline_does_not_release_running_slot(self):
        release=threading.Event()
        def slow(m,p): release.wait(2); return {'project':P}
        self.start(slow,model_seconds=.06,model_slots=1)
        try:
            _,_,a=self.req('/api/state'); self.assertEqual(self.req('/api/chat',{'message':'a'},a)[0],504)
            self.assertEqual(self.req('/api/chat',{'message':'b'})[0],429)
            self.assertIsNone(self.req('/api/state',cookie=a)[1]['project'])
        finally: release.set()

    def test_clarification_fits_adapter_input(self):
        received=[]
        def ask(message,p):
            received.append(message); return {'question':'¿Qué tipo de sitio prefieres?'}
        self.start(ask); _,_,a=self.req('/api/state'); self.req('/api/chat',{'message':'x'*1950},a); self.req('/api/chat',{'message':'y'*1950},a)
        self.assertLessEqual(len(received[-1]),2400); self.assertTrue(received[-1].endswith('y'*1950)); self.assertIn('¿Qué tipo',received[-1])

    def test_same_session_cannot_reset_in_flight(self):
        started=threading.Event(); finish=threading.Event()
        def delayed(m,p):
            started.set(); finish.wait(3); return {'project':P}
        self.start(delayed,model_slots=2); _,_,a=self.req('/api/state')
        with concurrent.futures.ThreadPoolExecutor(1) as pool:
            active=pool.submit(self.req,'/api/chat',{'message':'x'},a)
            try:
                self.assertTrue(started.wait(2)); self.assertEqual(self.req('/api/new',{},a)[0],409); self.assertEqual(self.req('/api/chat',{'message':'collision'},a)[0],409)
            finally: finish.set()
            self.assertEqual(active.result()[0],200)

    def test_model_cannot_supply_contact_target(self):
        self.start(lambda m,p:{'project':P|dict(title='Cafe https://wa.me/56911111111')}); _,_,a=self.req('/api/state'); _,r,_=self.req('/api/chat',{'message':'Café con WhatsApp'},a)
        self.assertNotIn('href="https://',r['preview']); self.assertIn('WhatsApp',r['reply'])

    def test_invalid_model_answer_never_leaks(self):
        self.start(lambda m,p:{'project':P|dict(accent=m)}); _,_,a=self.req('/api/state'); status,res,_=self.req('/api/chat',{'message':'PRIVATE'},a)
        self.assertEqual(status,502); self.assertNotIn('PRIVATE',str(res)); self.assertEqual(self.req('/api/state',cookie=a)[1]['history'],[])
