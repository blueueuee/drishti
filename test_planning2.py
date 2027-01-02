"""Tests use a local fake response. Passing does not imply LLM quality."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from advisor import PlanningSession, MAX_RESPONSE
from drishti import RULES, LOCATION
from intake import write_snapshot
from pipeline import execute
from planner import schedule, COST
from reviewer import package


def response(source, rule, **kwargs):
    payload = dict(source=source, rules=[rule], **kwargs)
    return json.dumps(dict(response=json.dumps(payload), prompt_eval_count=6, eval_count=4))


class PlanningTest(unittest.TestCase):
    def plan(self, responses, budget=12, name='local:1', deadline=float('inf'), verified=True):
        row = dict(run='privateRun', asset='privateAsset', partition='privatePart',
                   time='2026-12-21T08:42:00Z', status='failed', ref='E1')
        trace = []

        def read(source, reason, **scope):
            if len(trace) >= budget:
                return []
            refs = []
            trace.append(dict(tool=source, reason=reason, filters=scope, refs=refs))
            rows = []
            fields = {'profiles': {'join_rows': 108, 'input_rows': 101},
                      'changes': {'unique_required': 1}, 'logs': {'unmapped': None}}
            for key, value in fields[source].items():
                ref = 'E' + str(sum(len(t['refs']) for t in trace) + 2)
                refs.append(ref)
                rows.append(dict(field=key, value=value, time='2026-12-21T08:41:00Z', ref=ref))
            return rows

        with patch('advisor.http.client.HTTPConnection') as connection:
            conn = connection.return_value
            reply = conn.getresponse.return_value
            reply.status = 200
            reply.read.side_effect = responses
            result = schedule([('privateAsset', [row], [], {'privateRun'}, verified)],
                              read, trace, RULES, LOCATION, COST, 'adaptive', model=name,
                              notes=['Join present. privateNote'], kind='privateKind',
                              symptoms={'volume', 'privateMetric'}, budget=budget, deadline=deadline)
            for call in conn.request.call_args_list:
                payload = json.loads(call.args[2])
                self.assertNotIn('private', payload['prompt'])
                self.assertIs(payload['think'], False)
                self.assertNotIn('private', json.dumps(payload['format']))
                for alternative in payload['format']['anyOf']:
                    props = alternative['properties']
                    self.assertEqual(len(props['source']['enum']), 1)
                    self.assertEqual(props['rules']['maxItems'], 1)
                self.assertEqual(call.args[:2], ('POST', '/api/generate'))
            for call in connection.call_args_list:
                self.assertEqual(call.args, ('127.0.0.1', 11434))
                self.assertLessEqual(call.kwargs['timeout'], 8)
            self.assertEqual(result['calls'], conn.request.call_count)
        return trace, result

    def test_model_load_is_separate_and_bounded(self):
        from advisor import warm_model
        with patch('advisor.http.client.HTTPConnection') as connection:
            self.assertFalse(warm_model('remote:cloud'))
            connection.assert_not_called()
            conn = connection.return_value
            reply = conn.getresponse.return_value
            reply.status = 200
            reply.read.side_effect = [b'{"done":true,"done_reason":"load"}',
                                      b'{"done":false}', b'junk', TimeoutError()]
            self.assertTrue(warm_model('qwen3:4b'))
            self.assertEqual(connection.call_args.args, ('127.0.0.1', 11434))
            self.assertEqual(connection.call_args.kwargs['timeout'], 45)
            self.assertEqual(json.loads(conn.request.call_args.args[2]),
                             dict(model='qwen3:4b', prompt='', stream=False, keep_alive='10m'))
            for _ in range(3):
                self.assertFalse(warm_model('qwen3:4b'))
            reply.status = 503
            self.assertFalse(warm_model('qwen3:4b'))
            self.assertEqual(conn.close.call_count, 5)

    def test_truncation_cannot_select_even_if_json_parses(self):
        for extra in [{'done':False}, {'done_reason':'length'}]:
            raw = json.loads(response('profiles','F3'))
            trace, plan = self.plan([json.dumps({**raw, **extra})])
            self.assertEqual(trace[0]['tool'], 'logs')
            self.assertEqual(plan['rounds'][0]['failure'], 'incomplete generation')
            self.assertEqual(plan['tokens'], 10)

    def test_extra_choices_are_rejected_even_if_server_ignores_schema(self):
        raw = json.loads(response('profiles','F3'))
        raw['response'] = json.dumps(dict(source='profiles', rules=['F3','F8']))
        trace, plan = self.plan([json.dumps(raw)])
        self.assertEqual(trace[0]['tool'], 'logs')
        self.assertEqual(plan['rounds'][0]['failure'], 'invalid source or rule')

    def test_effect_candidates_use_selected_scope_only(self):
        from test_recommend2 import congestion
        data = congestion()
        for change in (dict(run='privateRun'),dict(partition='other'),
                       dict(time='2026-11-20T10:17:35Z')):
            data['effects'].append({**data['effects'][0], **change, 'field':'duplicates'})
        with tempfile.TemporaryDirectory() as tmp, patch('advisor.http.client.HTTPConnection') as connection:
            write_snapshot(Path(tmp), data)
            reply = connection.return_value.getresponse.return_value
            reply.status = 200
            reply.read.side_effect = [response('logs','F1b'), response('changes','F1b')]
            d = package(tmp, model='test:1')
            first = d['planning']['rounds'][0]
            self.assertIn('"effect_candidates": [["logs", "F1b"]]', first['prompt'])
            self.assertNotIn('privateRun', first['prompt'])
            self.assertNotIn('3600', first['prompt'])
            self.assertEqual(len(first['hint_refs']), 1)
            self.assertEqual(d['evidence'][first['hint_refs'][0]]['field'], 'queue_seconds')

    def test_select_then_revise(self):
        trace, plan = self.plan([response('profiles', 'F3'), response('changes', 'F3')])
        self.assertEqual([t['tool'] for t in trace], ['profiles', 'changes', 'logs'])
        self.assertEqual((plan['calls'], plan['tokens']), (2, 20))
        self.assertEqual(plan['rounds'][0]['default_source'], 'logs')
        self.assertIn('"join_rows": "single"', plan['rounds'][1]['prompt'])
        self.assertNotIn('108', plan['rounds'][1]['prompt'])
        self.assertEqual(trace[1]['model_hypotheses'], ['F3'])
        self.assertEqual(plan['rounds'][1]['refs'], trace[1]['refs'])

    def test_offline_abstain_or_reject_invalid_selection(self):
        baseline = self.plan([], name=None)[0]
        self.assertEqual(baseline[0]['tool'], 'logs')
        for invalid in [TimeoutError(), 'null', '[]', 'x' * (MAX_RESPONSE + 1),
                        response('invalid', 'F3'), response('profiles', 'F7'),
                        response(['profiles'], 'F3'), response('profiles', 'F3', apply=True),
                        response('logs', 'untrusted-name'), response('logs', ['F7']),
                        '{"response":"{}","response":"{}"}']:
            with self.subTest(invalid=type(invalid).__name__):
                trace, plan = self.plan([invalid])
                self.assertEqual(trace, baseline)
                self.assertEqual(plan['calls'], 1)
                self.assertIn('fallback', plan['mode'])
                self.assertNotIn('untrusted-name', json.dumps(plan))

    def test_unfamiliar_observation(self):
        trace, plan = self.plan([response('logs', 'unclassified'), response('profiles', 'F3')])
        self.assertEqual(trace[0]['model_hypotheses'], ['unclassified'])
        self.assertIn('"unfamiliar_observation": true', plan['rounds'][1]['prompt'])

    def test_no_read_or_model_after_budget(self):
        for args in [dict(budget=0), dict(deadline=0), dict(verified=False), dict(name='bad tag')]:
            self.assertEqual(self.plan([], **args)[1]['calls'], 0)
        trace, plan = self.plan([response('profiles', 'F3')], budget=1)
        self.assertEqual((len(trace), plan['calls']), (1, 1))

    def test_package_and_evidence_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = execute('fanout', size=113)
            write_snapshot(Path(tmp), data)
            baseline = package(tmp)
            with patch('advisor.http.client.HTTPConnection') as connection:
                reply = connection.return_value.getresponse.return_value
                reply.status = 200
                reply.read.side_effect = [response('profiles', 'F3'), response('changes', 'F3')]
                d = package(tmp, model='test:1')
                self.assertEqual(d['classes'], baseline['classes'])
                self.assertEqual(d['usage']['local_model_calls'], 2)
                self.assertEqual(d['usage']['tokens'], 20)
                self.assertEqual(d['advisor']['suggestions'][0]['checks'][0]['verdict'], 'supported')
                self.assertFalse(d['approval']['applied'])
                (Path(tmp) / 'effects.json').write_text('[]')
                reply.read.side_effect = [response('profiles', 'F3'), response('changes', 'F3')]
                d = package(tmp, model='test:1')
                self.assertEqual(d['recommendation']['plans'], [])
                self.assertEqual(d['advisor']['suggestions'][0]['checks'][0]['verdict'], 'unresolved')

    def test_protected_tag_and_model_response(self):
        for name in ('../../models/name', 'vendor/llm:cloud', 'test-cloud', 'api_key_secret',
                     'https://example.org', 'me@domain.org', 'abcdefghij' * 10):
            self.assertEqual(self.plan([], name=name)[1]['calls'], 0)
        _, result = self.plan([TimeoutError()], name='PrivateModel:6b')
        self.assertNotIn('PrivateModel', json.dumps(result))
        self.assertTrue(result['model_alias'].startswith('anon_'))
        self.assertIsNone(result['tokens'])

    def test_generated_leads_use_real_references(self):
        trace, plan = self.plan([response('logs', 'unclassified'),
                                 response('changes', 'unclassified')])
        follow_up = plan['open_questions'][1]
        self.assertEqual(follow_up['source'], 'changes')
        self.assertEqual(follow_up['trigger_refs'], trace[0]['refs'])
        self.assertEqual(follow_up['refs'], trace[1]['refs'])
        self.assertEqual(follow_up['status'], 'Unverified lead')
        self.assertNotIn('private', json.dumps(plan))

    def test_unknown_metric_lead_without_model(self):
        from metric_contract import KINDS
        for kind in KINDS:
            session = PlanningSession(None, [], {'metric'}, kind, float('inf'))
            session.question({'ref': 'E3'}, 'logs', ['E5'], [], False)
            lead = session.result['open_questions'][0]
            self.assertIn(kind, lead['question'])
            self.assertEqual(lead['selected_by'], 'symbolic planner')
            self.assertEqual(session.result['calls'], 0)

    def test_bad_revision_preserves_valid_first_read(self):
        trace, plan = self.plan([response('profiles', 'F3'), response('logs', 'F1')])
        # The second response would displace a source able to decide F3.
        self.assertEqual([e['tool'] for e in trace[:2]], ['profiles', 'changes'])
        self.assertNotIn('model_hypotheses', trace[1])
        self.assertIn('fallback', plan['mode'])
        self.assertEqual(plan['tokens'], 20)

    def test_novel_observation_cannot_become_verified_by_model(self):
        scope = dict(asset='privateJob', partition='batch82', run='job81')
        alert = dict(asset=scope['asset'], partition=scope['partition'])
        def stamp(sec):
            return f'2026-11-03T09:41:{sec:02d}Z'
        # No rule interprets this unknown measurement. A matching symptom
        # cannot, by itself, authorize a specific response.
        samples = dict(
            signal=dict(**alert, kind='metric', metric_id='privateIndicator'),
            metrics=[dict(**alert, time=stamp(22), critical=True, observed=5,
                          limit=3, comparison='max', metric_id='privateIndicator', unit='score')],
            runs=[dict(**scope, time=stamp(20), status='failed', version='v1')],
            manifests=[dict(**scope, time=stamp(21))], edges=[],
            logs=[dict(**scope, time=stamp(11), field='unrecognized', value=11)],
            changes=[], profiles=[], effects=[])
        with tempfile.TemporaryDirectory() as tmp, patch('advisor.http.client.HTTPConnection') as conn:
            write_snapshot(Path(tmp), samples)
            reply = conn.return_value.getresponse.return_value
            reply.status = 200
            reply.read.side_effect = [response('logs', 'F7'), response('changes', 'unclassified')]
            d = package(tmp, model='test:1')
            self.assertEqual(d['usage']['local_model_calls'], 2)
            self.assertEqual(d['status'], 'inconclusive')
            self.assertEqual(d['recommendation']['plans'], [])
            self.assertFalse(d['approval']['applied'])
            self.assertEqual(d['advisor']['suggestions'][0]['status'], 'Unverified')
            q = d['advisor']['open_questions'][0]
            self.assertIn('metric alert', q['question'])
            self.assertEqual(q['selected_by'], 'local model')
            self.assertTrue(q['trigger_refs'] and all(r in d['evidence'] for r in q['trigger_refs']))
            self.assertNotIn('private', str(conn.return_value.request.call_args_list))

    def test_no_model_when_no_planning_scope(self):
        for scenario, budget in [('healthy', 50), ('fanout', 3)]:
            with tempfile.TemporaryDirectory() as tmp, patch('advisor.http.client.HTTPConnection') as conn:
                write_snapshot(Path(tmp), execute(scenario))
                d = package(tmp, budget, model='test:1')
                conn.assert_not_called()
                self.assertEqual(d['usage']['local_model_calls'], 0)
                self.assertEqual(d['usage']['tokens'], 0)

    def test_unavailable_model_falls_back_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_snapshot(Path(tmp), execute('fanout', size=107))
            baseline = package(tmp)
            with patch('advisor.http.client.HTTPConnection') as connection:
                connection.return_value.request.side_effect = TimeoutError()
                d = package(tmp, model='test:1')
                self.assertEqual(d['recommendation'], baseline['recommendation'])
                self.assertEqual(d['trace'], baseline['trace'])
                self.assertEqual(d['usage']['local_model_calls'], 1)
                self.assertIsNone(d['usage']['tokens'])
                self.assertIn('fallback', d['advisor']['mode'])
