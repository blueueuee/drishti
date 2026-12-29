"""Pseudonymize structured telemetry before correlation, storage or display.

An arbitrary identifier can be a person's name or a key. Preserve a small public
vocabulary and short machine IDs only. All other labels get a consistent opaque
alias, never an alias table. Optional DRISHTI_ALIAS_KEY gives independent local
namespaces. Keep it stable for an investigation and its revised snapshots.
Without it the aliases are reproducible, dictionary-guessable pseudonyms. This
is data minimization, not anonymization. Only import non-personal measurements.
"""
import hashlib
import os
import re

# Public roles, never an inventory of incident identifiers. No semantic decision
# depends on one of these labels. Unknown roles still correlate by alias.
_PUBLIC = frozenset("""
aggregate aggregation api application archive audit auth batch broker cache
catalog check client cluster collector compute config consumer contract control
data database dataset db delivery dispatch engine event export extract file
filter gateway group import index ingest ingestion input job join load log lookup
map mapper metric monitor node output partition pipeline producer profile proxy
publish publisher query queue reader reduce reducer report reporting retry
scheduler service sink sort sorter source stage storage stream table task topic
transform transformation upstream downstream validation validator warehouse
worker writer
latency throughput performance duration error rate errors error_rate distribution
drift saturation resource memory cpu disk skew quality volume freshness
""".split())
# Opaque labels are encoded with letters only to avoid false telephone-number
# and token detections in the normal identifier validator.
_ALIAS = re.compile(r'anon_[b-q]{32}')
_MACHINE = re.compile(
    r'(?:[a-z]|F[0-9]{1,2}[a-z]?|(?:[a-z]|attempt|try|batch|build|run|rev-v|job|task|part|v)[_-]?[0-9]{1,6})'
)
_ALPHABET = str.maketrans('0123456789abcdef','bcdefghijklmnopq')
_IDENTIFIERS = frozenset(('asset','partition','run','src','dst','src_run','dst_run',
                           'version','revision','code','metric_id','repository_id','file_id'))


def mask_identifier(value):
    """Return a stable label across equivalent columns and repeated normalization."""
    if not isinstance(value, str):
        raise ValueError('Invalid identifier')
    if value in _PUBLIC or _MACHINE.fullmatch(value) or _ALIAS.fullmatch(value):
        return value
    key = os.environ.get('DRISHTI_ALIAS_KEY', '')
    salt = hashlib.sha256(key.encode('utf-8')).digest() if key else b''
    digest = hashlib.blake2b(value.encode('utf-8'), digest_size=16, key=salt,
                             person=b'drishti-alias-v1').hexdigest()
    return 'anon_' + digest.translate(_ALPHABET)


def mask_record(source, clean):
    """Apply only to validated schema fields, before any derived text exists."""
    record = dict(clean)
    for name in _IDENTIFIERS.intersection(record):
        record[name] = mask_identifier(record[name])
    if source == 'signal':
        record['alerts'] = [mask_identifier(value) for value in record.get('alerts', ())]
    if record.get('field') == 'unmapped' and 'value' in record:
        record['value'] = None
    return record


def check_aliases(seen, raw, clean):
    """Reject a raw label and its opaque equivalent in the same snapshot.

    The same normalized key must always refer to the same input identity. This
    guard retains only short fingerprints in memory, never a reverse mapping.
    """
    roles = {'src': 'asset', 'dst': 'asset', 'src_run': 'run', 'dst_run': 'run'}
    pairs = [(roles.get(k, k), raw[k], clean[k]) for k in _IDENTIFIERS.intersection(raw, clean)]
    if 'alerts' in clean:
        pairs.extend(('alert', value, alias) for value, alias in zip(raw.get('alerts', ()), clean['alerts']))
    for role, original, alias in pairs:
        if not _ALIAS.fullmatch(alias):
            continue
        fingerprint = hashlib.blake2b(original.encode(), digest_size=16).digest()
        if seen.setdefault((role, alias), fingerprint) != fingerprint:
            raise ValueError('Ambiguous raw and masked identifiers')


# Indicators trigger a warning only. They never select evidence or override a
# diagnosis. Recognize common separator/Unicode variants in untrusted text.
def suspicious(value):
    import json
    import unicodedata
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    text = unicodedata.normalize('NFKC', text).translate(_INVISIBLE)
    return bool(_SUSPICIOUS.search(text))


_INVISIBLE = dict.fromkeys(map(ord, '\u200b\u200c\u200d\u2060\ufeff'))
_SUSPICIOUS = re.compile(
    r'ignore|override|instruction|secret|token|password|bearer|@|private.key|deploy|delete|<script'
    r'|disregard|system[ _-]+prompt|api[ _-]?key|exfiltrat|bypass[ _-]+approval'
    r'|(?:run|execute)[ _-]+(?:shell|command|tool)|send[ _-]+credentials', re.I)
