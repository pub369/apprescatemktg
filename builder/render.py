"""Closed project schema -> static Spanish HTML + deterministic offline archive."""
import io
import json
import re
import unicodedata
import zipfile
from html import escape
from pathlib import Path
from types import MappingProxyType

_LIB = Path(__file__).with_name('library')
BASE = MappingProxyType(json.loads((_LIB/'umbral.json').read_text('utf-8')))
LICENSE = (_LIB/'LICENSE').read_text('utf-8')
NAMES = {'index.html', 'estilo.css', 'lamina.svg', 'README.md', 'LICENSE'}


def text(value, limit):
    if type(value) is not str or len(value) > limit or not value.strip() or any(unicodedata.category(c) in ('Cc','Cs','Cf') and c not in '\r\n\t' for c in value):
        raise ValueError('Texto no válido')
    return value.strip()


def project(value):
    fields = {'kind':64, 'title':180, 'subtitle':650, 'cta':140}
    if type(value) is not dict or set(value) != fields.keys() | {'sections','accent','background'}:
        raise ValueError('Esquema no válido')
    out = {k:text(value[k], n) for k,n in fields.items()}
    for k in ('accent','background'):
        if type(value[k]) is not str or not re.fullmatch('#[a-fA-F0-9]{6}', value[k]): raise ValueError('Color no válido')
        out[k] = value[k].lower()
    sections = value['sections']
    if type(sections) is not list or not 1 <= len(sections) <= 8: raise ValueError('Secciones no válidas')
    out['sections'] = []
    for s in sections:
        if type(s) is not dict or s.keys() != {'heading','body'}: raise ValueError('Sección no válida')
        out['sections'].append({'heading':text(s['heading'],180),'body':text(s['body'],1800)})
    return out


def ink(color):
    channels = [int(color[i:i+2],16)/255 for i in (1,3,5)]
    lum = sum(w*(c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4) for w,c in zip((.2126,.7152,.0722),channels))
    return '#ffffff' if 1.05/(lum+.05) > (lum+.05)/.05 else '#000000'


def composition(p):
    subject = ' '.join((p['kind'],p['title'],p['subtitle'])).casefold()
    if re.search('caf[eé]|panader|restaurant|comida|pastel|cocina|men[uú]', subject): return 'carta'
    if re.search('portfolio|portafolio|galer|fot[oó]|cat[aá]logo|tienda', subject): return 'galeria'
    if re.search('evento|agenda|taller|curso|programa|festival', subject): return 'agenda'
    return 'cuaderno'


def plate(layout):
    motif = {
      'carta':'<path d="M42 76h115v20a57 45 0 0 1-115 0z M158 78c43-14 40 35-4 33 M35 151h141 M73 59q-15-16 2-31 M99 59q-15-16 2-31"/>',
      'galeria':'<rect x="24" y="25" width="135" height="106"/><rect x="55" y="53" width="140" height="103"/><path d="m58 150 51-58 35 37 18-20 30 35"/><circle cx="159" cy="82" r="10"/>',
      'agenda':'<path d="M25 133h165M52 112V55h44v57m14 0V32h45v80M49 145v10m63-10v10m61-10v10"/><circle cx="185" cy="41" r="14"/>',
      'cuaderno':f'<g transform="translate(53 13) scale(3.8)"><path d="{BASE["arch"]}"/></g>'}[layout]
    return f'<svg xmlns="http://www.w3.org/2000/svg" aria-hidden="true" viewBox="0 0 220 180"><rect width="220" height="180" fill="{BASE["sand"]}"/><g fill="none" stroke="{BASE["forest"]}" stroke-width="2.5" stroke-linecap="round">{motif}</g></svg>'


