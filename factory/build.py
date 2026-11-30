"""Build local-only review artifacts. See BUILD.md."""
from hashlib import sha256
from html import escape
from html.parser import HTMLParser
import io
import json
from pathlib import Path
import re
import stat
import sys
from tempfile import TemporaryDirectory
import zipfile

ROOT = Path(__file__).resolve().parent


def archive(files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, data)
    return buf.getvalue()


def review(entries):
    cards = []
    for e in entries:
        cards.append(f'''<article class="recurso-card">
<span class="recurso-formato">ZIP · {escape(e['type'])}</span>
<h2>{escape(e['title'])}</h2><p>{escape(e['description'])}</p>
<p><a href="{escape(e['preview'])}">Revisar fuente editable</a></p>
<a class="btn-sm btn-sm-primary" href="{escape(e['download'])}" download>Descargar ZIP: {escape(e['title'])}</a>
</article>''')
    return '''<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Catálogo candidato | APPRESCATESMKTG</title><link rel="stylesheet" href="../../style.css"></head>
<body><main><section class="recursos-section"><div class="section-header"><span class="section-kicker">Candidato · Revisión local</span>
<h1 class="section-title">Catálogo de descargas</h1><p class="section-subtitle">Estos paquetes no están publicados. Revisa su contenido antes de aprobarlos.</p>
</div><div class="recursos-grid">''' + '\n'.join(cards) + '''</div><p><a href="catalog.json" download>Descargar catálogo JSON con sumas SHA-256</a></p>
</section></main></body></html>\n'''


class Refused(ValueError):
    pass


def require(ok, reason):
    if not ok:
        raise Refused(reason)


SECRET = re.compile(r'''(?ix)
    -----BEGIN\ (?:[A-Z0-9]+\ )*PRIVATE\ KEY----- |
    (?:gh[pousr]_|github_pat_|sk-|xox[baprs]-|AIza)[A-Za-z0-9_-]{16,} |
    (?:AKIA|ASIA)[A-Z0-9]{16} |
    (?:api[_-]?key|password|passwd|contrase[ñn]a|secret|access[_-]?token|token|authorization)
       ["']?\s*[:=]\s*["']?[^\s"'<>;,{}]{3,} |
    \bBearer\s+[a-z0-9._+/=-]{12,}
''')
RESERVED = re.compile(r'(?:CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9])(?:\..*)?', re.I)
SLUG = r'[a-z][a-z0-9]*(?:-[a-z0-9]+)*'
CONTROL = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\ud800-\udfff\u202a-\u202e\u2066-\u2069]')


def inspect_text(text):
    require(not CONTROL.search(text), 'invalid text or control character')
    require(not SECRET.search(text), 'possible credential; inspect source locally')


class StaticHTML(HTMLParser):
    """Conservative document subset; this lint is not a browser sandbox."""
    tags = set('html head meta title style body main header footer nav section article aside div span p br hr h1 h2 h3 h4 h5 h6 a ul ol li dl dt dd strong b i em small blockquote time details summary button figure figcaption svg g path circle ellipse rect line polyline polygon title desc defs clippath pattern lineargradient radialgradient stop'.split())
    attrs = set('charset name content lang dir class id role style href title tabindex hidden open type popover popovertarget popovertargetaction viewbox xmlns width height d x y x1 x2 y1 y2 cx cy r rx ry fill fill-rule opacity fill-opacity stroke stroke-width stroke-linejoin stroke-linecap stroke-dasharray stroke-opacity transform points clip-path clip-rule patternunits patterntransform gradientunits gradienttransform offset stop-color stop-opacity focusable preserveaspectratio'.split())

    def handle_starttag(self, tag, attrs):
        require(tag in self.tags, 'unsupported or active HTML element')
        for key, value in attrs:
            require(key in self.attrs or key.startswith(('aria-', 'data-')), 'unsupported HTML attribute')
            if key == 'href':
                require(tag == 'a' and re.fullmatch(r'#[\w.-]*', value or ''), 'only fragment links allowed')
            if key == 'style' or (value and 'url(' in value.lower()):
                self.check_css(value or '')

    def handle_data(self, data):
        if self.lasttag == 'style':
            self.check_css(data)

    @staticmethod
    def check_css(value):
        value = re.sub(r'/\*.*?\*/', '', value, flags=re.S)
        value = re.sub(r'''(?i)url\(\s*(['"]?)#[\w.-]+\1\s*\)''', '', value)
        require(not re.search(r'(?i)\\|@import|(?:url|image-set|image|src)\s*\(', value), 'external or unsupported CSS')


def check_node(path, directory=False):
    info = path.lstat()
    require(not (getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT),
            'links and reparse points not allowed')
    require(stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode) and info.st_nlink == 1,
            'expected an ordinary directory or single-link regular file')
    return info


def checked_text(path, limit):
    info = check_node(path)
    require(info.st_size <= limit, 'input exceeds size limit')
    text = path.read_text(encoding='utf-8')
    require(text.strip(), 'empty input')
    inspect_text(text)
    return text


def unique_keys(pairs):
    require(len(dict(pairs)) == len(pairs), 'duplicate JSON key')
    return dict(pairs)


