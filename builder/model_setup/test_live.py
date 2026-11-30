"""Manual integration test: fixed public examples, REAL inference, optional evidence file."""
import argparse
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model import generate, validate, PROJECT

CASES = {
    'restaurante': ('Crea una web de restaurante llamada Brasa del Valle con cocina chilena de temporada.', 'Menú de temporada'),
    'psicologia': ('Crea una web de psicología llamada Espacio Lumbre para orientación emocional de adultos.', 'Primera consulta'),
    'portafolio': ('Crea un portafolio fotográfico llamado Luz Austral con fotografías de paisajes patagónicos.', 'Cuaderno de viaje'),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record', type=Path, help='Guarda únicamente estas solicitudes de prueba y sus respuestas reales.')
    args = parser.parse_args()
    rows = []

    def call(message, current=None):
        start = time.monotonic()
        answer = generate(message, current)
        elapsed = round(time.monotonic() - start, 2)
        rows.append({'message': message, 'seconds': elapsed, 'response': answer})
        if args.record:
            args.record.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
        print('Inference:', elapsed, 'seconds', flush=True)
        return answer

    for kind, (brief, heading) in CASES.items():
        project = call(brief)['project']
        validate(project, PROJECT)
        assert project['kind'] == kind, project['kind']
        assert any(s['body'] for s in project['sections'])
        assert 1 <= len(project['cta'].split()) <= 5 and project['cta'][-1].isalpha(), project['cta']
        assert len({s['heading'].casefold().strip() for s in project['sections']}) == len(project['sections']), 'Encabezados duplicados'
        edited = call('Cambia el color principal a #216a52 y añade una sección titulada «' + heading + '». No cambies nada más.', project)['project']
        assert edited['accent'] == '#216a52', edited['accent']
        assert edited['sections'][:-1] == project['sections']
        assert edited['sections'][-1]['heading'].casefold() == heading.casefold(), edited['sections'][-1]
        assert {k:v for k,v in edited.items() if k not in ('accent','sections')} == {k:v for k,v in project.items() if k not in ('accent','sections')}
    assert 'question' in call('Quiero una web.')
    print('PASS: tres categorías, tres revisiones compuestas y una aclaración.', flush=True)


if __name__ == '__main__':
    main()
