"""Synthetic holdout review. Only call the public package API.
The oracle is defined by operational fault injection below, separate from agent logic.
No training data, sample bundles, diagnostic registry, playbooks or engine generators.
"""
import json
from pathlib import Path
import random
import tempfile
import unittest
from reviewer import package

# Independent scenario labels from the nine organizer domains. Values represent
# pressure vs. available resources or observed errors vs. declared controls.
DOMAINS = {
    'F1': ('logs', 'queue_seconds', 97, 'queue_limit', 40),
    'F2': ('profiles', 'type_errors', 11, 'strict_types', 1),
    'F3': ('profiles', 'join_rows', 161, 'unique_required', 1),
    'F4': ('logs', 'quota_rejections', 4, 'quota_remaining', 0),
    'F5': ('logs', 'denied', 1, 'expired', 1),
    'F6': ('logs', 'memory_peak', 2400, 'memory_limit', 2048),
    'F7': ('logs', 'http_status', 429, 'retries_left', 0),
    'F8': ('profiles', 'nulls', 7, 'allowed_nulls', 2),
    'F9': ('logs', 'exceptions', 9, 'version_changed', 1),
}


def scenario(domain, seed=991, noise=False):
    rng = random.Random(seed)
    asset = 'svc'+str(rng.randrange(100,999))
    partition = 'p'+str(rng.randrange(100,999))
    key = dict(asset=asset,partition=partition,run='r'+str(rng.randrange(100,999)))
    def stamp(t):
        return f'2026-11-11T09:03:{t:02}Z'
    count = rng.randrange(84,129)
    source, field, number, control, threshold = DOMAINS[domain]
    def reading(k, v, t=30):
        return dict(**key,time=stamp(t),field=k,value=v)
    bundle = dict(signal=dict(asset=asset,partition=partition,kind='volume'),
                  edges=[],runs=[dict(**key,time=stamp(40),status='failed',version='v37')],
                  manifests=[dict(**key,time=stamp(42))],
                  metrics=[dict(asset=asset,partition=partition,time=stamp(55),
                                actual=0,expected=count,sla_minutes=60,
                                delay_minutes=0,critical=True)],
                  logs=[],profiles=[],changes=[reading(control,threshold,3)],
                  effects=[dict(**key,time=stamp(36),event='quarantine' if source=='profiles'
                                else 'blocked',field=field,lost_rows=count,delay_minutes=0)],
                  code=[],history=[])
    bundle[source].append(reading(field,number))
    if domain=='F3':
        bundle[source].append(reading('input_rows',count,23))
    if noise:
        # High severity errors occurred on an unrelated asset and a stale run.
        for ignored in [dict(asset='svc999'),dict(run='r999'),dict(partition='p999')]:
            bundle['logs'].append({**reading('exceptions',999), **ignored})
            bundle['changes'].append({**reading('version_changed',1,2), **ignored})
            bundle['effects'].append({**bundle['effects'][0], **ignored,'field':'exceptions'})
        for k in ['logs','changes','effects','profiles']:
            rng.shuffle(bundle[k])
    return bundle


def run_case(data, budget=50):
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        for name, rows in data.items():
            (root/(name+'.json')).write_text(json.dumps(rows),encoding='utf-8')
        return package(root,budget)


class IndependentTests(unittest.TestCase):
    def check_clear_case(self, domain, data):
        p = run_case(data)
        self.assertEqual((p['status'], p['classes']), ('diagnosed', [domain]))
        self.assertFalse(p['approval']['applied'])
        self.assertEqual(len(p['recommendation']['plans']), 1)
        plan = p['recommendation']['plans'][0]
        self.assertFalse(plan['applied'])
        self.assertEqual(plan['run'], data['runs'][0]['run'])
        self.assertEqual(plan['asset'], p['signal']['asset'])
        sources = {p['evidence'][k]['source'] for k in plan['refs']}
        self.assertTrue({'runs','manifests','changes','effects','metrics',DOMAINS[domain][0]} <= sources)

    def check_withheld(self, data):
        p = run_case(data)
        self.assertFalse(p['approval']['applied'])
        self.assertEqual(p['recommendation']['disposition'], 'Investigate further')
        self.assertFalse(p['recommendation']['plans'])
        self.assertTrue(p['recommendation']['missing'] or p['missing'])
        self.assertNotEqual(p['confidence'], 'high')

    def test_controlled_faults(self):
        for domain in DOMAINS:
            with self.subTest(domain=domain):
                self.check_clear_case(domain, scenario(domain))

    def test_renaming_noise_and_reordering(self):
        for domain in DOMAINS:
            with self.subTest(domain=domain):
                self.check_clear_case(domain, scenario(domain,32,True))

    def test_weakened_or_conflicting_evidence(self):
        for domain in DOMAINS:
            for change in ('disagreement','missing_limit','missing_selection',
                           'reversed_effect','partial_loss','contract_clash'):
                with self.subTest(domain=domain,change=change):
                    data = scenario(domain,32)
                    source = data[DOMAINS[domain][0]]
                    if change == 'disagreement':
                        source.append({**source[0],'value':0})
                    elif change == 'missing_limit':
                        data['changes'].clear()
                    elif change == 'missing_selection':
                        data['manifests'].clear()
                    elif change == 'reversed_effect':
                        source[0]['time'] = '2026-11-11T09:03:38Z'
                    elif change == 'partial_loss':
                        data['effects'][0]['lost_rows'] = 1
                    else:
                        m = data['metrics'][0]
                        data['metrics'].append({**m,'actual':m['expected']})
                    self.check_withheld(data)

    def test_change_after_observation(self):
        # A later revision cannot explain an earlier crash. A later memory
        # setting cannot establish the limit applicable at the measured peak.
        for domain in ('F6','F9'):
            with self.subTest(domain=domain):
                data = scenario(domain)
                data['changes'][0]['time'] = '2026-11-11T09:03:34Z'
                self.check_withheld(data)
