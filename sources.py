"""Operator-configured local collectors. All bindings live outside imported data.

Only the process owner supplies the manifest at startup. Collectors run before
the bounded investigation. They never execute log contents, SQL from an export,
repository scripts, hooks, or model instructions.
"""
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import tempfile
import time

from adapters import normalize as provider, utc
from drishti import SCHEMA, sanitize
from intake import LIMIT, TOTAL, decode, normalize, snapshot_database, structured
from privacy import check_aliases, mask_identifier, suspicious


def require(condition):
    if not condition:
        raise ValueError('Invalid or ambiguous collector input')


def read_file(file):
    require(file.is_file() and not file.is_symlink() and file.stat().st_size <= LIMIT)
    with file.open('rb') as stream:
        data=stream.read(LIMIT+1)
    require(len(data)<=LIMIT)
    return data.decode('utf-8-sig')


def sql_rows(path, binding):
    """Read one query's measured execution metadata from an exported history table."""
    require(path.is_file() and type(binding['query_id']) is str)
    with snapshot_database(path,'query_history',LIMIT) as db:
        rows=db.execute('SELECT finished_at, status, duration_seconds FROM query_history WHERE query_id=? LIMIT 2',
                        (binding['query_id'],)).fetchall()
    require(len(rows)==1)
    finished,status,duration=rows[0]
    require(status in ('ok','failed'))
    return [('runs',dict(time=utc(finished),status=status,version=binding['version'])),
            ('logs',dict(time=utc(finished),field='duration',value=duration))]


def monitoring(path,binding):
    """Match a single Cloud Monitoring scalar point by series, labels and UTC end time."""
    data=decode(read_file(path))
    require(not data.get('nextPageToken') and not data.get('partialErrors'))
    matches=[]
    for index,series in enumerate(data['timeSeries'],1):
        if (series['metric']['type']!=binding['metric_type']
                or series['resource']!=binding['resource']
                or series['metric'].get('labels',{})!=binding.get('labels',{})):
            continue
        for point in series['points']:
            stamp=utc(point['interval']['endTime'])
            if stamp!=binding['time']:
                continue
            value=point['value']
            require(set(value) in ({'doubleValue'},{'int64Value'}))
            if 'int64Value' in value:
                require(type(value['int64Value']) is str and re.fullmatch(r'-?[0-9]{1,19}',value['int64Value']))
                number=int(value['int64Value'])
            else:
                number=value['doubleValue']
            contract={k:binding[k] for k in ('unit','metric_id','comparison','limit','critical')}
            matches.append(('metrics',dict(contract,observed=number,time=stamp,origin_row=index)))
    require(len(matches)==1)
    return matches


def inspect_git(root,binding):
    """Inspect a pinned local blob and, optionally, compare an earlier pinned blob."""
    require((root/'.git').is_dir() and not (root/'.git').is_symlink())
    file=binding['file']
    require(type(file) is str and re.fullmatch(r'[\w./-]{1,200}',file)
            and not file.startswith(('/','-')) and '..' not in PurePosixPath(file).parts)
    env={k:os.environ[k] for k in ('PATH','SYSTEMROOT','WINDIR') if k in os.environ}
    env.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull,GIT_OPTIONAL_LOCKS='0',
               GIT_TERMINAL_PROMPT='0',GIT_NO_LAZY_FETCH='1',GIT_ALLOW_PROTOCOL='',
               GIT_NO_REPLACE_OBJECTS='1',GIT_LITERAL_PATHSPECS='1')
    def git(*args):
        try:
            return subprocess.run(['git','--no-pager','-c','core.fsmonitor=false',*args],
                cwd=root,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,check=True,timeout=3).stdout
        except (subprocess.SubprocessError,OSError) as exc:
            raise ValueError('Cannot inspect pinned local Git object') from exc
    def blob(commit):
        require(type(commit) is str and re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}',commit))
        require(git('cat-file','-t',commit).strip()==b'commit')
        record=git('ls-tree','-z',commit,'--',file)
        prefix,_,name=record.partition(b'\t')
        require(name==file.encode()+b'\0')
        mode,kind,oid=prefix.split()
        require(kind==b'blob' and mode in (b'100644',b'100755'))
        return oid.decode('ascii')
    selected=blob(binding['commit'])
    require(int(git('cat-file','-s',selected))<=LIMIT)
    text=git('cat-file','blob',selected).decode('utf-8')
    structure=next((kind for kind,pattern in [('join',r'\bjoin\b'),('filter',r'\bwhere\b'),
                        ('cast',r'\bcast\b'),('config',r'\btimeout\b')] if re.search(pattern,text,re.I)),'other')
    state='present'
    if 'previous' in binding:
        state='unchanged' if selected==blob(binding['previous']) else 'changed'
    # Git timestamps do not establish deployment. The binding supplies the deployed
    # revision and deployment observation time, verified against the selected run.
    return [('code',dict(time=binding['time'],version=binding['version'],
              security_flag=suspicious(text),revision=mask_identifier(binding['commit']),repository_id=mask_identifier(binding['repository_id']),
              file_id=mask_identifier(file),inspection=state,structure=structure))]


