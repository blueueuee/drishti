import json
import unittest
import tempfile
import threading
from pathlib import Path
from urllib.request import urlopen
from urllib.error import HTTPError
from pipeline import execute
from alerts import correlate
from drishti import investigate
from server import create_server
from render import render
import test_adapters


def review(data):
    with tempfile.TemporaryDirectory() as tmp:
        for name, rows in data.items():
            (Path(tmp)/(name+'.json')).write_text(json.dumps(rows))
        return investigate(tmp)


def late():
    data=execute('fanout')
    data['signal']['kind']='freshness'
    for m in data['metrics'][1:]:
        m.update(actual=60,delay_minutes=20)
    data['edges'][-1].update(input_rows=60,due_at='2026-12-21T08:15:00Z')
    data['effects'][0].update(event='delay',delay_minutes=15,lost_rows=0)
    return data


class ReviewTests(unittest.TestCase):
    def test_late_full_delivery(self):
        data=late()
        d=review(data)
        self.assertEqual((d['status'],d['confidence']),('diagnosed','high'))
        self.assertEqual(d['hypotheses'][0]['explained'],['freshness'])
        data['edges'][-1].pop('due_at')
        self.assertFalse(review(data)['causes'])

    def test_no_post_consumption_effect(self):
        data=execute('fanout')
        data['edges'][-1]['consumed_at']='2026-12-21T08:14:00Z'
        data['effects'][0]['time']='2026-12-21T08:15:00Z'
        d=review(data)
        self.assertFalse(d['causes'])
        self.assertIn('after downstream consumption',' '.join(d['missing']))

    def test_no_time_credit_for_short_transfer_delay(self):
        data=late()
        data['edges'][-1]['due_at']='2026-12-21T08:29:59Z'
        self.assertFalse(review(data)['causes'])

    def test_empty_effect_table_preserved(self):
        fixture=test_adapters.TestImports()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        fixture.airflow()
        fixture.data['effects']=[]
        fixture.run_import()
        self.assertTrue((fixture.out/'effects.json').exists())
        self.assertFalse(investigate(fixture.out)['causes'])

    def test_recovery(self):
        a=review(execute('fanout'))
        b=review(execute('recovered'))
        batch=correlate([a,a,b])
        self.assertEqual(len(batch['duplicates']),1)
        self.assertEqual(batch['conflicting_observations'],[])
        self.assertEqual(batch['recoveries'][0]['elapsed_seconds'],600)

    def test_empty_panel(self):
        body=render(review(execute('healthy')))
        self.assertIn('if (!input || !select) continue',body)

    def test_http(self):
        with create_server(0) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                def get(path):
                    with urlopen(f'http://127.0.0.1:{server.server_port}'+path,timeout=8) as r:
                        return r.read()
                self.assertIn(b'Investigate',get('/'))
                self.assertEqual(json.loads(get('/api/report?case=11'))['status'],'inconclusive')
                self.assertEqual(json.loads(get('/api/report?case=12'))['classes'],['F3'])
                for path in ('/api/report?case=../','/?budget=101','/drishti.py'):
                    with self.assertRaises(HTTPError):get(path)
            finally:
                server.shutdown()
                thread.join()

