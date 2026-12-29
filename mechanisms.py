"""Register operator-reviewed numeric predicates at application startup.

This is a developer API. Never load executable rules or playbooks from a snapshot.
"""
import re
from operator import gt, eq


def register(code, domain, label, measurement, comparison, threshold, policy, *, source='profiles'):
    """Append one check atomically after validating all its public identifiers.

    Codes extend one of the nine families, e.g. F8z. Thresholds are named
    per-execution change records. Policy order matches remediation.PLAYBOOK.
    """
    from drishti import RULES, LOCATION, DOMAINS, FIELDS
    from remediation import PLAYBOOK
    if (not re.fullmatch(r'F[1-9][a-z]{1,8}',code) or code in RULES or code in PLAYBOOK
            or DOMAINS.get(code[:2]) != domain or source not in ('profiles','logs')
            or comparison not in ('gt','eq') or not isinstance(label,str) or not label.strip()
            or not isinstance(policy,(list,tuple)) or len(policy)!=6
            or any(type(x)!=str or not x.strip() for x in policy)):
        raise ValueError('invalid or conflicting policy')
    if (measurement==threshold or any(not re.fullmatch(r'[a-z][a-z_]{1,48}',name)
            or name in LOCATION or name=='unmapped' for name in (measurement,threshold))):
        raise ValueError('invalid measurement or threshold')
    for field,table in ((measurement,source),(threshold,'changes')):
        FIELDS[table]+=' '+field
        LOCATION[field]=table
    RULES[code]=(label,measurement,gt if comparison=='gt' else eq,threshold,None)
    PLAYBOOK[code]=tuple(policy)
