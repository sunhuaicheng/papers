import json
import unittest
import tempfile
from build import ROOT,collect,validate,Path

class Build(unittest.TestCase):
    def setUp(self):
        self.r=json.loads(next((ROOT/'examples').glob('*.json')).read_text())
    def test_example(self):
        validate(self.r,True)
        with self.assertRaises(ValueError):
            validate(self.r)
    def test_valid(self):
        validate(dict(self.r,status='ready'))
    def test_reject(self):
        for bad in [dict(status='pending'),dict(url='javascript:alert(1)'),dict(sections=[]),dict(date='2026-02-30'),dict(private_note='secret')]:
            with self.assertRaises(ValueError):
                validate({**self.r,'status':'ready',**bad})
    def test_duplicate(self):
        with tempfile.TemporaryDirectory() as d:
            for file in ['alpha','beta']:
                Path(d,file+'.json').write_text(json.dumps(dict(self.r,status='ready')))
            with self.assertRaisesRegex(ValueError,'duplicate paper URL'):
                collect(Path(d))
