"""Generate investigation questions from unfamiliar structured telemetry.
Only bounded numerical observations are retained. These are leads, never causes.
"""
import re
from drishti import identifier

PAIR=re.compile(r'([a-z][a-z_]{1,30})_(actual|limit|expected)$')


def discover(records):
    groups={}
    for row in records:
        if type(row)!=dict:
            raise ValueError('observation')
        m=PAIR.fullmatch(str(row.get('field','')))
        if not m:
            continue
        name,side=m.groups()
        scope=tuple(identifier(row[k]) for k in ('asset','partition','run'))
        value=row['value']
        if type(value) not in (float,int) or not 0<=value<1e25:
            raise ValueError('value')
        groups.setdefault((*scope,identifier(name)),{}).setdefault(side,set()).add(value)
    found=[]
    for (asset,part,run,name),sides in groups.items():
        if 'actual' not in sides:
            continue
        label=f'{asset} / {part} / {run} / {name}'
        if any(len(v)!=1 for v in sides.values()):
            found.append(label+' has conflicting readings. Request a single authoritative observation.')
            continue
        actual=next(iter(sides['actual']))
        for side in ('limit','expected'):
            if side not in sides:
                continue
            reference=next(iter(sides[side]))
            if (actual>reference if side=='limit' else actual!=reference):
                found.append(f'{label} measured {actual} against {side} {reference}. Check the units, observation time and publication effect before linking this deviation to the alert.')
    return found[:12]
