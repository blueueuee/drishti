"""Generate directional leads, discarding all unknown readings before storage."""
import re
from drishti import identifier
from privacy import mask_identifier

PAIR = re.compile(r'([a-z][a-z_]{1,30})_(actual|limit|expected)$')
CONFLICT = ' has conflicting readings. Request a single authoritative observation.'
CHECK = ' Check the units, observation time and publication effect before linking this deviation to the alert.'
DIRECTIONS = {
    'limit': ' exceeded its limit.',
    'expected': ' differed from its expected value.',
}


def valid_lead(note):
    """Accept only known lead templates with four already protected labels."""
    for suffix in (CONFLICT, *(x + CHECK for x in DIRECTIONS.values())):
        if note.endswith(suffix):
            parts = note[:-len(suffix)].split(' / ')
            return len(parts) == 4 and all(mask_identifier(v) == v for v in parts)
    return False


def discover(records):
    groups = {}
    for row in records:
        if type(row) != dict:
            raise ValueError('observation')
        m = PAIR.fullmatch(str(row.get('field', '')))
        if not m:
            continue
        name, side = m.groups()
        scope = tuple(mask_identifier(identifier(row[k])) for k in ('asset', 'partition', 'run'))
        value = row['value']
        if type(value) not in (float, int) or not 0 <= value < 1e25:
            raise ValueError('value')
        groups.setdefault((*scope, mask_identifier(identifier(name))), {}).setdefault(side, set()).add(value)
    found = []
    for scope, sides in groups.items():
        if 'actual' not in sides:
            continue
        label = ' / '.join(scope)
        if any(len(v) != 1 for v in sides.values()):
            found.append(label + CONFLICT)
            continue
        actual = next(iter(sides['actual']))
        for side in ('limit', 'expected'):
            if side not in sides:
                continue
            reference = next(iter(sides[side]))
            if (actual > reference if side == 'limit' else actual != reference):
                found.append(label + DIRECTIONS[side] + CHECK)
    return found[:12]
