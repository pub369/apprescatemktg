"""Manual loopback end-to-end: real backend/model -> independent ZIP -> Chrome offline."""
import hashlib, io, json, os, shutil, subprocess, tempfile, zipfile
from pathlib import Path
from http.cookiejar import CookieJar
from urllib.request import build_opener, HTTPCookieProcessor, Request
from urllib.error import HTTPError
from xml.etree import ElementTree
from html.parser import HTMLParser

BASE = 'http://127.0.0.1:18764'
class Assets(HTMLParser):
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        ref = attrs.get('src') or (attrs.get('href') if tag == 'link' else None)
        if ref: self.refs.append(ref)

def main():
    chrome = os.getenv('CHROMIUM_PATH') or shutil.which('chromium') or r'C:\Program Files\Google\Chrome\Application\chrome.exe'
    for kind, msg in [('restaurante','Crea una página para el restaurante Brasa del Valle con carta de temporada.'),('psicologia','Crea una web de psicología llamada Espacio Lumbre para adultos.'),('portafolio','Crea un portafolio llamado Luz Austral para una fotógrafa de paisajes.')]:
        browser = build_opener(HTTPCookieProcessor(CookieJar()))
        def call(path, data=None):
            req = Request(BASE+path, None if data is None else json.dumps(data).encode(), {'Content-Type':'application/json','Origin':BASE})
            return browser.open(req,timeout=165).read()
        assert json.loads(call('/api/state'))['project'] is None
        first=json.loads(call('/api/chat',{'message':msg}))['project']; assert first['kind']==kind
        edited=json.loads(call('/api/chat',{'message':'Cambia el color principal a #216a52 y añade una sección titulada «Preguntas frecuentes». No cambies nada más.'}))['project']
        assert edited['accent']=='#216a52' and edited['sections'][:-1]==first['sections'] and edited['title']==first['title']
        assert edited['sections'][-1]['heading']=='Preguntas frecuentes'
        data=call('/api/export'); z=zipfile.ZipFile(io.BytesIO(data)); assert z.testzip() is None
        with tempfile.TemporaryDirectory(dir=os.getenv('TMPDIR'),ignore_cleanup_errors=True) as tmp:
            out=Path(tmp)/'export'; out.mkdir()
            for info in z.infolist():
                assert (out/info.filename).resolve().is_relative_to(out.resolve());z.extract(info,out)
            page=out/'index.html';parser=Assets();parser.refs=[];parser.feed(page.read_text(encoding='utf8'));assert all((out/ref).is_file() for ref in parser.refs)
            result=subprocess.run([chrome,'--headless=new','--disable-background-networking','--no-proxy-server','--disable-gpu','--no-first-run',f'--user-data-dir={Path(tmp)/"chrome"}','--dump-dom',page.as_uri()],capture_output=True,timeout=35)
            assert result.returncode==0 and 'Preguntas frecuentes' in result.stdout.decode('utf8',errors='replace')
        print(kind,edited['title'],len(data),'bytes',hashlib.sha256(data).hexdigest(), 'ZIP y página extraída OK',flush=True)
if __name__=='__main__':main()
