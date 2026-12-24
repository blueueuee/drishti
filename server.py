"""Local review server. Only preselected snapshots are addressable."""
import argparse
import webbrowser
from threading import Lock
import json
from html import escape
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from drishti import investigate
from render import render
from alerts import investigate_batch

ROOT=Path(__file__).resolve().parent


def catalog(snapshot=None):
    cases={}
    for parent in ('samples','sample_extensions'):
        root=ROOT/parent
        for signal in sorted(root.rglob('signal.json')):
            folder=signal.parent
            if root.resolve() in folder.resolve().parents and not folder.is_symlink():
                cases[folder.relative_to(root).as_posix()]=folder
    if snapshot:
        cases['external']=Path(snapshot).resolve(strict=True)
    return cases


class Review(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def respond(self,body,kind='text/html',status=200):
        data=body.encode('utf8')
        self.send_response(status)
        self.send_header('Content-Type',kind+'; charset=utf-8')
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Referrer-Policy','no-referrer')
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        port=self.server.server_port
        if self.headers.get('Host') not in {f'localhost:{port}',f'127.0.0.1:{port}'}:
            return self.respond('Local access only','text/plain',403)
        try:
            u=urlsplit(self.path)
            if u.path=='/health':
                return self.respond('{"ready":true}','application/json')
            if u.path not in ('/','/api/report','/api/recovery'):
                return self.respond('Unknown route','text/plain',404)
            q=parse_qs(u.query,max_num_fields=3)
            key=q.get('case',[self.server.initial])[0]
            limit=int(q.get('budget',['50'])[0])
            if u.path=='/api/recovery':
                with self.server.engine_lock:
                    batch=investigate_batch([self.server.cases['sqlite/'+v]
                        for v in ('fanout','fanout','recovered')],budget=limit)
                return self.respond(json.dumps(batch,indent=2),'application/json')
            with self.server.engine_lock:
                report=investigate(self.server.cases[key],limit)
            if u.path=='/api/report':
                return self.respond(json.dumps(report,indent=2),'application/json')
            options=''.join(f'<option value="{escape(k)}" {"selected" if k==key else ""}>{escape(k)}</option>'
                            for k in self.server.cases)
            controls=(f'<nav><label>Incident <select id="case">{options}</select></label>'
                      f'<label>Read budget <input id="budget" type="number" min="3" max="100" value="{limit}"></label>'
                      '<button id="run">Investigate</button>'
                      f'<a href="/api/report?case={escape(key)}&amp;budget={limit}">JSON</a>'
                      '<a href="/api/recovery">Recovery demo</a></nav>')
            self.respond(render(report).replace('</header>','</header>'+controls,1))
        except (OSError,ValueError,KeyError,TypeError,IndexError,RecursionError):
            self.respond('Invalid snapshot, unknown incident or read budget outside 3 to 100.','text/plain',400)


def create_server(port=8765,snapshot=None):
    http=ThreadingHTTPServer(('127.0.0.1',port),Review)
    http.engine_lock=Lock()
    http.cases=catalog(snapshot)
    http.initial='external' if snapshot else 'sqlite/fanout'
    return http


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot',type=Path,help='Trusted normalized snapshot directory, reread on each request')
    parser.add_argument('--port',type=int,default=8765)
    parser.add_argument('--open',action='store_true',help='Open the browser after binding the local port')
    args=parser.parse_args()
    with create_server(args.port,args.snapshot) as http:
        print(f'Drishti at http://127.0.0.1:{http.server_port}/  |  Ctrl+C to stop',flush=True)
        if args.open:
            webbrowser.open(f'http://127.0.0.1:{http.server_port}/')
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass

