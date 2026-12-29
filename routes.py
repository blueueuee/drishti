"""Same-origin workflow requests. No handler accepts a query, URL or filesystem path."""
import csv
import sqlite3
import zipfile
import zlib
from urllib.parse import urlsplit

from intake import parse, capture, decode


class Workflow:
    def local(self):
        host=self.headers.get('Host')
        return host in (f'localhost:{self.server.server_port}',f'127.0.0.1:{self.server.server_port}')

    def reject(self):
        self.server.journal.deny()
        self.send({'error':'Only local review operations are available.'},405)

    do_PUT=do_DELETE=do_PATCH=do_CONNECT=do_TRACE=reject

    def do_POST(self):
        host=self.headers.get('Host')
        if (not self.local() or self.headers.get('Origin')!='http://'+host
            or self.headers.get('X-Drishti')!='review' or self.headers.get_content_type()!='application/json'):
            return self.reject()
        path=urlsplit(self.path).path
        ledger=self.server.journal
        if path not in ('/api/open','/api/import','/api/capture','/api/decision'):
            return self.reject()
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=8_100_000:
                return self.send({'error':'Select a bundle under 6 MB.'},413)
            self.connection.settimeout(15)
            payload=decode(self.rfile.read(size))
            if type(payload)!=dict:
                raise ValueError()
            budget=payload.get('budget',50)
            if type(budget)!=int or not 3<=budget<=100:
                raise ValueError()
            with self.server.engine_lock:
                if path=='/api/decision':
                    if set(payload)-{'id','decision','reviewer','reason','budget','files'}:
                        return self.reject()
                    data=ledger.decide(payload['id'],payload['decision'],payload['reviewer'],payload['reason'],budget,parse(payload['files']) if 'files' in payload else None)
                else:
                    if path=='/api/import':
                        key=ledger.store(*parse(payload['files']))
                    elif path=='/api/capture':
                        if set(payload)-{'budget'}:
                            return self.reject()
                        if self.server.sources:
                            key=ledger.store(self.server.sources.collect(),['Read-only configured sources. Review applies to this snapshot only.'])
                        else:
                            key=ledger.store(capture(self.server.telemetry),['Read-only SQLite capture. Review applies to this snapshot only.'])
                    else:
                        key=payload['case']
                    data=ledger.open(key,budget)
            self.send(data)
        except (ValueError,TypeError,KeyError,IndexError,AttributeError,RecursionError,OSError,
                csv.Error,sqlite3.Error,zipfile.BadZipFile,zlib.error,OverflowError,RuntimeError,EOFError):
            error={'/api/import':'Check signal, table names, UTC timestamps, pseudonymous IDs and file limits.',
                   '/api/capture':'No readable batch. Start the separate producer or check the operator configuration.',
                   '/api/decision':'Check for a closed review or stale evidence. Revised bundles must match the original alert, partition and observation.'}
            self.send({'error':error.get(path,'Unable to read this snapshot. Check the source and budget.')},409 if path=='/api/decision' else 400)
