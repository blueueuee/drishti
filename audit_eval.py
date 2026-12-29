"""Paired offline evaluation. No scenario labels or answer keys enter the reader.

All budgets are per incident, in uncached telemetry calls. Timings include the
engine's trace accounting, exclude setup, and are descriptive only. The authored
probes are regression checks, not production data or an estimate of field accuracy.
"""
import argparse
import json
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from drishti import investigate
from privacy import mask_identifier

POLICIES = ('adaptive', 'fixed', 'latest', 'single', 'eager')
ABSTAIN = 'inconclusive'
HEALTHY = 'false alarm'
FOUND = 'diagnosed'


def probes():
    """Synthetic, single-stage controls independent of the fixture generator."""
    base = dict(asset='invoice_materialization', partition='batch-603')
    scope = dict(base, run='attempt-4')
    def stamp(minute):
        return f'2026-12-21T16:{minute:02d}:00Z'
    def measure(field, value, minute):
        return dict(scope, field=field, value=value, time=stamp(minute))
    data = dict(
        signal=dict(base, kind='volume', alerts=['volume-A']),
        metrics=[dict(base, time=stamp(50), actual=0, expected=72, critical=True,
                      sla_minutes=7, delay_minutes=3)],
        runs=[dict(scope, time=stamp(45), status='failed', version='r32')],
        manifests=[dict(scope, time=stamp(46))], edges=[], history=[], code=[],
        profiles=[measure('nulls', 3, 41)], logs=[],
        changes=[measure('allowed_nulls', 1, 5)],
        effects=[dict(scope, time=stamp(42), event='quarantine', field='nulls',
                      lost_rows=72, delay_minutes=0)])
    def claim(rule):
        return frozenset([(rule, base['asset'], scope['run'])])
    empty = frozenset()
    yield 'observed-quarantine', deepcopy(data), FOUND, claim('F8')
    for label, change in (
        ('no-effects', lambda d: d['effects'].clear()),
        ('effect-from-old-run', lambda d: d['effects'][0].update(run='attempt-3')),
        ('effect-before-observation', lambda d: d['effects'][0].update(time=stamp(33))),
        ('different-mechanism', lambda d: d['effects'][0].update(field='duplicates')),
        ('healthy-contract', lambda d: d['changes'][0].update(value=3)),
        ('missing-contract', lambda d: d['changes'].clear()),
        ('conflicting-contract', lambda d: d['changes'].append(measure('allowed_nulls', 5, 5))),
        ('manifest-mismatch', lambda d: d['manifests'][0].update(run='attempt-3')),
        ('missing-manifest', lambda d: d['manifests'].clear()),
        ('unmapped-observation', lambda d: d['profiles'][0].update(field='late_files')),
    ):
        d = deepcopy(data)
        change(d)
        yield label, d, ABSTAIN, empty
    d = deepcopy(data)
    d['metrics'][0].update(actual=72)
    d['runs'][0].update(status='ok')
    d['profiles'].clear()
    d['effects'].clear()
    yield 'volume-healthy', deepcopy(d), HEALTHY, empty
    d['signal'].update(kind='unknown')
    yield 'unknown-signal', d, ABSTAIN, empty

    d = deepcopy(data)
    d['signal'].update(kind='freshness')
    d['metrics'][0].update(actual=72, delay_minutes=19)
    yield 'quarantine-does-not-explain-delay', deepcopy(d), ABSTAIN, empty
    d['profiles'].clear()
    d['logs'] = [measure('duration', 1200, 40)]
    d['changes'] = [measure('timeout', 600, 5)]
    d['effects'][0].update(event='delay', field='duration', lost_rows=0, delay_minutes=19)
    yield 'recorded-timeout-delay', deepcopy(d), FOUND, claim('F1')
    d['effects'][0].update(delay_minutes=1)
    yield 'too-short-to-explain-delay', d, ABSTAIN, empty

    d = deepcopy(data)
    d['profiles'].clear()
    d['logs'] = [measure('denied', 1, 40)]
    d['changes'] = [measure('expired', 1, 6), measure('policy_denied', 1, 7)]
    d['effects'][0].update(event='blocked', field='denied')
    yield 'two-explanations-one-denial', d, ABSTAIN, empty

    # Independent two-stage delay with intact volume and a recorded transfer deadline.
    d=deepcopy(data)
    d['signal'].update(asset='ledger',kind='freshness')
    d['profiles']=[]
    d['logs']=[measure('duration',1200,40)]
    d['changes']=[measure('timeout',600,5)]
    d['effects'][0].update(field='duration',event='delay',delay_minutes=15,lost_rows=0)
    d['metrics'][0].update(actual=72,delay_minutes=19,time=stamp(47))
    d['metrics'].append(dict(d['metrics'][0],asset='ledger',time=stamp(55)))
    d['runs'].append(dict(scope,asset='ledger',run='final',status='ok',time=stamp(51),version='v1'))
    d['manifests'].append(dict(scope,asset='ledger',run='final',time=stamp(52)))
    d['edges']=[dict(src=scope['asset'],src_run=scope['run'],dst='ledger',dst_run='final',
                      consumed_at=stamp(49),due_at=stamp(34),input_rows=72,expected_rows=72)]
    yield 'late-full-transfer',deepcopy(d),FOUND,claim('F1')
    d['edges'][0]['due_at']=stamp(48)
    yield 'insufficient-transfer-delay',deepcopy(d),ABSTAIN,empty
    d['edges'][0].update(due_at=stamp(30),consumed_at=stamp(46))
    d['effects'][0].update(time=stamp(47))
    yield 'effect-after-consumption',d,ABSTAIN,empty


def check(expected_status, expected, report):
    """Score exact claims, not just families. A wrong run counts as FP and FN."""
    # Keep the original run/asset oracle and compare it in the report namespace.
    expected = {(rule, mask_identifier(asset), mask_identifier(run))
                for rule, asset, run in expected}
    evidence = report['evidence']
    observed = set()
    ungrounded = set()
    for h in report['hypotheses']:
        if h['verdict'] != 'supported':
            continue
        key = (h['rule'], h['asset'], h['run'])
        observed.add(key)
        refs = h['refs']
        sources = {evidence[k]['source'] for k in refs if k in evidence
                   and all(evidence[k].get(f) == h.get(f) for f in ('asset', 'run', 'partition'))}
        if (not set(refs) <= evidence.keys() or not {'runs','manifests','effects'} <= sources
                or not sources.intersection({'logs','profiles'})):
            ungrounded.add(key)
    # Multiple reasons may apply to one claim. Count each unsupported claim once.
    unsupported = (observed - expected) | ungrounded
    return dict(
        exact=int(observed == expected and report['status'] == expected_status),
        grounded_exact=int(observed == expected and report['status'] == expected_status and not unsupported),
        unsupported=len(unsupported), ungrounded=len(ungrounded),
        correct=len(observed & expected), claims=len(observed), required=len(expected),
        localizable=int(bool(expected)),
        localized=int(bool(expected) and {x[1:] for x in observed} == {x[1:] for x in expected}),
        must_abstain=int(expected_status == ABSTAIN),
        abstained=int(expected_status == ABSTAIN and report['status'] == ABSTAIN and not observed),
        healthy=int(expected_status == HEALTHY),
        cleared=int(expected_status == HEALTHY and report['status'] == HEALTHY and not observed),
        false_clearance=int(expected_status != HEALTHY and report['status'] == HEALTHY),
        high_confidence_errors=int((bool(unsupported) or observed!=expected or report['status']!=expected_status)
                                   and report['confidence']=='high'),
        reads=report['usage']['tool_calls'],
        bytes_read=report['usage'].get('bytes_read',0),
        records_returned=report['usage'].get('records_returned',0),
        wall_ms=report['usage']['elapsed_ms'], cpu_ms=report['usage']['cpu_ms'],
        peak_python_bytes=report['usage']['peak_python_bytes'],
        tokens=report['usage']['tokens'], model_calls=report['usage']['model_invocations'],
        external_calls=report['usage']['external_calls'])


def summarize(rows):
    out = {k: sum(r[k] for r in rows) for k in rows[0]}
    out['peak_python_bytes'] = max(r['peak_python_bytes'] for r in rows)
    out['cases'] = len(rows)
    for metric, numerator, denominator in [
        ('precision','correct','claims'), ('recall','correct','required'),
        ('localization_rate','localized','localizable'),
        ('appropriate_abstention','abstained','must_abstain'),
        ('healthy_clearance','cleared','healthy')]:
        out[metric] = out[numerator]/out[denominator] if out[denominator] else None
    return out


def compare(suite, budgets=(12,50), policies=POLICIES):
    """Run all policies against the same materialized inputs, rotating first policy."""
    suite = tuple(suite)
    if not suite:
        raise ValueError("At least one case is required")
    suite=list(suite)
    with TemporaryDirectory() as tmp:
        for budget in budgets:
            rows = {p: [] for p in policies}
            errors = {p: [] for p in policies}
            for i, (name, snapshot, status, expected) in enumerate(suite):
                path = Path(tmp) / str(i)
                path.mkdir(exist_ok=True)
                payloads = {path/(k+'.json'): json.dumps(v, sort_keys=True).encode() for k,v in snapshot.items()}
                for f, raw in payloads.items():
                    f.write_bytes(raw)
                offset = i % len(policies)
                for mode in policies[offset:]+policies[:offset]:
                    report = investigate(path, budget, mode)
                    row = check(status, expected, report)
                    if row['reads'] > budget or set(path.iterdir()) != payloads.keys() or any(
                            f.read_bytes() != raw for f,raw in payloads.items()):
                        raise AssertionError('Read budget or immutable snapshot violated')
                    rows[mode].append(row)
                    if not row['exact'] or row['unsupported']:
                        errors[mode].append(name)
            for mode in policies:
                yield dict(policy=mode, budget=budget, failures=errors[mode], **summarize(rows[mode]))


def sqlite_trials():
    from pipeline import execute
    for name, key in {
        'healthy': None, 'recovered': None,
        'schema': ('F2','ingest','i1'), 'nulls': ('F8','ingest','i1'),
        'duplicate': ('F8b','ingest','i1'), 'fanout': ('F3','transform','t1'),
        'dropped': ('F3b','transform','t1'), 'retry_failure': ('F3','transform','t2')
    }.items():
        yield name, execute(name), FOUND if key else HEALTHY, frozenset([key] if key else [])


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--json', action='store_true', help='Print full counts and resource measurements')
    args = cli.parse_args()
    for label, suite in [('SQLite',sqlite_trials),('probes',probes)]:
        for row in compare(list(suite())):
            if args.json:
                print(json.dumps(dict(suite=label, **row)))
            else:
                print(label, row['budget'],row['policy'], 'exact',row['exact'],'/',row['cases'],
                      'unsupported',row['unsupported'], 'reads',row['reads'],row['failures'])
