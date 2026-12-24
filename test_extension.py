import unittest
import tempfile
import json
from pathlib import Path
from simulate import snapshot
from drishti import investigate
from benchmark import trials
from planner import choose

class Extension(unittest.TestCase):
    def run_snapshot(self,data,**opts):
        with tempfile.TemporaryDirectory() as folder:
            for k,v in data.items():
                (Path(folder)/(k+'.json')).write_text(json.dumps(v))
            return investigate(folder,**opts)

    def test_independent(self):
        for name,path,codes,status in trials():
            with self.subTest(name=name):
                d=investigate(path)
                # The frozen benchmark predates typed alerts. Its raw score stays
                # unchanged. Separately check the stricter clearance contract.
                if status=='false alarm' and d['signal']['kind']=='unspecified':
                    self.assertEqual(d['status'],'inconclusive')
                    self.assertIsNone(d['incident'])
                    typed={f.stem:json.loads(f.read_text()) for f in path.glob('*.json')}
                    typed['signal']['kind']='volume_or_freshness'
                    d=self.run_snapshot(typed)
                self.assertEqual((sorted(d['classes']),d['status']),(sorted(codes),status))

    def test_second_mechanisms(self):
        # For each new mechanism, test both sides of its decision boundary.
        samples=[
          ({'queue_seconds':105},{},{'queue_limit':100},'queue_seconds',100),
          ({},{'type_errors':2},{'strict_types':1},'strict_types',0),
          ({},{'rows_before':40,'rows_after':25},{'preserve_rows':1},'rows_after',40),
          ({'quota_rejections':3},{},{'quota_remaining':0},'quota_remaining',2),
          ({'denied':1},{},{'policy_denied':1},'policy_denied',0),
          ({'disk_requested':150},{},{'disk_free':100},'disk_requested',90),
          ({'http_status':504},{},{'retries_left':0},'retries_left',1),
          ({},{'duplicates':3},{'allowed_duplicates':1},'duplicates',1),
          ({'loaded_major':2,'import_failed':1},{},{'min_major':3},'loaded_major',3)]
        for i,(logs,profiles,changes,field,healthy) in enumerate(samples,1):
            with self.subTest(family=i):
                data=snapshot([('transform',logs,profiles,changes)])
                d=self.run_snapshot(data)
                self.assertEqual(d['classes'],['F'+str(i)])
                self.assertEqual(d['status'],'diagnosed')
                for source in ('logs','profiles','changes'):
                    for row in data[source]:
                        if row['field']==field: row['value']=healthy
                self.assertFalse(self.run_snapshot(data)['classes'])

    def test_hidden_producer(self):
        d=snapshot([('transform',{'duration':7},{},{'timeout':4})])
        d['manifests'][1]['run']='other'
        self.assertEqual(self.run_snapshot(d)['status'],'inconclusive')
        self.assertEqual(self.run_snapshot(d,mode='single')['status'],'diagnosed')

    def test_planner_reorders(self):
        d=snapshot([('report',{'duration':7},{},{'timeout':4})])
        def sources(report):
            return [t['tool'] for t in report['trace'] if t['filters'].get('asset')=='report']
        a=self.run_snapshot(d)
        self.assertLess(sources(a).index('changes'),sources(a).index('profiles'))
        b=self.run_snapshot(d,costs={'logs':20})
        self.assertLess(sources(b).index('profiles'),sources(b).index('logs'))
        self.assertEqual(a['classes'],b['classes'])
        self.assertEqual(choose({'a':(['p','p'],['g']),'b':(['p','q'],[])},{'a':1,'b':1})[0],'b')
        with self.assertRaises(ValueError): self.run_snapshot(d,costs={'logs':0})

    def test_bypass_and_cycle(self):
        data=snapshot([('ingest',{'duration':7},{},{'timeout':4})])
        data['edges'].extend([dict(src='ingest',dst='report',affected=False),
                              dict(src='report',dst='transform',affected=True)])
        for _ in range(2):
            d=self.run_snapshot(data)
            self.assertEqual(d['classes'],['F1'])
            self.assertEqual(d['hypotheses'][0]['path'],['ingest','transform','report'])
            data['edges'].reverse()

    def test_unknown_intermediate(self):
        data=snapshot([('ingest',{'duration':7},{},{'timeout':4})])
        data['manifests'][1]['run']='absent'
        self.assertFalse(self.run_snapshot(data)['causes'])

    def test_consumption_precedes_production(self):
        data=snapshot([('ingest',{'duration':7},{},{'timeout':4})])
        data['runs'][1]['time']='2026-12-18T08:31:00Z'
        self.assertFalse(self.run_snapshot(data)['causes'])