class Sources:
    """Resolve only the operator's explicit file list, relative to a private directory."""
    def __init__(self,manifest):
        manifest=Path(manifest)
        require(not manifest.is_symlink())
        self.root=manifest.parent.resolve(strict=True)
        config=decode(read_file(manifest))
        require(set(config)<= {'snapshot','bindings','provider_exports'})
        self.base=self.path(config['snapshot'])
        self.provider=config.get('provider_exports',False)
        require(type(self.provider) is bool and self.base.is_dir())
        rows=config['bindings']
        require(type(rows) is list and 1<=len(rows)<=24)
        self.items=[(self.path(b['path']),b) for b in rows]
        require(all(b['source'] in ('git','sql_history','monitoring','logs','pipeline','config')
                    for _,b in self.items))

    def path(self,name):
        require(type(name) is str and name and not Path(name).is_absolute() and '..' not in Path(name).parts)
        path=self.root/name
        require(not any(p.is_symlink() for p in (path,*path.parents) if self.root in p.parents))
        real=path.resolve(strict=True)
        require(self.root in real.parents)
        return real

    def protects(self,path):
        path=Path(path).resolve()
        return self.root==path or self.root in path.parents

    def collect(self):
        start=time.monotonic()
        def tables_at(root):
            return {k:decode(read_file(root/(k+'.json'))) for k in SCHEMA
                    if (root/(k+'.json')).exists() or (root/(k+'.json')).is_symlink()}
        require(self.base.is_dir() and self.base.resolve(strict=True)==self.base)
        aliases={}
        # Keep a single identity registry across the raw base and every binding.
        tables=normalize(tables_at(self.base),aliases=aliases)
        flagged=False
        if self.provider:
            with tempfile.TemporaryDirectory() as temp:
                output=Path(temp)/'converted'
                audit=provider(self.base,output)
                flagged=bool(audit['flagged'])
                mappings=decode(read_file(self.base/'bindings.json'))
                tables=tables_at(output)
                for name,records in tables.items():
                    if name=='signal': continue
                    for index,record in enumerate(records,1):
                        link=audit['rows'][f'{name}/{index}']
                        if link['binding']:
                            check_aliases(aliases,mappings[link['binding']-1],record)
                            record.update(origin=link['source'],binding=link['binding'],origin_row=link['row'])
        seen_queries=set()
        for number,(path,b) in enumerate(self.items,1):
            require(time.monotonic()-start<30 and self.path(b['path'])==path)
            source=b['source']
            if source in ('logs','pipeline','config'):
                rows=[]
                contents=read_file(path)
                flagged=flagged or suspicious(contents)
                for line_no,line in enumerate(contents.splitlines(),1):
                    for table,entries in structured(line).items():
                        require((table=='changes') == (source=='config'))
                        rows.extend((table,dict(row,origin_row=line_no)) for row in entries)
                require(rows)
            else:
                scope={k:b[k] for k in ('asset','partition')}
                if source=='monitoring':
                    rows=monitoring(path,b)
                else:
                    scope['run']=b['run']
                    if source=='git':
                        rows=inspect_git(path,b)
                        tables['signal']['inspect_code']=True
                    else:
                        query=(path,b['query_id'])
                        require(query not in seen_queries)
                        seen_queries.add(query)
                        rows=sql_rows(path,b)
                rows=[(name,dict(row,**scope)) for name,row in rows]
            for name,row in rows:
                require(len(tables.get(name,[]))<5000)
                row.update(origin=source,binding=number)
                record=sanitize(name,row)
                check_aliases(aliases,row,record)
                tables.setdefault(name,[]).append(record)
        if flagged:
            tables['signal']['security_flag']=True
        clean=normalize(tables)
        scopes=[tuple(r[k] for k in ('asset','partition','run')) for r in clean.get('runs',[])]
        require(len(scopes)==len(set(scopes)))
        for table in ('code','logs','profiles','changes'):
            for row in clean.get(table,[]):
                if 'binding' in row:
                    require(tuple(row[k] for k in ('asset','partition','run')) in scopes)
        if 'metrics' in clean:
            require(sum(all(m[k]==clean['signal'][k] for k in ('asset','partition'))
                        for m in clean['metrics'])==1)
        require(len(json.dumps(clean).encode())<=TOTAL and time.monotonic()-start<30)
        return clean
