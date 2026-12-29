"""End-to-end privacy regressions across local input and export boundaries."""
import base64
import json
import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from adapters import normalize as normalize_provider
from intake import capture, normalize, parse, safe_notes, write_snapshot
from pipeline import execute
from privacy import mask_identifier, mask_record
from render import render
from reviewer import Journal, offline, package


def upload(batch):
    data = base64.b64encode(json.dumps(batch).encode()).decode()
    return parse([dict(name='batch.json', data=data)])


class PrivacyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.names = ('Alice.Example', 'Jane_Doe', 'Patel', 'AliceBob', 'api_key_ExAmPle934afgjkl012',
                      'benjamin-woods', 'alan.turing', 'RaviKumar', 'A1Bn2cD3e4F5g6H7')
        self.batch = execute('fanout', size=37)
        # Consistently rename an entire path without changing the observed data.
        for source, rows in self.batch.items():
            for row in ([rows] if source == 'signal' else rows):
                for k in ('asset', 'src', 'dst'):
                    if k in row:
                        row[k] = dict(zip(('transform', 'report', 'ingest'), self.names))[row[k]]
                for k in ('run', 'src_run', 'dst_run'):
                    if row.get(k) == 't1':
                        row[k] = self.names[4]
                for k, name in zip(('partition', 'version', 'revision'), self.names[5:8]):
                    if k in row:
                        row[k] = name
        self.batch['signal'].update(alerts=[self.names[3], self.names[3], self.names[8]],
                                    text='Private patient label ' + self.names[1])

    def check_private(self, *things):
        for thing in things:
            data = thing if type(thing) is bytes else json.dumps(thing).encode()
            for name in self.names:
                self.assertNotIn(name.encode(), data)

    def check_package(self, data):
        self.assertEqual(data['status'], 'diagnosed')
        self.assertEqual(data['classes'], ['F3'])
        self.assertEqual(data['duplicate_alerts'], 1)
        self.assertEqual(data['recommendation']['plans'][0]['asset'], mask_identifier(self.names[0]))
        self.assertEqual(data['recommendation']['plans'][0]['run'], mask_identifier(self.names[4]))
        self.check_private(data, offline(data), render(data))

    def test_direct_snapshot_and_model(self):
        path = self.root / 'input'
        path.mkdir()
        # Bypass upload and helpers to exercise the bounded reader directly.
        for key, value in self.batch.items():
            (path / (key + '.json')).write_text(json.dumps(value))
        with patch('http.client.HTTPConnection') as connection:
            connection.return_value.getresponse.return_value.status = 503
            result = package(path, model='demo:1')
            self.check_package(result)
            self.assertTrue(connection.return_value.request.called)
            self.check_private(str(connection.return_value.request.call_args_list))

    def test_journal_and_reinvestigation(self):
        db = self.root / 'reviews.sqlite'
        journal = Journal(db, {})
        tables, notes = upload(self.batch)
        self.check_private(tables, notes)
        self.assertEqual(tables, normalize(tables))
        key = journal.store(tables, notes + [self.names[0]])
        first = journal.open(key, 3)
        report = journal.decide(first['package_id'], 'RETURNED', 'Reviewer A', 'Increase budget',
                                50, (tables, notes + [self.names[1]]))
        self.check_package(report)
        approved = journal.decide(report['package_id'], 'APPROVED', 'Reviewer B', 'Evidence reviewed')
        self.assertFalse(approved['approval']['applied'])
        self.check_private(db.read_bytes(), approved, journal.recent())

    def test_live_capture(self):
        path = self.root / 'telemetry.sqlite'
        with closing(sqlite3.connect(path)) as db, db:
            db.execute('CREATE TABLE telemetry(id INTEGER PRIMARY KEY, payload TEXT)')
            db.execute('INSERT INTO telemetry(payload) VALUES (?)', (json.dumps(self.batch),))
        before = path.read_bytes()
        tables = capture(path)
        self.check_private(tables)
        self.assertEqual(before, path.read_bytes())
        write_snapshot(self.root, tables)
        self.check_package(package(self.root))

    def test_unknown_field_and_notes(self):
        sample = self.batch['profiles'][0]
        self.batch['profiles'].extend([dict(sample, field='alicemiller_' + key, value=value)
                                       for key, value in [('actual', 9), ('limit', 7)]])
        self.batch['logs'].append(dict(sample, field='mobile', value=9998887776))
        tables, notes = upload(self.batch)
        self.check_private(tables, notes)
        self.assertNotIn('alicemiller', json.dumps((tables, notes)))
        self.assertNotIn('9998887776', json.dumps((tables, notes)))
        self.assertTrue(any('exceeded its limit' in line for line in notes))
        self.assertTrue(all(x['value'] is None for x in tables['profiles'][-2:]))
        self.assertNotIn('measured 9', json.dumps(notes))
        self.assertEqual(safe_notes(notes + ['Join present. Alice.Example', 'Alice.Example']), notes)

    def test_optional_key_and_idempotence(self):
        name = 'Arbitrary_Label'
        with patch.dict(os.environ, {'DRISHTI_ALIAS_KEY': 'local sample key one'}):
            alias = mask_identifier(name)
            self.assertEqual(alias, mask_identifier(alias))
            self.assertEqual(alias, mask_identifier(name))
            self.assertNotIn(name, alias)
        with patch.dict(os.environ, {'DRISHTI_ALIAS_KEY': 'another local sample key'}):
            self.assertNotEqual(alias, mask_identifier(name))

    def test_provider_binding(self):
        source = self.root / 'provider'
        source.mkdir()
        destination = self.root / 'normalized'
        scope = dict(asset=self.names[0], partition=self.names[1], run=self.names[4])
        match = dict(task_id='extract', dag_id='daily', dag_run_id='tenant', try_number=1, map_index=-1)
        finish = '2026-12-19T12:00:00Z'
        data = dict(bindings=[dict(scope, source='airflow', match=match, version=self.names[3])],
                    airflow=[dict(match, state='failed', end_date=finish, duration=40)],
                    signal=dict(asset=scope['asset'], partition=scope['partition'], kind='volume'),
                    edges=[], metrics=[], manifests=[dict(scope, time=finish)])
        for name, rows in data.items():
            (source / (name + '.json')).write_text(json.dumps(rows))
        normalize_provider(source, destination)
        for output in destination.iterdir():
            self.check_private(output.read_bytes())

    def test_reject_contact_ids(self):
        for bad in ('example@invalid.org', '9998887776', '999-888-7776', 'ghp_abcd', 'AKIAEXAMPLE'):
            with self.subTest(identifier=bad), self.assertRaises(ValueError):
                upload(dict(signal=dict(asset=bad, partition='p1')))

    def test_ambiguous_identifiers_are_rejected(self):
        self.batch['metrics'][-1]['asset'] = mask_identifier(self.names[1])
        with self.assertRaisesRegex(ValueError, 'Ambiguous'):
            normalize(self.batch)
        for key, value in self.batch.items():
            (self.root / (key + '.json')).write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError, 'Ambiguous'):
            package(self.root)

    def test_typed_metrics_are_correlated_after_masking(self):
        name = self.names[0]
        time = '2026-12-21T08:42:00Z'
        tables, notes = parse([
            dict(name='signal.csv', data=base64.b64encode(
                f'asset,partition,kind,metric_id\n{self.names[1]},p1,metric,{name}'.encode()).decode()),
            dict(name='metrics.csv', data=base64.b64encode(
                ('asset,partition,time,critical,metric_id,observed,comparison,limit,unit\n'
                 f'{self.names[1]},p1,{time},true,{name},0.7,max,0.5,fraction').encode()).decode())])
        self.check_private(tables, notes)
        self.assertEqual(tables['signal']['metric_id'], tables['metrics'][0]['metric_id'])
        self.assertEqual(tables['metrics'][0]['observed'], 0.7)
        self.assertEqual(tables['metrics'][0]['limit'], 0.5)
        self.assertEqual(normalize(tables), tables)


    def test_metadata_aliases(self):
        data = dict(repository_id=self.names[1], file_id=self.names[2], revision=self.names[4])
        clean = mask_record('code', data)
        self.check_private(clean)
        self.assertEqual(clean, mask_record('code', clean))
        self.assertEqual(len(set(clean.values())), 3)
        self.assertEqual(clean['revision'], mask_identifier(data['revision']))

    def test_small_unmapped_values_are_withheld(self):
        sample = self.batch['profiles'][0]
        self.batch['profiles'].extend([dict(sample, field='external_identifier_' + key, value=value)
                                       for key, value in [('actual', 428291), ('expected', 181718)]])
        tables, notes = upload(self.batch)
        self.assertTrue(any('differed from its expected value' in n for n in notes))
        for value in ('428291', '181718', 'external_identifier'):
            self.assertNotIn(value, json.dumps((tables, notes)))
        write_snapshot(self.root, self.batch)
        self.check_private(*(f.read_bytes() for f in self.root.iterdir()))


    def test_pre_upgrade_journal_cannot_republish_private_reviews(self):
        db = self.root / 'legacy.sqlite'
        with closing(sqlite3.connect(db)) as con, con:
            con.execute('CREATE TABLE reviews(id TEXT PRIMARY KEY, source TEXT, body TEXT)')
            con.execute('INSERT INTO reviews VALUES (?,?,?)', ('old', 'legacy', self.names[0]))
        before = db.read_bytes()
        with self.assertRaises(ValueError):
            Journal(db, {})
        self.assertEqual(before, db.read_bytes())

    def test_context_metadata_upload(self):
        for row in self.batch['code']:
            row.update(repository_id=self.names[0], file_id=self.names[3],
                       inspection='changed', structure='join', origin='git', binding=1)
        tables, notes = upload(self.batch)
        self.check_private(tables, notes)
        for row in tables['code']:
            self.assertEqual(row['repository_id'], mask_identifier(self.names[0]))
            self.assertEqual(row['file_id'], mask_identifier(self.names[3]))
        write_snapshot(self.root, tables)
        self.check_package(package(self.root))

    def test_http_import_and_exports(self):
        from server import create_server
        import threading
        from urllib.request import Request, urlopen
        with create_server(0, journal=self.root / 'http.sqlite') as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            origin = f'http://127.0.0.1:{server.server_port}'
            def call(path, payload=None):
                req = Request(origin + path, data=json.dumps(payload).encode() if payload else None,
                              headers={'Origin': origin, 'X-Drishti': 'review', 'Content-Type': 'application/json'})
                with urlopen(req, timeout=4) as response:
                    return response.read()
            try:
                payload = base64.b64encode(json.dumps(self.batch).encode()).decode()
                output = json.loads(call('/api/import', dict(files=[dict(name='Alice.Example.json', data=payload)])))
                self.check_package(output)
                for endpoint in ('/api/html?id=', '/api/package?id='):
                    self.check_private(call(endpoint + output['package_id']))
                self.check_private(call('/api/recent'))
            finally:
                server.shutdown()
                thread.join()

    def test_named_jsonl_roundtrip(self):
        files = []
        for key, rows in self.batch.items():
            records = [rows] if key == 'signal' else rows
            payload = '\n'.join(json.dumps(row) for row in records).encode()
            files.append(dict(name=key + '.jsonl', data=base64.b64encode(payload).decode()))
        tables, notes = parse(files)
        self.assertEqual(tables, normalize(self.batch))
        self.check_private(tables, notes)
        self.assertEqual(tables['edges'], normalize(self.batch)['edges'])
