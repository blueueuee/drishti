"""Normalize bounded, untrusted uploads. No archive extraction or user SQL execution."""
import base64
import csv
import io
import json
import re
import sqlite3
import stat
import zipfile
from contextlib import closing, contextmanager
from pathlib import Path, PurePosixPath
from causal import unique_keys
from leads import discover, valid_lead
from privacy import check_aliases, suspicious
from drishti import SCHEMA, sanitize, LOCATION

LIMIT = 2_000_000
TOTAL = 6_000_000
PATTERNS = {
    'Join present. Inspect matching-key cardinality.': r'\bjoin\b',
    'Filter present. Compare rejected rows with the retention policy.': r'\bwhere\b|\bhaving\b',
    'Time conversion. Verify timezone and partition boundaries.': r'time.zone|timezone|utc_offset|date_trunc',
    'Retry policy. Compare attempts with the upstream rate limit.': r'retr(y|ies)|rate.limit',
    'Type conversion. Check failed casts against the column contract.': r'\bcast\b|invalid syntax|parse error',
    'Access failure. Check effective policy and expiry separately.': r'permission denied|access denied|unauthorized',
    'Schema drift. Compare producer and consumer versions.': r'unknown column|schema mismatch|missing column',

}


WARNING = 'Sensitive or instruction-like content discarded.'
FREE_TEXT_NOTE = 'Free text inspected for patterns only. Supply typed records for attribution.'
CAPTURE_NOTE = 'Read-only SQLite capture. Review applies to this snapshot only.'


def safe_notes(notes):
    """Only retain parser-owned messages and strictly validated lead templates."""
    valid = []
    for note in notes:
        if (type(note) is str and len(note) <= 480 and
                (note in PATTERNS or note in (WARNING, FREE_TEXT_NOTE, CAPTURE_NOTE, 'Read-only configured sources. Review applies to this snapshot only.') or valid_lead(note))):
            valid.append(note)
    return list(dict.fromkeys(valid))[:32]


def decode(raw):
    return json.loads(raw, object_pairs_hook=unique_keys)


def expand(files):
    if not isinstance(files,list) or not 1 <= len(files) <= 32:
        raise ValueError('file count')
    size = 0
    for entry in files:
        data = base64.b64decode(entry['data'], validate=True)
        name = entry['name']
        if not isinstance(name,str) or len(name)>200:
            raise ValueError('name')
        if name.lower().endswith('.zip'):
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                if len(z.infolist())>48:
                    raise ValueError('archive count')
                for i in z.infolist():
                    path = PurePosixPath(i.filename)
                    if ('\\' in i.filename or ':' in i.filename or path.is_absolute() or '..' in path.parts
                        or stat.S_ISLNK(i.external_attr >> 16) or i.flag_bits & 1
                        or i.compress_type not in (0,8)):
                        raise ValueError('archive entry')
                    if i.is_dir():
                        continue
                    size += i.file_size
                    if i.file_size>LIMIT or size>TOTAL:
                        raise ValueError('archive size')
                    yield path.name,z.read(i)
        else:
            size += len(data)
            if size>TOTAL or len(data)>LIMIT or any(c in name for c in '/\\:'):
                raise ValueError('file')
            yield name,data


def tabular(text):
    table=csv.DictReader(io.StringIO(text))
    if not table.fieldnames or len(set(table.fieldnames))!=len(table.fieldnames):
        raise ValueError('column')
    for row in table:
        if None in row or None in row.values():
            raise ValueError('row')
        for key in ('critical','affected','require_effects','actual','expected','sla_minutes',
                    'delay_minutes','lost_rows','value','input_rows','expected_rows','observed','limit'):
            if key in row:
                row[key]=decode(row[key].lower())
        yield row


def structured(text):
    """Parse unambiguous key=value telemetry. Never follow message text."""
    grouped={}
    for line in text.splitlines():
        if not line.strip():
            continue
        pairs=re.findall(r'(?:^|\s)([A-Za-z_]+)=([^\s]+)',line)
        if len(dict(pairs))!=len(pairs):
            raise ValueError('ambiguous log keys')
        fields=dict(pairs)
        if (len(pairs)!=len(line.split()) or not {'asset','partition','time','run'}<=fields.keys()
                or set(fields)-{'asset','partition','time','run'}-LOCATION.keys()):
            continue
        ids={k:fields[k] for k in ('asset','partition','time','run')}
        for key in sorted(fields.keys() & LOCATION.keys()):
            grouped.setdefault(LOCATION[key],[]).append(dict(**ids,field=key,value=decode(fields[key])))
    return grouped


def parse(files):
    tables, notes = {}, []
    flagged_context = False
    def put(name, rows):
        if name not in SCHEMA or name in tables:
            raise ValueError('unknown or duplicate source')
        tables[name]=rows
    for filename,data in expand(files):
        name,_,ext=filename.lower().rpartition('.')
        text=data.decode('utf-8-sig')
        if suspicious(text):
            notes.append(WARNING)
            if ext in ('txt','log','sql','conf','ini','yaml','yml','toml'):
                flagged_context = True
        for note,pattern in PATTERNS.items():
            if re.search(pattern,text,re.I):
                notes.append(note)
        if ext=='json':
            obj=decode(text)
            if isinstance(obj,dict) and 'signal' in obj:
                for source,rows in obj.items():
                    put(source,rows)
            elif name in SCHEMA:
                put(name,obj)
            elif isinstance(obj,dict) and {'asset','partition'}<=obj.keys():
                put('signal',obj)
            elif name not in ('config','configuration','settings'):
                raise ValueError('unsupported JSON')
        elif ext=='csv':
            rows=list(tabular(text))
            if name=='signal' and len(rows)!=1:
                raise ValueError('one signal')
            put(name,rows[0] if name=='signal' else rows)
        elif ext in ('jsonl','ndjson') or (ext=='log' and text.lstrip().startswith('{')):
            rows = [decode(line) for line in text.splitlines() if line.strip()]
            if name == 'signal' and len(rows) != 1:
                raise ValueError('one signal')
            put(name if name in SCHEMA else 'logs', rows[0] if name == 'signal' else rows)
        elif ext in ('txt','log','sql','conf','ini','yaml','yml','toml'):
            if ext in ('log','conf','ini'):
                for table,records in structured(text).items():
                    put(table,records)
            notes.append(FREE_TEXT_NOTE)
        else:
            raise ValueError('format')
    if suspicious(tables):
        notes.append(WARNING)
    if flagged_context and type(tables.get('signal')) is dict:
        # Standalone text is discarded. Retain a warning on the alert only.
        tables['signal']['security_flag'] = True
    for source in ('logs','profiles'):
        notes.extend(discover(tables.get(source,[])))
    return normalize(tables),safe_notes(notes)


def normalize(tables, *, aliases=None):
    clean={}
    if aliases is None:
        aliases={}
    if type(tables)!=dict or 'signal' not in tables:
        raise ValueError('missing signal')
    for name,rows in tables.items():
        if name not in SCHEMA:
            raise ValueError('unknown table')
        if name=='signal':
            rows=[rows]
        if not isinstance(rows,list) or len(rows)>5000 or any(type(r)!=dict for r in rows):
            raise ValueError('shape')
        records=[]
        for raw in rows:
            record = sanitize(name, raw)
            check_aliases(aliases, raw, record)
            records.append(record)
        clean[name]=records[0] if name=='signal' else records
        if len(json.dumps(clean[name]))>LIMIT:
            raise ValueError('normalized size')
    return clean


def write_snapshot(folder,tables):
    for key,value in normalize(tables).items():
        if key not in SCHEMA:
            raise ValueError('source')
        with (folder/(key+'.json')).open('x',encoding='utf8') as f:
            json.dump(value,f)


@contextmanager
def snapshot_database(database, table, limit):
    """Read a quiescent export without letting SQLite create WAL/SHM files.

    Immutable mode bypasses locking, so active journals and concurrent changes
    invalidate the capture. Operators must publish frozen, standalone files.
    """
    path=Path(database)
    if path.is_symlink() or not path.is_file():
        raise ValueError('Use a regular database export')
    path=path.resolve(strict=True)
    def generation():
        for ext in ('-wal','-shm','-journal'):
            sidecar=path.with_name(path.name+ext)
            if sidecar.is_symlink() or sidecar.exists():
                raise ValueError('Use a standalone database export')
        st=path.stat()
        return (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
    before=generation()
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1',uri=True,timeout=2)) as db:
        db.execute('PRAGMA query_only=ON')
        db.execute('PRAGMA trusted_schema=OFF')
        if hasattr(db,'setlimit'):
            db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH,limit)
        db.set_progress_handler(lambda:1,150000)
        schema=db.execute("SELECT sql FROM sqlite_schema WHERE type='table' AND name=?",(table,)).fetchone()
        if not schema or not re.match(r'CREATE\s+TABLE\s', schema[0] or '', re.I):
            raise ValueError('Expected a physical evidence table')
        yield db
    if generation()!=before:
        raise ValueError('Source changed during capture')


def capture(database):
    # The operator fixes this path at startup. No client-provided paths or SQL.
    with snapshot_database(database,'telemetry',TOTAL) as db:
        row=db.execute('SELECT payload FROM telemetry ORDER BY id DESC LIMIT 1').fetchone()
    if not row or len(row[0])>TOTAL:
        raise ValueError('no bounded telemetry')
    return normalize(decode(row[0]))
