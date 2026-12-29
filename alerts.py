"""Correlate immutable snapshots of the same monitored environment.

    python alerts.py snapshots/first snapshots/retry snapshots/next --recovery-minutes 15

Each directory receives an independent read budget. The output is JSON on
stdout. Member indices are zero-based positions in reports and the input list.
Evidence references are scoped to their report. Supply stable pseudonymous
asset, partition and run identifiers within one environment. A repeated ID
only counts as a duplicate in the same observation with the same result.
Reports stay available even when notifications repeat.

A recovery is an observed return to contract, never proof of a repair.
The transient window measures the gap between observations, not outage
duration. Only comparable typed signals can establish recovery.
"""
import argparse
from collections import defaultdict
from datetime import datetime
import json

from drishti import investigate
from metric_contract import KINDS, matches, DELIVERY

TYPED = {'volume', 'freshness', 'volume_or_freshness'}


def observation(report):
    signal = report['signal']
    metrics = report['detection']
    if len(metrics) != 1 or signal.get('kind') not in TYPED.union(KINDS):
        return None
    metric = metrics[0]
    scope = (signal['asset'], signal['partition'], signal['kind'])
    if signal['kind'] in KINDS:
        if not matches(signal,metric):
            return None
        return (scope+(metric['metric_id'],),metric['time'],
                (metric['unit'],metric['comparison'],metric['limit']), (metric['observed'],))
    if not DELIVERY <= metric.keys():
        return None
    policy = (metric['expected'], metric['sla_minutes'])
    readings = (metric['actual'], metric['delay_minutes'])
    return scope, metric['time'], policy, readings


def binding(report, hypothesis):
    """Resolve the exact execution through the hypothesis's own references."""
    rows = [report['evidence'][ref] for ref in hypothesis['refs']]
    runs = [r for r in rows if r['source'] == 'runs' and all(
        r[k] == hypothesis[k] for k in ('asset', 'partition', 'run'))]
    if len(runs) != 1:
        return None
    run = runs[0]
    return tuple(run[k] for k in ('asset', 'partition', 'run', 'time', 'version')) + (hypothesis['rule'],)


def correlate(reports, recovery_minutes=15):
    if type(recovery_minutes) != int or recovery_minutes < 0:
        raise ValueError('Use a nonnegative recovery window')
    windows = defaultdict(lambda: defaultdict(list))
    observations = [observation(r) for r in reports]
    for i, obs in enumerate(observations):
        if obs:
            windows[obs[0]][obs[1]].append(i)

    # Divergent verified explanations at the same observation also block merging.
    explanations = []
    for report in reports:
        candidates = [binding(report, h) for h in report['hypotheses']
                      if h['verdict'] == 'supported']
        if (report['status'] == 'diagnosed' and report['mode'] == 'adaptive'
                and candidates and all(candidates)):
            explanations.append(tuple(sorted(set(candidates))))
        else:
            explanations.append(())
    conflicts = set()
    changes = []
    for timeline in windows.values():
        previous = None
        for time, members in sorted(timeline.items()):
            signatures = {(observations[i][2:], reports[i]['incident'],
                           reports[i]['status'] == 'false alarm') for i in members}
            verified = {explanations[i] for i in members if explanations[i]}
            if len(signatures) != 1 or len(verified) > 1:
                conflicts.update(members)
                previous = None
                continue
            index = members[0]
            policy = observations[index][2]
            if previous and previous[0] != policy:
                previous = None
            if reports[index]['incident'] is True:
                if previous is None:
                    previous = (policy, time, [])
                previous[2].extend(members)
            elif reports[index]['status'] == 'false alarm' and previous:
                gap = datetime.fromisoformat(time.replace('Z', '+00:00')) - datetime.fromisoformat(
                    previous[1].replace('Z', '+00:00'))
                changes.append(dict(
                    breaches=previous[2], healthy=members,
                    elapsed_seconds=int(gap.total_seconds()),
                    state='transient breach' if gap.total_seconds() <= recovery_minutes * 60 else 'recovered',
                    evidence=[dict(report=i, ref=reports[i]['detection'][0]['ref'])
                              for i in previous[2] + members]))
                previous = None
            else:
                previous = None

    groups = {}
    seen = {}
    duplicates = []
    for i, report in enumerate(reports):
        obs = observations[i]
        hypotheses = [h for h in report['hypotheses'] if h['verdict'] == 'supported']
        # Exact sets prevent one compound incident bridging unrelated causes.
        identity = explanations[i] if obs and i not in conflicts else ()
        ids = report['signal']['alerts']
        scope = (obs, report['status'], identity)
        repeat_of = set()
        for alert in ids:
            key = (scope if obs and i not in conflicts else i, alert)
            if key in seen:
                repeat_of.add(seen[key])
                duplicates.append(dict(alert=alert, first=seen[key], repeat=i))
            else:
                seen[key] = i
        key = ('cause', identity) if identity else ('report', i)
        if not identity and ids and len(repeat_of) == 1:
            first = next(iter(repeat_of))
            if first != i and set(ids) == set(reports[first]['signal']['alerts']):
                key = ('report', first)
        group = groups.setdefault(key, dict(members=[], causes=[
            dict(zip(('asset', 'partition', 'run', 'time', 'version', 'rule'), values))
            for values in identity], witnesses=[]))
        group['members'].append(i)
        if identity:
            group['witnesses'].extend(dict(report=i, rule=h['rule'], refs=h['refs']) for h in hypotheses)

    return dict(groups=list(groups.values()), duplicates=duplicates,
                conflicting_observations=sorted(conflicts), recoveries=changes,
                recovery_minutes=recovery_minutes, reports=reports)


def investigate_batch(folders, budget=50, recovery_minutes=15):
    folders = list(folders)
    if not 1 <= len(folders) <= 128 or type(budget) != int or not 3 <= budget <= 100:
        raise ValueError('Expected 1–128 snapshots and a read budget of 3–100 per snapshot')
    return correlate([investigate(folder, budget) for folder in folders], recovery_minutes)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folders', nargs='+')
    parser.add_argument('--budget', type=int, default=50)
    parser.add_argument('--recovery-minutes', type=int, default=15)
    args = parser.parse_args()
    try:
        print(json.dumps(investigate_batch(args.folders, args.budget, args.recovery_minutes), indent=2))
    except (ValueError, TypeError, KeyError, IndexError, OSError, RecursionError):
        parser.exit(1, 'Rejected input or invalid correlation parameters.\n')
