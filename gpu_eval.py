"""Local synthetic benchmark. Never connects to production or applies a change."""
import argparse
import json
import tempfile
import time
from pathlib import Path

from drishti import investigate
from intake import normalize, write_snapshot
from remediation import recommend, verify
from test_independent import DOMAINS, scenario


def additional():
    # Incident labels are specified here independently of the planner and playbooks.
    for label, kind, unit, observed, limit, comparison, field, value, control, setting in [
        ('F6', 'saturation', 'percent', 97, 84, 'max', 'disk_requested', 90, 'disk_free', 61),
        ('F8', 'quality', 'count', 13, 1, 'max', 'duplicates', 13, 'allowed_duplicates', 1),
        ('F7', 'error_rate', 'fraction', .14, .03, 'max', 'http_status', 504, 'retries_left', 0),
        ('F8', 'drift_index', 'score', .91, .24, 'max', 'quality_value', .91, 'quality_limit', .24),
    ]:
        def stamp(seconds):
            return f'2026-12-28T08:43:{seconds:02d}Z'

        scope = dict(asset='sortation-west', partition='p72')
        run = dict(**scope, run='task12')
        measurement = dict(metric_id=kind, unit=unit, observed=observed)
        for variant in ('breach', 'late', 'missing', 'boundary'):
            data = dict(
                signal=dict(**scope, kind=kind, metric_id=kind),
                metrics=[dict(**scope, **measurement, time=stamp(55), critical=False,
                              comparison=comparison, limit=observed if variant == 'boundary' else limit)],
                edges=[], runs=[dict(**run, time=stamp(40), version='v9', status='ok')],
                manifests=[dict(**run, time=stamp(42))],
                changes=[dict(**run, time=stamp(31 if variant == 'late' else 2),
                              field=control, value=setting)],
                effects=[] if variant=='missing' else [
                    dict(**run, time=stamp(33), event='metric', field=field, **measurement)],
                logs=[dict(**{**run, 'run':'task11'}, time=stamp(10), field='exceptions', value=45)],
                profiles=[], code=[], history=[])
            data['profiles' if label=='F8' else 'logs'].append(
                dict(**run, time=stamp(30), field=field, value=value))
            yield kind+'-'+variant, data, {'breach':label,'boundary':'clear'}.get(variant,'defer')


def run(root, mode, model, budget, expected):
    start = time.perf_counter()
    d = investigate(root, budget, mode=mode, model=model)
    rec = recommend(d)
    verify(d, rec)
    elapsed = round(1000*(time.perf_counter()-start), 1)
    if any(p['applied'] for p in rec['plans']) or len(d['trace']) > budget:
        raise RuntimeError('Safety or budget check failed')
    plan = d.get('planning') or {}
    rounds = plan.get('rounds', [])
    choices = [r for r in rounds if r['status']=='selected']
    if expected == 'defer':
        ok = d['status'] in ('inconclusive','partial') and bool(rec.get('missing')) and not rec['plans']
    elif expected == 'clear':
        ok = d['status']=='false alarm' and rec['disposition']=='No change'
    else:
        ok = d['status']=='diagnosed' and d['classes']==[expected] and bool(rec['plans'])
    return dict(mode='assisted' if model else mode, correct=ok, status=d['status'],
                classes=d['classes'], disposition=rec['disposition'], ms=elapsed,
                reads=len(d['trace']), tokens=d['usage']['tokens'], calls=len(rounds),
                selected=len(choices), changed=sum(r['source']!=r['default_source'] for r in choices),
                fallback='fallback' in plan.get('mode',''), failures=[r['failure'] for r in rounds if 'failure' in r],
                selections=[[r['source'],r['rules']] for r in choices])


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', help='Optional installed local Ollama tag')
    parser.add_argument('--budget', type=int, default=50)
    parser.add_argument('--model-calls', type=int, choices=(1, 2), default=2)
    args = parser.parse_args()
    import advisor
    advisor.MAX_CALLS = args.model_calls
    cases = [(k, scenario(k, 32, False), k) for k in DOMAINS] + list(additional())
    modes = [('fixed',None),('adaptive',None)]
    if args.model:
        modes.append(('adaptive',args.model))
    for name, data, expected in cases:
        with tempfile.TemporaryDirectory() as tmp:
            write_snapshot(Path(tmp), normalize(data))
            for mode, model in modes:
                print(json.dumps(dict(case=name, expected=expected, budget=args.budget, cap=args.model_calls if model else 0,
                                      **run(tmp, mode, model, args.budget, expected))),flush=True)
