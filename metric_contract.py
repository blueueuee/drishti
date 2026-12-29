"""Typed numeric observations. A threshold breach is a symptom, never its cause."""
from math import isfinite

UNITS = frozenset("ms s min percent fraction count bytes MiB ratio score rows_per_s requests_per_s units".split())
KINDS = {
    'latency': {'ms', 's', 'min'},
    'performance': {'ms', 's', 'min', 'rows_per_s', 'requests_per_s', 'score'},
    'error_rate': {'percent', 'fraction', 'requests_per_s'},
    'saturation': {'percent', 'fraction', 'bytes', 'MiB', 'ratio'},
    'distribution': {'score', 'ratio', 'fraction', 'percent'},
    'quality': UNITS,
    'metric': UNITS,
}
DELIVERY = {'actual','expected','sla_minutes','delay_minutes'}
PAYLOAD = {'metric_id','unit','observed','limit','comparison'}


def validate_value(unit, value):
    if (unit not in UNITS or type(value) not in (float, int)
            or abs(value) >= 1e25 or not isfinite(value)):
        raise ValueError('invalid metric or unit')
    if unit not in ('score','units') and value < 0:
        raise ValueError('negative reading')
    if (unit == 'percent' and value > 100) or (unit == 'fraction' and value > 1):
        raise ValueError('rate outside unit range')


def normalize_measure(row, clean, identifier, *, effect=False):
    clean['metric_id'] = identifier(row['metric_id'])
    unit = clean['unit'] = row['unit']
    validate_value(unit, row['observed'])
    clean['observed'] = row['observed']
    if not effect:
        validate_value(unit, row['limit'])
        clean['limit'] = row['limit']
        if row['comparison'] not in ('max','min','equal'):
            raise ValueError('comparison')
        clean['comparison'] = row['comparison']


def matches(signal, metric):
    kind = signal.get('kind')
    return (kind in KINDS and PAYLOAD <= metric.keys()
            and signal.get('metric_id') == metric['metric_id']
            and metric['unit'] in KINDS[kind]
            and all(metric[k] == signal[k] for k in ('asset','partition')))


def breached(metric):
    if not PAYLOAD <= metric.keys():
        return False
    value, limit = metric['observed'], metric['limit']
    return {'max': value > limit, 'min': value < limit, 'equal': value != limit}[metric['comparison']]


def description(metric):
    comparison = {'max':'maximum','min':'minimum','equal':'expected'}[metric['comparison']]
    return (f"{metric['metric_id']} measured {metric['observed']} {metric['unit']}, "
            f"{comparison} {metric['limit']} {metric['unit']}.")
