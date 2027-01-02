"""Loopback web client for Drishti. All investigation routes are read-only."""
import argparse
import sys
import json
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import parse_qs, urlsplit
from alerts import investigate_batch
from drishti import investigate,SCHEMA
from reviewer import Journal,offline
from intake import normalize
from routes import Workflow

ROOT = Path(__file__).resolve().parent
STATIC = {
    '/workbench.css': ('workbench.css','text/css; charset=utf-8'),
    '/review.js': ('review.js','text/javascript; charset=utf-8'),
    '/': ('index.html', 'text/html; charset=utf-8'),
    '/app.js': ('app.js', 'text/javascript; charset=utf-8'),
    '/optic.js': ('optic.js', 'text/javascript; charset=utf-8'),
    '/app.css': ('app.css', 'text/css; charset=utf-8'),
    '/optic.bin': ('optic.bin', 'application/octet-stream'),
    '/target.svg': ('target.svg', 'image/svg+xml'),
    '/layer.png': ('layer.png', 'image/png'),
    '/optic.png': ('optic.png', 'image/png'),
    '/Anton-Regular.ttf': ('Anton-Regular.ttf', 'font/ttf'),
}


def catalog(snapshot=None):
    cases = {}
    for parent in ('samples', 'sample_extensions'):
        root = ROOT / parent
        for signal in sorted(root.rglob('signal.json')):
            folder = signal.parent
            if root.resolve() in folder.resolve().parents and not folder.is_symlink():
                cases[folder.relative_to(root).as_posix()] = folder
    if snapshot:
        cases['external'] = Path(snapshot).resolve(strict=True)
    return cases


class Review(Workflow,BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, value, status=200, mime='application/json'):
        body = value if isinstance(value, bytes) else json.dumps(value).encode()
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store' if mime.startswith('application/json') else 'no-cache')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        port = self.server.server_port
        if self.headers.get('Host') not in (f'localhost:{port}', f'127.0.0.1:{port}'):
            return self.send({'error':'Loopback only'},403)
        try:
            url = urlsplit(self.path)
            query = parse_qs(url.query, max_num_fields=4)
            if url.path=='/api/recent':
                return self.send(self.server.journal.recent())
            if url.path in ('/api/package','/api/html'):
                d=self.server.journal.get(query['id'][0])
                if url.path=='/api/html':
                    return self.send(offline(d).encode(),mime='text/html; charset=utf-8')
                return self.send(d)
            if url.path=='/example.json':
                root=ROOT/'sample_extensions/sqlite/fanout'
                return self.send(normalize({k:json.loads((root/(k+'.json')).read_bytes()) for k in SCHEMA if (root/(k+'.json')).exists()}))
            budget = int(query.get('budget',['50'])[0])
            key = query.get('case',[self.server.initial])[0]
            cases = self.server.cases
            if not 3 <= budget <= 100 or key not in cases:
                raise ValueError()
            if url.path in STATIC:
                name, mime = STATIC[url.path]
                path = ROOT/'studio'/name
                if path.is_symlink() or path.resolve().parent != ROOT/'studio':
                    return self.send({'error':'Invalid resource'},404)
                return self.send(path.read_bytes(), mime=mime)
            if url.path == '/health':
                return self.send({'ready':True})
            if url.path == '/api/cases':
                return self.send({'cases':list(cases),'initial':self.server.initial})
            # The profiler in investigate() uses process-wide tracing.
            with self.server.engine_lock:
                if url.path == '/api/report':
                    data = investigate(cases[key],budget)
                elif url.path == '/api/recovery':
                    data = investigate_batch([cases['sqlite/'+k] for k in ('fanout','fanout','recovered')],budget)
                else:
                    return self.send({'error':'Unknown route'},404)
            self.send(data)
        except (ConnectionError, BrokenPipeError):
            pass
        except (OSError,ValueError,KeyError,TypeError,IndexError,RecursionError):
            self.send({'error':'Check the snapshot, case and read budget (3 to 100).'},400)


def create_server(port=8770,snapshot=None,telemetry=None,journal=None,model=None,sources=None):
    from sources import Sources
    configured=Sources(sources) if sources else None
    server = ThreadingHTTPServer(('127.0.0.1',port),Review)
    server.sources=configured
    server.cases = catalog(snapshot)
    server.telemetry=telemetry or ROOT/'demo.sqlite'
    db=Path(journal or ROOT/'reviews-v21.sqlite')
    if db.is_symlink() or db.exists() and db.stat().st_nlink!=1:
        server.server_close()
        raise ValueError('Use a private journal')
    db=db.resolve()
    if (configured and configured.protects(db)) or any(folder.resolve() in db.parents for folder in server.cases.values()) or db==Path(server.telemetry).resolve():
        server.server_close()
        raise ValueError('Keep review storage separate from evidence')
    server.journal=Journal(db,server.cases,model)
    server.engine_lock = Lock()
    server.initial = 'external' if snapshot else 'sqlite/fanout'
    return server


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot',type=Path)
    parser.add_argument('--port',type=int,default=8770)
    parser.add_argument('--open',action='store_true')
    group=parser.add_mutually_exclusive_group()
    group.add_argument('--telemetry',type=Path)
    group.add_argument('--sources',type=Path,help='Local operator manifest for read-only collection')
    parser.add_argument('--journal',type=Path)
    parser.add_argument('--model',help='Optional installed Ollama model tag on loopback')
    parser.add_argument('--model-calls', type=int, choices=(1, 2), default=2,
                        help='Maximum planning calls per investigation in this process')
    args = parser.parse_args()
    import advisor
    advisor.MAX_CALLS = args.model_calls
    with create_server(args.port,args.snapshot,args.telemetry,args.journal,args.model,args.sources) as http:
        if args.model:
            print('Loading local model (up to 45 seconds)...', file=sys.stderr, flush=True)
            if not advisor.warm_model(args.model):
                print('Model load unconfirmed. Planning will retry with symbolic fallback.', file=sys.stderr, flush=True)
        address = f'http://127.0.0.1:{http.server_port}/'
        print(f'Drishti   {address}   Ctrl+C to stop',flush=True)
        if args.open:
            webbrowser.open(address)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass
