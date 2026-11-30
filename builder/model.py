"""Spanish site editor: offline structured inference. No cloud, tools or fallback."""
import http.client
import json
import re

KINDS = ('landing', 'profesional', 'emprendimiento', 'portafolio', 'curriculum', 'catalogo', 'comercial', 'servicios', 'restaurante', 'psicologia')
SYSTEM = ('Eres un redactor y diseñador web en español. Sin exclamaciones, clichés ni repeticiones. Cada body es una sola frase de 8 a 18 palabras. El cta es una etiqueta de botón adecuada al tema. '
          'Respeta los nombres, hechos y valores hexadecimales del encargo. No inventes datos de contacto, credenciales, testimonios, precios ni resultados. '
          'Sólo texto editorial; sin código, HTML, Markdown, herramientas ni consultas externas. Responde exclusivamente con el JSON solicitado.')


def obj(fields, required=None):
    return {'type': 'object', 'properties': fields, 'required': list(fields) if required is None else required, 'additionalProperties': False}


def text(limit):
    return {'type': 'string', 'minLength': 1, 'maxLength': limit}


COLOR = {'type': 'string', 'pattern': '^#[0-9a-fA-F]{6}$'}
SECTION = obj({'heading': text(80), 'body': text(300)})
FIELDS = {'kind': {'type': 'string', 'enum': list(KINDS)}, 'title': text(100), 'subtitle': text(220), 'accent': COLOR, 'background': COLOR,
          'sections': {'type': 'array', 'items': SECTION, 'minItems': 1, 'maxItems': 8}, 'cta': text(80)}
PROJECT = obj(FIELDS)
QUESTION = obj({'question': text(160)})
EDIT = obj({**{k: v for k, v in FIELDS.items() if k != 'sections'}, 'append': SECTION,
            'replace': obj({'index': {'type': 'integer', 'minimum': 0, 'maximum': 7}, **SECTION['properties']})}, [])


class ModelError(RuntimeError):
    """Redacted, user-displayable failures."""


def validate(value, schema):
    if 'oneOf' in schema:
        for alternative in schema['oneOf']:
            try:
                validate(value, alternative)
                return
            except ValueError:
                pass
        raise ValueError('Respuesta no válida.')
    t = schema['type']
    valid = False
    if t == 'object' and isinstance(value, dict):
        fields = schema['properties']
        valid = set(schema['required']) <= value.keys() <= fields.keys()
        if valid:
            for k, v in value.items():
                validate(v, fields[k])
    elif t == 'string' and isinstance(value, str):
        valid = bool(value.strip()) and schema.get('minLength', 1) <= len(value) <= schema.get('maxLength', 300) and not re.search(r'[<>\x00-\x1f\x7f]', value)
        valid = valid and ('enum' not in schema or value in schema['enum']) and ('pattern' not in schema or re.fullmatch(schema['pattern'], value))
    elif t == 'array' and isinstance(value, list):
        valid = schema['minItems'] <= len(value) <= schema['maxItems']
        for item in value:
            validate(item, schema['items'])
    elif t == 'integer' and type(value) is int:
        valid = schema['minimum'] <= value <= schema['maximum']
    if not valid:
        raise ValueError('Contenido del proyecto no válido.')


def infer(instructions, data, schema):
    conn = http.client.HTTPConnection('127.0.0.1', 18765, timeout=150)
    body = {'model': 'apprescates-qwen', 'temperature': 0, 'seed': 17, 'max_tokens': 700, 'stream': False,
            'response_format': {'type': 'json_schema', 'json_schema': {'name': 'editor', 'strict': True, 'schema': schema}},
            'messages': [{'role': 'system', 'content': SYSTEM + '\n' + instructions}, {'role': 'user', 'content': json.dumps(data, ensure_ascii=False)}]}
    try:
        conn.request('POST', '/v1/chat/completions', json.dumps(body).encode(), {'Content-Type': 'application/json'})
        res = conn.getresponse()
        if res.status != 200:
            raise ModelError(f'El modelo local no pudo procesar la solicitud (HTTP {res.status}).')
        raw = res.read(65537)
        if len(raw) > 65536:
            raise ValueError()
        choice = json.loads(raw)['choices'][0]
        if choice['finish_reason'] != 'stop':
            raise ModelError('El modelo local no terminó la respuesta.')
        result = json.loads(choice['message']['content'])
        validate(result, schema)
        return result
    except TimeoutError:
        raise ModelError('El modelo local superó el tiempo de espera.') from None
    except (OSError, http.client.HTTPException):
        raise ModelError('No se pudo conectar con el modelo local.') from None
    except (ValueError, KeyError, IndexError, TypeError):
        raise ModelError('El modelo local devolvió contenido no válido.') from None
    finally:
        conn.close()


COLOR_FIELDS = r'(?P<bg>fondo|background)|(?P<fg>color principal|color de acento|acento|bot[oó]n(?:es)?|botones|accent|color)'


def explicit_colors(message):
    """Bind only a six-digit CSS literal alongside its identified field."""
    pattern = rf'\b(?:{COLOR_FIELDS})\b(?:\s+(?:a|al|en|de|del|el|color|es|sea|con|por|tono)){{0,4}}\s*[:=]?\s*(#[a-f0-9]{{6}})(?!\w)'
    values = {}
    for m in re.finditer(pattern, message, re.I):
        values['background' if m['bg'] else 'accent'] = m.group(3).lower()
    return values


KIND_PATTERNS = {'psicologia': r'psicolog[ií]a|psic[oó]log[oa]s?', 'restaurante': r'restaurante|restor[aá]n', 'portafolio': r'portafolio|portfolio', 'curriculum': r'curr[ií]culum|curr[ií]culo|cv', 'catalogo': r'cat[aá]logo', 'emprendimiento': r'emprendimiento', 'comercial': r'(?:sitio|p[aá]gina|web) comercial', 'servicios': r'(?:sitio|p[aá]gina|web) de servicios', 'landing': r'landing', 'profesional': r'(?:sitio|p[aá]gina|web) profesional'}


def explicit_kind(message):
    matches = [k for k, pattern in KIND_PATTERNS.items() if re.search(r'\b(?:' + pattern + r')\b', message, re.I)]
    return matches[0] if len(matches) == 1 else None


CTA_LABELS = ['Ver la carta', 'Conocer el enfoque', 'Ver el portafolio', 'Explorar el catálogo', 'Conocer los servicios', 'Ver experiencia', 'Explorar el proyecto', 'Ver más detalles']


def concise_section(section):
    # The demo asks for one sentence. Keep a complete model-written sentence, not a cut-off second one.
    body = section['body'].strip()
    sentence = re.match(r'^(.+?[.!?])(?:\s|$)', body)
    return {**section, 'body': sentence[1] if sentence else body}


def edit_fields(message):
    # Narrow unambiguous requests BEFORE decoding so the model cannot rewrite unrelated keys.
    cues = {'append': r'\b(añad|agreg|incorpor|sum[aá]|incluy|inclu[ií]r|insert)\w*\b.{0,45}\b(secci[oó]n|bloque|apartado)', 'background': r'\b(fondo|background)\b',
            'accent': r'\b(acento|principal|botones|paleta|accent)\b', 'subtitle': r'\bsubt[ií]tulo\b', 'cta': r'\b(cta|llamada a la acci[oó]n|texto del bot[oó]n)\b'}
    keys = {k for k, pattern in cues.items() if re.search(pattern, message, re.I)} | explicit_colors(message).keys()
    if 'append' not in keys and re.search(r'\bt[ií]tulo\b', message, re.I):
        keys.add('title')
    if 'background' not in keys and re.search(r'\bcolores?\b|\bcolor\b', message, re.I):
        keys.add('accent')
    return keys


def generate(message: str, current: dict | None = None) -> dict:
    if not isinstance(message, str) or not message.strip() or len(message) > 2400:
        raise ValueError('Escribe una solicitud de entre 1 y 2400 caracteres.')
    if current is None:
        kind = explicit_kind(message)
        generic = re.fullmatch(r'\s*(?:(?:hola|buenas)[,!. ]*)?(?:(?:quiero|crea|crear|haz|diseña|necesito|me gustaría)(?:\s+(?:hacer|crear|diseñar))?\s+)?(?:un[ao]?\s+)?(?:web|p[aá]gina(?:\s+web)?|sitio(?:\s+web)?|proyecto)(?:\s+por favor)?[.!? ]*', message, re.I)
        if generic:
            return infer('Pregunta en español qué actividad o tema quiere presentar y para quién. Haz una pregunta breve, sin proponer un rubro.', {'encargo':message}, QUESTION)
        topic_ctas = {'restaurante':['Ver la carta','Conocer la cocina'], 'psicologia':['Conocer el enfoque','Ver la primera consulta'], 'portafolio':['Explorar la galería','Ver el portafolio']}
        fields = {**FIELDS, 'cta': {'type':'string','enum':topic_ctas.get(kind, CTA_LABELS)}, 'sections': {'type':'array','minItems':2,'maxItems':2,'items':SECTION}}
        if kind:
            fields['kind'] = {'type':'string','enum':[kind]}
        schema = obj({'project': obj(fields)})
        if not kind:
            schema = {'oneOf': [QUESTION, schema]}
        result = infer('Redacta un proyecto si el usuario identifica un tema/actividad; en caso contrario pregunta para qué actividad será la web. Escribe 2 secciones con títulos y contenidos DISTINTOS: primero el enfoque y luego cómo explorar la propuesta. No inventes ejemplos de platos, proyectos ni servicios no confirmados. Cada sección sólo una frase. Elige el cta más pertinente.',
                       {'encargo': message}, schema)
        if 'question' in result:
            return result
        project = result['project']
        # Drop repeated headings rather than presenting the same marketing paragraph twice.
        seen = set()
        sections = []
        for section in project['sections']:
            h = section['heading'].strip().casefold()
            if h not in seen:
                sections.append(concise_section(section))
                seen.add(h)
        project = {**project, 'sections': sections}
    else:
        validate(current, PROJECT)
        keys = edit_fields(message)
        props = {k:v for k,v in EDIT['properties'].items() if k in keys}
        heading = re.search(r'(?:titulad[oa]|llamad[oa]|secci[oó]n|apartado)\s+[«“\"]([^»”\"<>\n]{1,80})[»”\"]', message, re.I)
        if heading and 'append' in props:
            props['append'] = obj({'heading': {'type':'string','enum':[heading[1]]}, 'body':SECTION['properties']['body']})
        patch_schema = obj(props) if keys else EDIT
        response_schema = obj({'patch': patch_schema}) if keys else {'oneOf': [obj({'patch': EDIT}), QUESTION]}
        # For appends, old paragraph text invites copying; give only editorial context and existing headings.
        context = ({k:current[k] for k in ('kind','title','subtitle')} | {'secciones_existentes':[s['heading'] for s in current['sections']]}) if 'append' in keys else current
        result = infer('Modifica sólo lo solicitado. Devuelve patch con ÚNICAMENTE los campos que cambian. Campos posibles: title, subtitle, cta, kind, accent (botones o color principal), background (fondo). Para añadir una sección nueva usa append:{heading,body}. Para modificar una sección usa replace:{index,heading,body}, índice desde 0. Puedes combinar color y sección. NUNCA repitas los demás campos.',
                       {'proyecto_actual': context, 'cambio_solicitado': message}, response_schema)
        if 'question' in result:
            return result
        edits = result['patch'].copy()
        if 'kind' in edits:
            new_kind = explicit_kind(message)
            if new_kind and re.search(r'\b(?:convierte|convertir|transforma|cambia.{0,20}(?:tipo|rubro|categor[ií]a)|pasa.{0,12} a)\b', message, re.I):
                edits['kind'] = new_kind
            else:
                edits.pop('kind')
        if not edits:
            raise ModelError('El modelo local no propuso ningún cambio.')
        sections = list(current['sections'])
        if 'replace' in edits:
            edit = edits.pop('replace').copy()
            index = edit.pop('index')
            if index >= len(sections):
                raise ModelError('El modelo local indicó una sección inexistente.')
            sections[index] = concise_section(edit)
        if 'append' in edits:
            if len(sections) >= 8:
                raise ModelError('El proyecto ya tiene ocho secciones.')
            sections.append(concise_section(edits.pop('append')))
        project = {**current, **edits, 'sections': sections}
    project.update(explicit_colors(message))
    return {'project': {**project, 'accent': project['accent'].lower(), 'background': project['background'].lower()}}
