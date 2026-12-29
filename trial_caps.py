from pathlib import Path
import json
import tempfile
from unittest.mock import patch

from challenge import cases
from drishti import investigate
from gpu_eval import run
from intake import normalize, write_snapshot
from rehearsal_eval import probes


def compare(model):
    for i, (name, data, expected) in enumerate(probes()):
        with tempfile.TemporaryDirectory() as tmp:
            write_snapshot(Path(tmp), normalize(data))
            for cap in ([0,1,2] if i%2 else [0,2,1]):
                with patch('advisor.MAX_CALLS', cap):
                    row = run(tmp, 'adaptive', model if cap else None, 50, expected)
                yield dict(case=name, expected=expected, cap=cap, **row)


def check_boundary():
    name, data, _, original = next(cases())
    assert name == 'healthy-on-sla'
    for kind in [None, 'volume_or_freshness']:
        if kind:
            data['signal']['kind'] = kind
        with tempfile.TemporaryDirectory() as tmp:
            write_snapshot(Path(tmp), normalize(data))
            d = investigate(tmp, 50, mode='adaptive')
            print(name, kind, original, d['status'])
            assert d['status'] == (original if kind else 'inconclusive')


if __name__ == '__main__':
    check_boundary()
    for result in compare('qwen3:4b'):
        print(json.dumps(result), flush=True)
