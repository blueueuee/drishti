"""Cross-boundary checks with fresh data, local files and disposable SQLite/Git."""
import json
from pathlib import Path
from contextlib import closing
import shutil
import sqlite3
import subprocess
import tempfile
import threading
import unittest
from urllib.request import Request, urlopen
from unittest.mock import patch

from drishti import RULES, LOCATION, FIELDS
from mechanisms import register
from remediation import PLAYBOOK
from reviewer import Journal, offline
from server import create_server
from sources import Sources
from test_recommend2 import congestion, report


class WorkflowChecks(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.data=self.root/'private'
        self.base=self.data/'base'
        self.base.mkdir(parents=True)
        self.manifest=self.data/'sources.json'
        self.db=self.root/'reviews.sqlite'

    def configure(self,batch,bindings):
        for name,values in batch.items():
            (self.base/(name+'.json')).write_text(json.dumps(values))
        self.manifest.write_text(json.dumps(dict(snapshot='base',bindings=bindings)))
        return Sources(self.manifest)

    def test_units_and_dependencies(self):
        d=congestion()
        d['edges']=[dict(src='job',dst='gateway',affected=False)]
        self.assertEqual(report(d)['status'],'diagnosed')
        d['effects'][0]['unit']=d['metrics'][0]['unit']='bytes'
        self.assertEqual(report(d)['status'],'inconclusive')

    def test_numeric_contracts(self):
        for kind,unit,v,limit,op in [
                ('latency','ms',123,110,'max'),('performance','rows_per_s',21,24,'min'),
                ('saturation','percent',93,87,'max'),('error_rate','fraction',.09,.05,'max'),
                ('distribution','score',.15,.12,'max'),('quality','count',5,0,'equal'),
                ('new_dimension','units',-1,2,'min')]:
            with self.subTest(kind=kind):
                d=congestion()
                d['signal'].update(kind=kind,metric_id='dimension')
                m=d['metrics'][0]
                m.update(actual=77,expected=77,sla_minutes=4,delay_minutes=0,observed=v,
                         comparison=op,limit=limit,unit=unit,metric_id='dimension')
                d['effects']=[]
                r=report(d)
                self.assertTrue(r['incident'])
                self.assertFalse(r['recommendation']['plans'])
                m['observed']=limit
                self.assertEqual(report(d)['status'],'false alarm')

    def test_registration(self):
        with patch.dict(RULES),patch.dict(LOCATION),patch.dict(FIELDS),patch.dict(PLAYBOOK):
            register('F8z','Data quality','Outliers over contract','outliers','gt','allowed_outliers',
                     ('Review affected keys','Confirm definition','Loss of rare records','Recount','Restore mapping','Drop rows'))
            batch=congestion()
            row=batch['logs'].pop()
            batch['profiles']=[dict(row,field='outliers',value=7)]
            batch['changes'][0].update(field='allowed_outliers')
            batch['effects'][0]['field']='outliers'
            self.assertEqual(report(batch)['recommendation']['plans'][0]['rule'],'F8z')
            batch['changes'].clear()
            self.assertFalse(report(batch)['recommendation']['plans'])

    def test_replacement_and_journal(self):
        journal=Journal(self.db,{})
        data=congestion()
        d=journal.open(journal.store(data,[]),3)
        data['metrics'][0]['observed']=1
        with self.assertRaises(ValueError):
            journal.decide(d['package_id'],'RETURNED','Reviewer A','Missing evidence',50,(data,[]))
        self.assertEqual(journal.get(d['package_id'])['review_state'],'PENDING')
        with closing(sqlite3.connect(self.db)) as db,db:
            db.execute("UPDATE reviews SET body='{}'")
        with self.assertRaises(ValueError):
            journal.get(d['package_id'])

    @unittest.skipUnless(shutil.which('git'),'optional local Git is absent')
    def test_configured_http_review(self):
        d=congestion()
        for table in ('logs','metrics','changes','runs'):
            d.pop(table)
        root=self.data/'repository'
        root.mkdir()
        def git(*args):
            return subprocess.check_output(['git','-C',str(root),*args]).decode().strip()
        git('init','-q')
        def commit(text):
            (root/'report.sql').write_text(text)
            git('add','report.sql')
            git('-c','user.name=Test','-c','user.email=test@invalid.test','commit','-qm','fixture')
            return git('rev-parse','HEAD')
        first=commit('SELECT 1')
        second=commit('SELECT x FROM a JOIN b USING(id)')
        with closing(sqlite3.connect(self.data/'queries.sqlite')) as db,db:
            db.execute('CREATE TABLE query_history(query_id,finished_at,status,duration_seconds)')
            db.execute("INSERT INTO query_history VALUES ('q1','2026-11-20T10:17:20Z','failed',3.2)")
        scope='asset=gateway partition=p18 run=task76 time=2026-11-20T10:17:01Z '
        (self.data/'policy.ini').write_text(scope+'timeout=2')
        (self.data/'app.log').write_text(scope+'duration=3.2')
        d['manifests'][0]['time']='2026-11-20T10:17:29Z'
        d['effects'][0].update(field='duration',time='2026-11-20T10:17:20Z')
        resource=dict(type='global',labels={'project_id':'private-project'})
        stamp='2026-11-20T10:17:50Z'
        series=dict(resource=resource,metric=dict(type='custom/elapsed'),points=[
            dict(interval=dict(endTime=stamp),value=dict(doubleValue=3600))])
        (self.data/'monitor.json').write_text(json.dumps(dict(timeSeries=[series])))
        s=dict(asset='gateway',partition='p18',run='task76',version='v2')
        self.configure(d,[dict(s,source='git',path='repository',file='report.sql',commit=second,
                previous=first,repository_id='private-project',time='2026-11-20T10:17:00Z'),
            dict(s,source='sql_history',path='queries.sqlite',query_id='q1'),
            dict(source='logs',path='app.log'),dict(source='config',path='policy.ini'),
            dict(source='monitoring',path='monitor.json',asset='gateway',partition='p18',metric_id='latency',
                 resource=resource,metric_type='custom/elapsed',time=stamp,unit='ms',critical=True,limit=3000,comparison='max')])
        def tree():
            return {p:p.read_bytes() for p in self.data.rglob('*') if p.is_file()}
        original=tree()
        with create_server(0,journal=self.db,sources=self.manifest) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                url=f'http://127.0.0.1:{server.server_port}'
                def post(action,**fields):
                    req=Request(url+'/api/'+action,data=json.dumps(fields).encode(),
                                headers={'Content-Type':'application/json','Origin':url,'X-Drishti':'review'})
                    with urlopen(req,timeout=10) as rsp: return json.load(rsp)
                a=post('capture',budget=3)
                self.assertFalse(a['recommendation']['plans'])
                b=post('decision',id=a['package_id'],decision='RETURNED',reviewer='Reviewer A',reason='Increase budget')
                self.assertEqual(b['status'],'diagnosed',b['missing'])
                plan=b['recommendation']['plans'][0]
                self.assertEqual(plan['source_locations'][0]['inspection'],'changed')
                self.assertEqual({r['origin'] for r in b['evidence'].values() if 'origin' in r},
                                 {'config','logs','sql_history','git','monitoring'})
                c=post('decision',id=b['package_id'],decision='APPROVED',reviewer='Reviewer B',reason='Evidence reviewed')
                self.assertFalse(c['approval']['applied'])
                self.assertNotIn('private-project',offline(c))
                self.assertEqual(tree(),original)
            finally:
                server.shutdown()
                thread.join()

    def test_ambiguous_history(self):
        with closing(sqlite3.connect(self.data/'db')) as db,db:
            db.execute('CREATE TABLE query_history(query_id,finished_at,status,duration_seconds)')
            db.executemany("INSERT INTO query_history VALUES ('q',?,'ok',3)",[('2026-11-20T10:17:28Z',)]*2)
        source=self.configure(congestion(),[dict(source='sql_history',path='db',asset='a',run='r',partition='p',query_id='q')])
        with self.assertRaises(ValueError):
            source.collect()