def read_manifest(root):
    manifest = json.loads(checked_text(root / 'manifest.json', 256 * 1024), object_pairs_hook=unique_keys)
    require(isinstance(manifest, dict) and set(manifest) == {'schema_version', 'products'} and
            type(manifest['schema_version']) is int and manifest['schema_version'] == 1, 'unknown manifest schema')
    items = manifest['products']
    require(isinstance(items, list) and 1 <= len(items) <= 100, 'expected 1–100 products')
    ids = set()
    for p in items:
        require(isinstance(p, dict), 'invalid product record')
        agent = p.get('type') == 'hermes-agent'
        fields = {'id', 'type', 'title', 'description', 'files'}
        if 'version' in p:
            require(isinstance(p['version'], str) and re.fullmatch(r'[0-9]{1,6}(\.[0-9]{1,6}){2}', p['version']), 'invalid version')
            fields.add('version')
        require(set(p) == (fields | {'entrypoint'} if agent else fields) and
                (agent or p['type'] == 'standalone-html'), 'unknown product type or fields')
        ident = p['id']
        require(isinstance(ident, str) and len(ident) <= 64 and re.fullmatch(SLUG, ident) and
                not RESERVED.fullmatch(ident) and ident not in ids, 'unsafe or duplicate id')
        inspect_text(ident); ids.add(ident)
        for field in ('title', 'description'):
            value = p[field]
            require(isinstance(value, str) and value.strip() and len(value) <= 512 and value.isprintable(),
                    'invalid display metadata')
            inspect_text(value)
        names = p['files']
        require(isinstance(names, list) and 1 <= len(names) <= 64, 'invalid files list')
        for name in names:
            require(isinstance(name, str) and len(name) <= 180 and all(
                re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*(?:\.[A-Za-z0-9_-]+)*', part) and
                not RESERVED.fullmatch(part) for part in name.split('/')), 'unsafe member path')
            inspect_text(name)
            require(not re.search(r'(?i)(?:^|[/._-])(?:credentials?|secrets?|passwords?|tokens?|id_rsa|id_ed25519)(?:$|[/._-])', name), 'sensitive member name')
        require(len({n.lower() for n in names}) == len(names), 'duplicate member')
        require({'README.md', 'LICENSE'} <= set(names), 'missing README or license')
        if agent:
            entry = p['entrypoint']
            require(isinstance(entry, str) and entry in names and re.fullmatch(f'skills/{SLUG}/SKILL[.]md', entry),
                    'invalid skill entrypoint')
            require(all(n == 'LICENSE' or n.endswith(('.md', '.txt')) for n in names), 'only agent text allowed')
        else:
            require(set(names) == {'index.html', 'README.md', 'LICENSE'}, 'unexpected standalone HTML members')
    return sorted(items, key=lambda p: p['id'])


def read_product(source, names):
    check_node(source, directory=True)
    allowed = set(names)
    dirs = {parent.as_posix() for n in names for parent in Path(n).parents}
    found = {}
    def visit(directory):
        for path in directory.iterdir():
            name = path.relative_to(source).as_posix()
            if name in dirs:
                check_node(path, directory=True)
                visit(path)
            else:
                require(name in allowed, 'unexpected product file or directory')
                found[name] = checked_text(path, 2 * 1024 * 1024).encode()
    visit(source)
    require(found.keys() == allowed, 'missing product file')
    return found


def build(root):
    items = read_manifest(root)
    check_node(root / 'products', directory=True)
    check_node(root.parent / 'style.css')
    artifacts, entries = {}, []
    total = 0
    for p in items:
        source = root / 'products' / p['id']
        files = read_product(source, p['files'])
        if p['type'] == 'standalone-html':
            parser = StaticHTML()
            parser.feed(files['index.html'].decode())
            parser.close()
        total += sum(map(len, files.values()))
        require(total <= 32 * 1024 * 1024, 'catalog exceeds size limit')
        data = archive(files)
        download = p['id'] + '.zip'
        artifacts[download] = data
        entry = p.get('entrypoint', 'index.html')
        entries.append({k: p[k] for k in ('id', 'type', 'title', 'description', 'version') if k in p} |
                       dict(entrypoint=entry, preview=f"../products/{p['id']}/{entry}", download=download,
                            bytes=len(data), sha256=sha256(data).hexdigest()))
    catalog = dict(schema_version=1, status='candidate', products=entries)
    artifacts['catalog.json'] = (json.dumps(catalog, ensure_ascii=False, indent=2) + '\n').encode()
    artifacts['catalog.html'] = review(entries).encode()
    replace_dist(root, artifacts)


def check_previous(dist):
    check_node(dist, directory=True)
    names = set()
    for path in dist.iterdir():
        check_node(path)
        names.add(path.name)
    if not names:
        return
    require({'catalog.json', 'catalog.html'} <= names, 'dist is not a candidate output directory')
    catalog = json.loads(checked_text(dist / 'catalog.json', 512 * 1024), object_pairs_hook=unique_keys)
    require(isinstance(catalog, dict) and catalog.get('status') == 'candidate' and
            isinstance(catalog.get('products'), list), 'unrecognized candidate catalog')
    expected = {'catalog.json', 'catalog.html'}
    for e in catalog['products']:
        require(isinstance(e, dict) and isinstance(e.get('id'), str) and re.fullmatch(SLUG, e['id']) and
                e.get('download') == e['id'] + '.zip', 'invalid previous candidate')
        expected.add(e['download'])
    require(names == expected, 'unmanaged files in dist; move them before building')


def replace_dist(root, artifacts):
    dist = root / 'dist'
    try:
        dist.lstat()
    except FileNotFoundError:
        previous = False
    else:
        check_previous(dist)
        previous = True
    with TemporaryDirectory(dir=root, prefix='.build-') as work:
        new, old = Path(work) / 'next', Path(work) / 'previous'
        new.mkdir()
        for name, data in artifacts.items():
            (new / name).write_bytes(data)
        if previous:
            dist.rename(old)
        try:
            new.rename(dist)
        except BaseException:
            if previous:
                old.rename(dist)
            raise


if __name__ == '__main__':
    try:
        build(ROOT)
    except Refused as e:
        sys.exit(f'Build refused: {e}')
    except (ValueError, OSError, RecursionError) as e:
        sys.exit(f'Build refused: {type(e).__name__}; check local files and manifest')
