"""Adapter unit tests; real inference tests live under model_setup/."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model


class ModelTests(unittest.TestCase):
    def test_empty_request_never_reaches_inference(self):
        with self.assertRaises(ValueError):
            model.generate('  ', None)

    def test_precise_edit_preserves_unmentioned_fields(self):
        original = {'kind':'landing','title':'Luz','subtitle':'Luz del sur','cta':'Ver obras','accent':'#ffffff','background':'#111111','sections':[{'heading':'Obras','body':'Colección de obras.'}]}
        wrong = {'patch':{'accent':'#ff5733','append':{'heading':'Muestras','body':'Descubre las muestras.'}}}
        with patch.object(model,'infer',return_value=wrong):
            changed = model.generate('Cambia el color principal a #216a52 y añade una sección titulada «Muestras».', original)['project']
        self.assertEqual(changed, {**original,'accent':'#216a52','sections':[*original['sections'],wrong['patch']['append']]})
        self.assertEqual(len(original['sections']),1)

    def test_two_literal_colors_are_not_swapped(self):
        self.assertEqual(model.explicit_colors('Fondo #DDFfe0 y botones #0000ff.'), {'background':'#ddffe0','accent':'#0000ff'})
        self.assertEqual(model.explicit_colors('Fondo #AABBCCDD'), {})

    def test_requested_kind_and_ambiguous_kind(self):
        self.assertEqual(model.explicit_kind('Crea un portafolio profesional.'), 'portafolio')
        self.assertEqual(model.explicit_kind('Una web de psicología para adultos.'), 'psicologia')
        self.assertIsNone(model.explicit_kind('Un sitio sobre bicicletas.'))
        self.assertIsNone(model.explicit_kind('Quiero un restaurante o un portafolio.'))

    def test_edit_cannot_change_kind_implicitly(self):
        original = {'kind':'portafolio','title':'Luz','subtitle':'Luz del sur','cta':'Ver obras','accent':'#ffffff','background':'#111111','sections':[{'heading':'Obras','body':'Colección de obras.'}]}
        with patch.object(model,'infer',return_value={'patch':{'kind':'landing','subtitle':'Estudio de luz'}}):
            changed = model.generate('Hazlo más sobrio',original)['project']
        self.assertEqual(changed, {**original,'subtitle':'Estudio de luz'})

    def test_connection_failure_is_not_a_project(self):
        with patch('http.client.HTTPConnection.request', side_effect=ConnectionRefusedError):
            with self.assertRaisesRegex(RuntimeError, 'modelo local'):
                model.generate('Un restaurante de cocina vegetal', None)
