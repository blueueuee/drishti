"""Fresh contract probes. Labels fixed before executing any planner."""
import argparse
import json
import tempfile
from pathlib import Path
from gpu_eval import run
from intake import normalize, write_snapshot


def probes():
    scope = dict(asset='parcel-sort-17', partition='shift-B')
    def at(t):
        return dict(**scope, time=f'2026-12-29T09:00:{t:02d}Z')
    for label, expected in [('wait','F1'), ('exact','clear'), ('other-run','defer'),
                            ('unrelated','defer'), ('no-limit','defer'), ('post-event','defer'),
                            ('no-link','defer'), ('decoy','F1'), ('lower','clear')]:
        def record(t):
            return dict(**at(t), run='job39')
        obs = {'exact':1800, 'lower':1799}.get(label, 2900)
        measure = dict(metric_id='scan_wait', unit='ms', observed=obs)
        event = dict(**record(26), event='metric', field='queue_seconds', **measure)
        log = dict(**record(24), field='queue_seconds', value=2.5)
        if label == 'other-run':
            log['run'] = 'job38'
        if label == 'unrelated':
            event['metric_id'] = 'other_wait'
        limit = dict(**record(25 if label=='post-event' else 3), field='queue_limit', value=1.5)
        yield label, dict(signal=dict(**scope, kind='latency', metric_id='scan_wait'),
            metrics=[dict(**at(44), **measure, critical=True, comparison='max', limit=1800)],
            runs=[dict(**record(32), status='ok', version='v12')],
            manifests=[record(33)], edges=[], profiles=[], code=[], history=[],
            logs=[log]+([dict(log, run='job38', value=0)] if label=='decoy' else []),
            changes=[] if label=='no-limit' else [limit],
            effects=[] if label=='no-link' else [event]), expected
    for kind in [None, 'volume','freshness','volume_or_freshness']:
        signal = dict(scope)
        if kind:
            signal['kind'] = kind
        yield kind or 'unspecified', dict(signal=signal,
            metrics=[dict(**at(47), critical=False, expected=881, actual=881,
                          delay_minutes=7, sla_minutes=7)],
            edges=[], runs=[], manifests=[], effects=[], logs=[], profiles=[],
            changes=[], code=[], history=[]), 'clear' if kind else 'defer'


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--model')
    parser.add_argument('--budget', type=int, default=50)
    args = parser.parse_args()
    modes = [('fixed', None), ('adaptive', None)]
    if args.model:
        modes.append(('adaptive', args.model))
    for name, data, expected in probes():
        with tempfile.TemporaryDirectory() as folder:
            write_snapshot(Path(folder), normalize(data))
            for mode, model in modes:
                print(json.dumps(dict(case=name, expected=expected, budget=args.budget,
                      **run(folder, mode, model, args.budget, expected))), flush=True)
