import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from mu_nid_validation_claim_audit.audit import audit, claims, evidence, prose
from mu_nid_validation_claim_audit.phrases import NIDVALIDATION, NONIDVALIDATION, GENERIC_NAMES

class AuditTests(unittest.TestCase):
    def test_phrases(self):
        for values, count in ((NIDVALIDATION, 50), (NONIDVALIDATION, 24), (GENERIC_NAMES, 24)):
            self.assertEqual(len(values), count)
            self.assertEqual(len(set(values)), count)
        for phrase in NIDVALIDATION:
            self.assertEqual(claims(phrase), (True, False), phrase)
        for phrase in NONIDVALIDATION:
            self.assertTrue(any(p in phrase for p in NIDVALIDATION), phrase)
            self.assertEqual(claims(phrase), (False, True), phrase)
        self.assertEqual(claims('validate nid and no nid validation'), (True, True))
        self.assertEqual(claims('science fiction'), (False, False))
        self.assertEqual(claims(prose('```\nvalidate nid\n```')), (False, False))

    def test_routes_and_shadows(self):
        for source in ('from stdnum.mu.nid import validate\nvalidate(x)', 'from stdnum.mu.nid import is_valid as v\nv(x)', 'import stdnum.mu.nid as c\nc.validate(x)', 'from stdnum.mu import nid\nnid.is_valid(x)', 'import stdnum\nstdnum.mu.nid.validate(x)', 'from stdnum import mu\nmu.nid.validate(x)'):
            self.assertTrue(evidence(source), source)
        for name in GENERIC_NAMES:
            self.assertTrue(evidence('obj.' + name + '(x)'), name)
        for source in ('validate(x)', 'x.validate(x)', 'from stdnum.mu.nid import validate', 'from stdnum.mu.nid import compact\ncompact(x)', 'from stdnum.mu.nid import validate\ndef validate(x): pass\nvalidate(x)', 'import stdnum.mu.nid as c\nc = object()\nc.validate(x)', 'from stdnum.mu import dui\ndui.validate(x)'):
            self.assertFalse(evidence(source), source)

    def test_audit_and_cli(self):
        env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))
        def run(*args):
            return subprocess.run([sys.executable, '-m', 'mu_nid_validation_claim_audit', *args], env=env, capture_output=True, text=True)
        self.assertEqual(run('--version').stdout.strip(), '0.1.0')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'README.md').write_text('validate nid')
            result = run('audit', tmp, '--json')
            self.assertEqual(result.returncode, 2)
            finding = json.loads(result.stdout)['findings'][0]
            self.assertEqual(finding['id'], 'documented-mu-nid-validation-claim-false')
            self.assertEqual(run('audit', tmp, '--fail-on', finding['id']).returncode, 1)
            self.assertEqual(run('audit', tmp, '--ignore', finding['id']).returncode, 0)
            (root / 'tests').mkdir()
            (root / 'tests/test_x.py').write_text('from stdnum.mu.nid import validate\nvalidate(x)')
            self.assertEqual(audit(root)['findings'][0]['severity'], 'MEDIUM')
            (root / 'main.py').write_text('from stdnum.mu.nid import validate\nvalidate(x)')
            self.assertEqual(run('audit', tmp).returncode, 0)
            (root / 'README.md').write_text('no nid validation')
            self.assertEqual(json.loads(run('audit', tmp, '--json').stdout)['findings'][0]['id'], 'documented-no-mu-nid-validation-claim-false')
            self.assertIn('Claim:', run('audit', tmp, '--verbose').stderr)
        self.assertEqual(run('audit', '/nonexistent/mu-nid-test').returncode, 1)

    def test_self_audit(self):
        self.assertEqual(claims(prose((ROOT / 'README.md').read_text())), (False, False))
        self.assertEqual(audit(ROOT)['findings'], [])

    @unittest.skipUnless(importlib.util.find_spec('stdnum') is not None, 'python-stdnum is not installed')
    def test_upstream_facts(self):
        from stdnum.mu import nid
        from stdnum.exceptions import InvalidChecksum, InvalidFormat, InvalidLength, InvalidComponent
        for value in ('A0101901234563', 'a0101901234563', ' A010190 1234563 ',
                      'S1506850000017', 'M311299999999D', 'Z290200123456A'):
            self.assertTrue(nid.is_valid(value), value)
        for value, exc in (('', InvalidLength), ('A010190123456', InvalidLength),
                           ('1010190123456X', InvalidFormat), ('A0101901234560', InvalidChecksum),
                           ('A3213901234566', InvalidComponent), ('A0113901234566', InvalidComponent),
                           ('A290201123456C', InvalidComponent), ('A010190-1234563', InvalidLength)):
            with self.subTest(value=value):
                with self.assertRaises(exc):
                    nid.validate(value)
        for name in ('validate', 'is_valid', 'compact', 'clean', 'calc_check_digit'):
            self.assertTrue(hasattr(nid, name))
        self.assertFalse(hasattr(nid, 'format'))
        self.assertEqual(nid.compact(' a010190 1234563 '), 'A0101901234563')
        self.assertEqual(nid.calc_check_digit('A010190123456'), '3')
        self.assertEqual(nid.calc_check_digit('M311299999999'), 'D')

if __name__ == '__main__':
    unittest.main()
