import tempfile
import unittest
from pathlib import Path
from rehearsal_eval import probes, normalize, write_snapshot, run
from trial_caps import check_boundary


class RehearsalTests(unittest.TestCase):
    def test_frozen_and_typed_boundary(self):
        check_boundary()

    def test_contract_probes(self):
        for name, data, expected in probes():
            with self.subTest(case=name), tempfile.TemporaryDirectory() as tmp:
                write_snapshot(Path(tmp), normalize(data))
                for mode in ('fixed', 'adaptive'):
                    self.assertTrue(run(tmp, mode, None, 50, expected)['correct'], mode)
