"""Independent synthetic data platform. Never imported by the investigator."""
import argparse
import json
import secrets
import sqlite3
import time
from contextlib import closing
from datetime import datetime,timedelta,timezone
from pathlib import Path
from pipeline import execute,SCENARIOS


def emit(file,scenario,size):
    data=execute(scenario,size=size)
    batch='b'+''.join(secrets.choice('abcdef') for _ in range(14))
    start=datetime.now(timezone.utc).replace(microsecond=0)-timedelta(minutes=50)
    epoch=datetime(2026,12,21,8,tzinfo=timezone.utc)
    data['signal']['partition']=batch
    for name,rows in data.items():
        if name=='signal':
            continue
        for row in rows:
            if 'partition' in row:
                row['partition']=batch
            for field in ('run','src_run','dst_run'):
                if field in row:
                    row[field]=batch+'.'+row[field]
            for field in ('time','consumed_at','due_at'):
                if field in row:
                    shift=datetime.fromisoformat(row[field].replace('Z','+00:00'))-epoch
                    row[field]=(start+shift).strftime('%Y-%m-%dT%H:%M:%SZ')
    with closing(sqlite3.connect(file)) as db, db:
        db.execute('CREATE TABLE IF NOT EXISTS telemetry(id INTEGER PRIMARY KEY,payload TEXT NOT NULL)')
        db.execute('INSERT INTO telemetry(payload) VALUES (?)',(json.dumps(data),))
    return batch


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scenario',choices=SCENARIOS,nargs='?',default='fanout')
    parser.add_argument('--rows',type=int,default=80)
    parser.add_argument('--every',type=int,default=0)
    parser.add_argument('--db',type=Path,default=Path('demo.sqlite'))
    args=parser.parse_args()
    while True:
        print('Published',emit(args.db,args.scenario,args.rows),flush=True)
        if not args.every:
            break
        time.sleep(max(2,args.every))
