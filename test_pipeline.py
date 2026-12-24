"""Check actual SQL outputs before testing any particular diagnosis policy."""
import unittest
from pipeline import SCENARIOS, execute


class SQLPipeline(unittest.TestCase):
    def test_join_changes_size(self):
        for n in (4, 37, 60, 91):
            count = (n+3)//4
            for name, delta in [('healthy',0), ('fanout',count), ('dropped',-count)]:
                data = execute(name, size=n)
                join = next(row for row in data['profiles'] if row['field']=='join_rows')
                self.assertEqual(join['value'], n+delta)
                self.assertEqual(data['metrics'][-1]['actual'], 0 if delta else n)
                self.assertEqual(data['edges'][-1]['input_rows'], 0 if delta else n)

    def test_source_controls(self):
        for name, field, value in [('schema','matched_columns',2), ('nulls','nulls',11),
                                    ('duplicate','duplicates',1)]:
            data = execute(name, size=41)
            profile = next(row for row in data['profiles'] if row['field']==field)
            self.assertEqual(profile['value'],value)
            self.assertEqual(data['effects'][0]['field'],field)
            self.assertEqual([m['actual'] for m in data['metrics']], [0,0,0])
            self.assertEqual([e['input_rows'] for e in data['edges']], [0,0])

    def test_retry(self):
        for scenario, expected in [('recovered',60), ('retry_failure',0)]:
            data = execute(scenario)
            self.assertEqual(data['edges'][-1]['src_run'],'t2')
            self.assertEqual(data['metrics'][-1]['actual'],expected)
            self.assertEqual(data['effects'][0]['run'],'t1')
            self.assertEqual(len(data['effects']),1 if expected else 2)

    def test_lineage(self):
        for name in SCENARIOS:
            data=execute(name)
            self.assertEqual(data,execute(name))
            self.assertNotIn('scenario',data)
            runs={r['run']:r['time'] for r in data['runs']}
            selected={m['run']:m['time'] for m in data['manifests']}
            self.assertEqual(len(selected),3)
            for edge in data['edges']:
                self.assertNotIn('affected',edge)
                self.assertLess(selected[edge['src_run']],edge['consumed_at'])
                self.assertLess(edge['consumed_at'],runs[edge['dst_run']])
            for e in data['effects']:
                self.assertLess(e['time'],runs[e['run']])
                self.assertTrue(any(p['run']==e['run'] and p['field']==e['field']
                                    and p['time']<=e['time'] for p in data['profiles']))

    def test_invalid(self):
        for scenario,n in [('unknown',6), ('fanout',0), ('healthy',10001)]:
            with self.assertRaises(ValueError):
                execute(scenario,size=n)
