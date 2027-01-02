"""Independent plan checks, including non-parcel measurements and evidence edits."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from intake import write_snapshot
from pipeline import execute
from remediation import recommend, verify
from reviewer import package


def report(tables):
    with TemporaryDirectory() as folder:
        write_snapshot(Path(folder), tables)
        return package(folder)


def congestion():
    """A queue delay crosses its own limit and the exported latency objective."""
    asset = dict(asset='gateway', partition='p18')
    run = dict(**asset, run='task76')
    def stamp(second):
        return f'2026-11-20T10:17:{second:02d}Z'
    return dict(
        signal=dict(**asset, kind='latency', metric_id='latency'),
        metrics=[dict(**asset, time=stamp(50), critical=False, observed=3600,
                      limit=3000, comparison='max', metric_id='latency', unit='ms')],
        runs=[dict(**run, time=stamp(28), status='ok', version='v22')],
        manifests=[dict(**run, time=stamp(29))], edges=[],
        logs=[dict(**run, time=stamp(20), field='queue_seconds',value=3.2)],
        changes=[dict(**run, time=stamp(1), field='queue_limit',value=2)],
        profiles=[],
        effects=[dict(**run, time=stamp(22), event='metric', field='queue_seconds',
                      metric_id='latency', unit='ms', observed=3600)])


class PlanChecks(unittest.TestCase):
    def test_measured_vs_conditional_ranking(self):
        direct=report(execute('fanout', size=99))
        plan=direct['recommendation']['plans'][0]
        self.assertEqual(plan['strategies'][0]['kind'],'correct')
        self.assertEqual(plan['projection']['projected_join_rows'],99)
        self.assertEqual(plan['projection']['excess_rows'],25)
        legacy=package(Path(__file__).parent/'samples'/'12')
        conditional=legacy['recommendation']['plans'][0]
        self.assertEqual(conditional['strategies'][0]['kind'],'escalate')
        self.assertFalse(next(s for s in conditional['strategies'] if s['kind']=='correct')['eligible'])
        for d,p in [(direct,plan),(legacy,conditional)]:
            for i,s in enumerate(p['strategies'],1):
                self.assertEqual(s['rank'],i)
                self.assertFalse(s['applied'])
                self.assertTrue(s['refs'] and set(s['refs']) <= d['evidence'].keys())
            self.assertFalse(p['strategies'][-1]['eligible'])
            self.assertEqual(p['strategies'][-1]['kind'],'reject')

    def test_exposure_does_not_claim_unverified_impacts(self):
        payload=execute('fanout')
        edge=payload['edges'][-1]
        for source,consumer in [('transform','queue'),('report','queue'),('queue','cache'),('cache','queue')]:
            payload['edges'].append(dict(edge,src=source,dst=consumer))
        d=report(payload)
        radius=d['recommendation']['plans'][0]['blast_radius']
        self.assertEqual(radius['verified_path'],['report','transform'])
        self.assertEqual(radius['potential'],['cache','queue'])
        self.assertEqual(radius['potential_count'],2)
        self.assertTrue(set(radius['refs'])<=d['evidence'].keys())

    def test_legacy_elevation_fails_even_with_regenerated_plan(self):
        d=package(Path(__file__).parent/'samples'/'12')
        d['confidence']='high'
        revised=recommend(d)
        self.assertEqual(revised['disposition'],'Conditional proposal')
        with self.assertRaises(ValueError):
            verify(d,revised)

    def test_detected_target_is_bound_to_citation(self):
        d=report(execute('fanout'))
        d['detection'][0]['expected']+=1
        with self.assertRaises(ValueError):
            verify(d,recommend(d))

    def test_claim_relabelling_cannot_manufacture_a_reason(self):
        d=report(execute('fanout'))
        h=next(h for h in d['hypotheses'] if h['verdict']=='supported')
        h['mechanism']='Arbitrary asserted cause'
        with self.assertRaises(ValueError):
            recommend(d)

    def test_contradictory_excluded_selection_is_checked(self):
        d=report(congestion())
        event=next(t for t in d['trace'] if t['tool']=='manifests')
        original=d['evidence'][event['refs'][0]]
        d['evidence']['E999']=dict(original,run='t5',row=2)
        event['refs'].append('E999')
        with self.assertRaises(ValueError):
            verify(d,d['recommendation'])

    def test_conflicting_effect_between_partition_and_scoped_reads(self):
        d=report(congestion())
        sweep=next(t for t in d['trace'] if t['tool']=='effects' and 'run' not in t['filters'])
        d['evidence'][sweep['refs'][0]]['observed']=4100
        with self.assertRaises(ValueError):
            verify(d,d['recommendation'])

    def test_location_needs_a_complete_scoped_inspection(self):
        d=report(execute('fanout'))
        h=next(h for h in d['hypotheses'] if h['verdict']=='supported')
        code=next(d['evidence'][ref] for ref in h['refs'] if d['evidence'][ref]['source']=='code')
        code.update(repository_id='repo01',file_id='file07')
        self.assertEqual(recommend(d)['plans'][0]['source_locations'],[])
        code.update(inspection='read')
        p=recommend(d)['plans'][0]
        self.assertEqual(p['source_locations'],[dict(repository_id='repo01',file_id='file07',
                                                    revision=code['revision'],inspection='read')])
        self.assertTrue(any('Inspection alone' in a for a in p['assumptions']))
        code['version']='v99'
        with self.assertRaises(ValueError):
            recommend(d)

    def test_unexplained_delay_still_withholds_plan(self):
        from challenge import cases
        data=next(data for name,data,_,_ in cases() if name=='one-over-limit')
        d=report(data)
        self.assertEqual(d['unexplained_symptoms'],['freshness'])
        self.assertEqual(d['recommendation']['plans'],[])
        self.assertEqual(d['recommendation']['disposition'],'Investigate further')

    def test_faulty_generator_cannot_certify_itself(self):
        from unittest.mock import patch
        d=report(congestion())
        empty=deepcopy(d['recommendation'])
        empty['plans']=[]
        with patch('remediation.recommend',return_value=empty), self.assertRaises(ValueError):
            verify(d,empty)
        for change in (lambda p:p['strategies'][-1].update(eligible=True),
                       lambda p:p.update(projection=None), lambda p:p.update(run='another'),
                       lambda p:p['projection'].update(upper_bound=500),
                       lambda p:p['contract_gap'].update(direction='increase'),
                       lambda p:p['contract_gap'].update(unit='s'),
                       lambda p:p['strategies'][0].update(applied=True)):
            bad=deepcopy(d['recommendation'])
            change(bad['plans'][0])
            with patch('remediation.recommend',return_value=bad), self.assertRaises(ValueError):
                verify(d,bad)

    def test_independent_resource_and_quality_bounds(self):
        from test_independent import scenario, run_case
        for domain,observations,capacity in [
                ('F1',[32,28,37],40), ('F6',[800,900,700],2048),
                ('F8',[None]*7+[4,9],2)]:
            data=scenario(domain)
            p=run_case(data)['recommendation']['plans'][0]
            measured=observations.count(None) if domain=='F8' else sum(observations)
            reduction=p['projection']['required_reduction']
            self.assertEqual(measured-reduction,capacity)
            self.assertGreater(measured-(reduction-1),capacity)
            self.assertFalse(p['applied'])

    def test_projection_and_options_are_verified(self):
        d=report(execute('fanout',size=113))
        for mutate in (lambda p:p['projection'].update(excess_rows=0),
                       lambda p:p['strategies'][0].update(applied=True),
                       lambda p:p['blast_radius'].update(potential_count=7)):
            proposed=deepcopy(d['recommendation'])
            mutate(proposed['plans'][0])
            with self.assertRaises(ValueError):
                verify(d,proposed)

    def test_numeric_goal_has_units_without_inferred_row_count(self):
        d=report(congestion())
        self.assertEqual(d['status'],'diagnosed')
        p=d['recommendation']['plans'][0]
        self.assertEqual(p['rule'],'F1b')
        self.assertEqual(p['contract_gap']['unit'],'ms')
        self.assertEqual(p['contract_gap']['gap'],600)
        self.assertIn('3000 ms',p['validation'][-1])
        self.assertNotIn('rows',p['validation'][-1])
        self.assertEqual(p['strategies'][1]['kind'],'wait')

    def test_mismatched_effects_withhold_proposals(self):
        for change in (dict(unit='s'),dict(observed=4000),dict(metric_id='throughput'),
                       dict(time='2026-11-20T10:17:15Z')):
            with self.subTest(change=change):
                batch=congestion()
                batch['effects'][0].update(change)
                d=report(batch)
                self.assertEqual(d['status'],'inconclusive')
                self.assertFalse(d['recommendation']['plans'])

    def test_numeric_clearance_and_field_mismatch(self):
        batch=congestion()
        batch['metrics'][0]['observed']=3000
        d=report(batch)
        self.assertEqual(d['recommendation']['disposition'],'No change')
        d['signal']['metric_id']='errors'
        with self.assertRaises(ValueError):
            verify(d,d['recommendation'])
        batch['signal']['metric_id']='errors'
        self.assertEqual(report(batch)['status'],'inconclusive')


if __name__=='__main__':
    unittest.main()
