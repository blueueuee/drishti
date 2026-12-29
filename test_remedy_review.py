"""Independent shadow joins and verification probes. No generated advice is executed."""
from contextlib import closing
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import sqlite3
import unittest

from intake import write_snapshot
from pipeline import execute
from reviewer import package
from remediation import recommend, verify


def review(data):
    with TemporaryDirectory() as folder:
        write_snapshot(Path(folder), data)
        return package(folder)


def shadow(facts, lookup):
    """Only this test harness sees the private, row-level synthetic oracle."""
    with closing(sqlite3.connect(':memory:')) as db:
        db.execute('CREATE TABLE fact(row_id INTEGER, tier INTEGER)')
        db.execute('CREATE TABLE mapping(tier INTEGER, unit_cost INTEGER)')
        db.executemany('INSERT INTO fact VALUES (?, ?)', facts)
        db.executemany('INSERT INTO mapping VALUES (?, ?)', lookup)
        return db.execute('SELECT row_id, unit_cost FROM fact JOIN mapping USING(tier) '
                          'ORDER BY row_id, unit_cost').fetchall()


def observation(before, after):
    # The agent only receives measured counts and a publication event.
    scope=dict(asset='transform',partition='p32',run='t2')
    def timed(second):
        return dict(scope,time=f'2026-11-08T04:00:{second:02d}Z')
    return dict(signal=dict(asset='transform',partition='p32',kind='volume'),
                runs=[dict(timed(4),version='v1',status='failed')],
                manifests=[timed(5)], edges=[], logs=[], code=[],
                profiles=[dict(timed(2),field=f,value=v) for f,v in
                          [('join_rows',after),('input_rows',before),
                           ('rows_before',before),('rows_after',after)]],
                changes=[dict(timed(1),field=f,value=1) for f in ('unique_required','preserve_rows')],
                metrics=[dict(asset='transform',partition='p32',time=timed(6)['time'],
                              actual=0,expected=before,delay_minutes=0,sla_minutes=10,critical=False)],
                effects=[dict(timed(3),event='quarantine',lost_rows=before,delay_minutes=0,
                              field='join_rows' if after>before else 'rows_after')])


class ShadowReview(unittest.TestCase):
    def test_join_projection_and_rollback(self):
        correct=[(1,11),(2,22),(3,33)]
        for n in (7,23,62,111):
            facts=[(i,i%3+1) for i in range(n)]
            truth=[(i,tier*11) for i,tier in facts]
            for mapping,expected in [(correct+[(2,41)],'F3'),(correct[1:],'F3b')]:
                with self.subTest(size=n,rule=expected):
                    broken=shadow(facts,mapping)
                    d=review(observation(n,len(broken)))
                    plan,=d['recommendation']['plans']
                    self.assertEqual(plan['rule'],expected)
                    self.assertFalse(plan['applied'])
                    # Independent hypothetical mapping, never derived from plan text.
                    corrected=shadow(facts,correct)
                    self.assertEqual(corrected,truth)
                    q=plan['projection']
                    if expected=='F3':
                        self.assertEqual(q['projected_join_rows'],len(corrected))
                        self.assertEqual(q['excess_rows'],len(broken)-len(corrected))
                    else:
                        self.assertEqual(q['required_increase'],len(corrected)-len(broken))
                    self.assertEqual(shadow(facts,mapping),broken)
                    self.assertNotEqual(corrected,broken)

    def test_net_count_cannot_verify_correctness(self):
        facts=[(1,1),(2,1),(3,2),(4,3)]
        correct=[(1,11),(2,22),(3,33)]
        # Two extra matches and a missing match give only one net extra row.
        faulty=[(1,11),(1,99),(3,33)]
        output=shadow(facts,faulty)
        d=review(observation(len(facts),len(output)))
        plan,=d['recommendation']['plans']
        self.assertEqual(plan['projection']['excess_rows'],1)
        self.assertIn('net count',plan['projection']['rationale'])
        # Choosing an arbitrary record restores the count but produces wrong values.
        wrong=shadow(facts,[(1,99),(2,22),(3,33)])
        self.assertEqual(len(wrong),plan['projection']['projected_join_rows'])
        self.assertNotEqual(wrong,shadow(facts,correct))
        self.assertIn('values',plan['validation'][0])

    def test_omitted_conflicts_are_rejected_even_with_regenerated_advice(self):
        base=review(execute('fanout',size=37))
        for source,change in [('edges',dict(input_rows=11)),('runs',dict(status='ok')),
                              ('code',dict(revision='v77'))]:
            with self.subTest(source=source):
                d=deepcopy(base)
                trace=next(t for t in d['trace'] if t['tool']==source)
                original=next(row for row in d['evidence'].values() if row['source']==source
                              and row.get('src',row.get('asset'))=='transform')
                d['evidence']['E900']=dict(original,row=88,**change)
                trace['refs'].append('E900')
                with self.assertRaises(ValueError):
                    verify(d,recommend(d))

    def test_verifier_checks_both_control_orientations_and_corroboration(self):
        for scenario,control in [('fanout','unique_required'),('schema','required_columns'),
                                 ('nulls','allowed_nulls')]:
            with self.subTest(control=control):
                d=review(execute(scenario))
                plan,=d['recommendation']['plans']
                rows=[d['evidence'][ref] for ref in plan['refs']]
                policy=next(r for r in rows if r.get('field')==control)
                policy['time']=next(r['time'] for r in rows if r['source']=='effects')
                with self.assertRaisesRegex(ValueError,'control postdates measurement'):
                    verify(d,d['recommendation'])

    def test_wait_withheld_for_long_overdue_noncritical_delivery(self):
        data=observation(50,64)
        data['metrics'][0]['delay_minutes']=90
        d=review(data)
        self.assertEqual(d['severity'],'high')
        plan,=d['recommendation']['plans']
        delay=next(x for x in plan['strategies'] if x['kind']=='wait')
        self.assertFalse(delay['eligible'])


if __name__=='__main__':
    unittest.main()
