"""Offline dashboard checks. Node is optional and only used for the JS smoke test."""
import base64
import hashlib
import shutil
import subprocess
import unittest
from html.parser import HTMLParser
from pathlib import Path

from drishti import investigate
from render import render, _JS, _CSS


class Inspect(HTMLParser):
    def __init__(self, body):
        super().__init__()
        self.ids, self.links, self.tags = [], [], []
        self.feed(body)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        props = dict(attrs)
        if 'id' in props:
            self.ids.append(props['id'])
        if 'href' in props:
            self.links.append(props['href'])


class TestPanel(unittest.TestCase):
    def test_every_reference_and_section(self):
        for folder in sorted(Path('samples').iterdir()):
            with self.subTest(folder=folder.name):
                report = investigate(folder)
                page = Inspect(render(report))
                self.assertEqual(len(page.ids), len(set(page.ids)))
                self.assertTrue(set(report['evidence']) <= set(page.ids))
                self.assertTrue(all(link.startswith('#') and link[1:] in page.ids for link in page.links))
                self.assertEqual(page.tags.count('script'),1)
                self.assertIn('select',page.tags)

    def test_injection_and_hash_policy(self):
        report = investigate('samples/12')
        attack = '"></script><img src=x onerror=alert(1)>'
        report['summary'] = attack
        report['hypotheses'][0].update(verdict=attack,mechanism=attack)
        report['trace'][0].update(tool=attack,planner={attack:attack})
        body = render(report)
        self.assertNotIn('img', Inspect(body).tags)
        self.assertNotIn(attack,body)
        self.assertIn("default-src 'none'",body)
        for content in (_JS, _CSS):
            digest = base64.b64encode(hashlib.sha256(content.encode()).digest()).decode()
            self.assertIn("'sha256-"+digest+"'",body)
            self.assertIn('>'+content+'<',body)
        report['evidence'][attack] = {}
        with self.assertRaises(ValueError):
            render(report)

    @unittest.skipUnless(shutil.which('node'),'Optional JS harness needs Node')
    def test_filter_reset_and_evidence_navigation(self):
        harness = """
const assert = require('node:assert/strict');
const element=()=>({value:'',addEventListener(name,f){this[name]=f;}});
const rows=['logs','runs'].map(group=>({dataset:{group},textContent:group+' / asset',scrollIntoView(){},focus(){this.focused=true;}}));
const controls={input:element(),select:element(),button:element(),output:{}};
const panel={id:'evidence',querySelector:k=>controls[k],querySelectorAll:()=>rows};
const document={...element(),querySelectorAll:()=>[panel],getElementById:id=>id==='E1'?rows[0]:null,documentElement:{classList:{add(){}}}};
const location={hash:''},window=element();
"""
        checks = """
controls.select.value='runs'; controls.select.change();
assert.equal(rows[0].hidden,true);
assert.equal(controls.output.textContent,'1 of 2');
controls.input.value='none'; controls.input.input();
assert.equal(controls.output.textContent,'0 of 2');
location.hash='#E1';window.hashchange();
assert.equal(rows[0].focused,true);
assert.equal(controls.output.textContent,'2 of 2');
controls.input.value='LOGS';controls.input.input();assert.equal(rows[1].hidden,true);
controls.button.click();assert.equal(rows[1].hidden,false);
"""
        subprocess.run(['node','-e',harness+_JS+checks],check=True,timeout=10)