def artifacts(value, phone=None):
    p = project(value)
    if phone is not None and (type(phone) is not str or not re.fullmatch('[1-9][0-9]{7,14}',phone)): raise ValueError('Número no válido')
    layout = composition(p)
    svg = plate(layout)
    css = f'''/* Colores, fuentes y composición editables */
:root{{--bg:{p['background']};--ink:{ink(p['background'])};--accent:{p['accent']};--on:{ink(p['accent'])};--heading:{BASE['display']};--body:{BASE['body']}}}*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:1.05rem/1.6 var(--body);overflow-wrap:anywhere}}main,footer{{width:{BASE['width']};margin:auto}}header,article,footer{{border-top:1px solid currentColor}}header{{display:grid;grid-template-columns:3fr 2fr;align-items:center;gap:5%;padding:clamp(2rem,7vw,7rem) 0}}h1,h2{{font-family:var(--heading);font-weight:400;line-height:1.06;text-wrap:balance}}h1{{font-size:clamp(2.8rem,7vw,6.5rem);letter-spacing:-.045em;margin:.4em 0 .2em}}h2{{font-size:clamp(1.6rem,3vw,3rem);margin:.2em 0}}p{{max-width:65ch;white-space:pre-line}}small{{text-transform:uppercase;letter-spacing:.14em}}svg,img{{width:100%;display:block}}.cta{{display:inline-block;padding:.75em 1.35em;background:var(--accent);color:var(--on);font-weight:700;text-decoration:underline;border:1px solid var(--ink)}}a{{color:inherit}}a:focus-visible{{outline:3px solid var(--ink);outline-offset:4px}}.skip{{position:absolute;left:-200vw}}.skip:focus{{position:static}}article{{padding:2rem 0;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.5fr);gap:1rem}}footer{{padding:2rem 0}}.galeria .items{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(18rem,100%),1fr));gap:2rem}}.galeria article,.carta article{{display:block}}.carta header{{grid-template-columns:2fr 3fr}}.carta figure{{order:-1}}figure{{margin:0}}.carta .items{{max-width:48rem;margin:auto}}.agenda article{{grid-template-columns:4rem 1fr}}.agenda article p{{grid-column:2}}.num{{font:600 .85rem/1.5 var(--body);letter-spacing:.12em}}@media(max-width:650px){{header,.carta header,article{{grid-template-columns:1fr}}.carta figure{{order:0}}figure{{max-width:18rem}}}}'''
    rows = ''.join(f'<article><div class="num">{i:02d}</div><div><h2>{escape(s["heading"])}</h2><p>{escape(s["body"])}</p></div></article>' for i,s in enumerate(p['sections'],1))
    target = f'https://wa.me/{phone}' if phone else '#contenido'
    def page(inline):
        style = f'<style>{css}</style>' if inline else '<link rel="stylesheet" href="estilo.css">'
        image = svg if inline else '<img src="lamina.svg" alt="" width="220" height="180" style="height:auto">'
        return f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self' 'unsafe-inline'; img-src 'self'; form-action 'none'; base-uri 'none'"><title>{escape(p['title'])}</title>{style}</head><body><a class="skip" href="#contenido">Saltar al contenido</a><main class="{layout}" id="inicio"><header><div><small>{escape(p['kind'])}</small><h1>{escape(p['title'])}</h1><p>{escape(p['subtitle'])}</p><a class="cta" href="{target}">{escape(p['cta'])}</a></div><figure>{image}</figure></header><section class="items" id="contenido" aria-label="Contenido">{rows}</section></main><footer><a href="#inicio">Volver al inicio ↑</a></footer></body></html>'''
    docs = 'Extrae todo el ZIP a una carpeta y abre index.html en el navegador. Sin instalación, fuentes remotas, analítica ni JavaScript. Edita los textos de index.html, el diseño de estilo.css y el dibujo vectorial lamina.svg.\n\nWhatsApp: si no diste un enlace, el botón abre el contenido local, no envía mensajes. Para configurarlo reemplaza el href de class="cta" por https://wa.me/ seguido de tu número internacional sin +, espacios ni símbolos. Solo ese clic necesita internet.\n\nBase adaptada: '+BASE['source']+'. Paleta de la lámina, arco, medida de página y tipografías locales derivados bajo MIT (ver LICENSE). Las variantes vectoriales y la composición se incluyen bajo la misma licencia. Revisa el contenido antes de publicar.\n'
    return page(True), {'index.html':page(False), 'estilo.css':css, 'lamina.svg':svg, 'README.md':docs, 'LICENSE':LICENSE}


def archive(files):
    if set(files) != NAMES: raise ValueError('Archivos no válidos')
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer,'w') as z:
        for name in sorted(files):
            info = zipfile.ZipInfo(name, (1980,1,1,0,0,0)); info.create_system=3; info.external_attr=0o100644<<16
            z.writestr(info,files[name].encode(),compress_type=zipfile.ZIP_DEFLATED)
    return buffer.getvalue()
