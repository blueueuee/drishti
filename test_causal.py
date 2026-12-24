import json
import tempfile
import unittest
from pathlib import Path

from drishti import investigate
from pipeline import execute
from simulate import snapshot
from audit_eval import probes, sqlite_trials, compare


class Attribution(unittest.TestCase):
    def run_data(self,data):
        with tempfile.TemporaryDirectory() as tmp:
            for k,v in data.items():
                (Path(tmp)/(k+'.json')).write_text(json.dumps(v))
            return investigate(tmp)

    def test_duplicate_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp)/'signal.json').write_text('{"asset":"x","asset":"y","partition":"p"}')
            with self.assertRaisesRegex(ValueError,'Duplicate key'):
                investigate(tmp)

    def test_revision_coincidence(self):
        data=snapshot([('report',{'exceptions':1},{},{'version_changed':1})])
        self.assertFalse(self.run_data(data)['causes'])

    def test_delay_needs_timing(self):
        data=snapshot([('transform',{}, {'nulls':4},{'allowed_nulls':2})])
        data['signal']['kind']='freshness'
        for m in data['metrics']: m['actual']=m['expected']
        self.assertFalse(self.run_data(data)['causes'])

    def test_untyped_healthy(self):
        data=execute('healthy')
        data['signal'].pop('kind')
        data['signal']['text']='Unverified condition'
        r=self.run_data(data)
        self.assertIsNone(r['incident'])
        self.assertEqual(r['confidence'],'low')

    def test_no_silent_downgrade(self):
        data=execute('nulls')
        del data['effects']
        self.assertFalse(self.run_data(data)['causes'])

    def test_consumption(self):
        for update in [dict(input_rows=1),dict(src_run='other'),dict(dst_run='other'),
                       dict(consumed_at='2024-12-01T11:10:00Z')]:
            data=execute('nulls')
            data['edges'][0].update(update)
            self.assertFalse(self.run_data(data)['causes'])

    def test_effect_needs_measurement(self):
        data=execute('schema')
        data['effects'][0]['field']='required_columns'
        self.assertFalse(self.run_data(data)['causes'])

    def test_competing_triggers(self):
        data=snapshot([('report',{'duration':7,'memory_peak':9},{},{'timeout':4,'memory_limit':5})])
        self.assertFalse(self.run_data(data)['causes'])

    def test_partial_coverage(self):
        data=execute('nulls')
        data['signal']['kind']='volume_or_freshness'
        data['metrics'][-1]['delay_minutes']=99
        r=self.run_data(data)
        self.assertEqual(r['status'],'partial')
        self.assertEqual(r['unexplained_symptoms'],['freshness'])

    def test_tight_budget(self):
        for suite in (sqlite_trials,probes):
            row,=compare(list(suite()),(12,),('adaptive',))
            self.assertEqual(row['failures'],[])
