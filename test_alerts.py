import json
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from alerts import correlate, investigate_batch


def observation(minute=10, target='report', run='a1', breach=True):
    signal = dict(kind='volume', partition='p1', asset=target, alerts=['same'])
    metric = dict(expected=100, actual=0 if breach else 100, delay_minutes=0, sla_minutes=5,
                  time=f'2026-12-18T08:{minute:02d}:00Z', ref='E1')
    execution = dict(asset='upstream', partition='p1', run=run)
    evidence = dict(E1=dict(source='metrics', **metric),
                    E2=dict(source='runs', time='2026-12-18T08:00:00Z', version='v1', **execution))
    hypothesis = dict(rule='F2', verdict='supported', refs=['E2', 'E1'], **execution)
    return dict(signal=signal, detection=[metric], incident=breach, mode='adaptive',
                status='diagnosed' if breach else 'false alarm', evidence=evidence,
                hypotheses=[hypothesis] if breach else [])


class AlertTests(unittest.TestCase):
    def test_independent_ids_and_shared_causes(self):
        batch = correlate([observation(), observation(target='report2'),
                           observation(11, run='different')])
        self.assertEqual([g['members'] for g in batch['groups']], [[0, 1], [2]])
        self.assertEqual(batch['duplicates'], [])
        self.assertEqual(len(batch['groups'][0]['witnesses']), 2)

    def test_duplicate_only_within_same_observation(self):
        first = observation()
        first['signal']['alerts'].append('same')
        batch = correlate([first, observation(), observation(11)])
        self.assertEqual([(r['first'], r['repeat']) for r in batch['duplicates']], [(0, 0), (0, 1)])

    def test_bridge(self):
        middle = observation(target='second')
        extra = observation(run='a2')
        middle['evidence']['E3'] = extra['evidence']['E2']
        middle['hypotheses'].append(dict(extra['hypotheses'][0], refs=['E3']))
        batch = correlate([observation(), middle, observation(target='third', run='a2')])
        self.assertEqual(len(batch['groups']), 3)

    def test_partial_is_not_common_cause_proof(self):
        second = dict(observation(target='second'), status='partial')
        self.assertEqual(len(correlate([observation(), second])['groups']), 2)

    def test_recovery_keeps_breach(self):
        reports = [observation(25, breach=False), observation(10), observation(13)]
        saved = deepcopy(reports)
        batch = correlate(reports)
        self.assertEqual(batch['recoveries'][0]['breaches'], [1, 2])
        self.assertEqual(batch['recoveries'][0]['state'], 'transient breach')
        self.assertEqual(correlate(reports, 14)['recoveries'][0]['state'], 'recovered')
        self.assertEqual(saved, reports)

    def test_changed_contract_or_unknown_symptom(self):
        healthy = observation(20, breach=False)
        healthy['detection'][0]['expected'] += 1
        self.assertFalse(correlate([observation(), healthy])['recoveries'])
        healthy = observation(20, breach=False)
        healthy['signal']['kind'] = 'unknown'
        self.assertFalse(correlate([observation(), healthy])['recoveries'])

    def test_conflicting_observations(self):
        batch = correlate([observation(), observation(10, breach=False), observation(22, breach=False)])
        self.assertEqual(batch['conflicting_observations'], [0, 1])
        self.assertFalse(batch['recoveries'])

    def test_conflicting_causes(self):
        result = correlate([observation(), observation(run='a2')])
        self.assertEqual(result['conflicting_observations'], [0, 1])
        self.assertTrue(all(not g['causes'] for g in result['groups']))

    def test_batch_read_only(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for i in (0, 1):
                folder = root / str(i)
                folder.mkdir()
                for f in Path('samples/10').glob('*.json'):
                    data = json.loads(f.read_text())
                    if f.name == 'signal.json':
                        data.update(kind='volume', alerts=['ping'])
                    (folder / f.name).write_text(json.dumps(data))
            original = {p:p.read_bytes() for p in root.glob('*/*')}
            result = investigate_batch([root/'0',root/'1'])
            self.assertEqual(len(result['reports']), 2)
            self.assertEqual({p:p.read_bytes() for p in root.glob('*/*')}, original)
            with self.assertRaises(ValueError):
                investigate_batch([], budget=3)
