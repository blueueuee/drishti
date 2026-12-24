import unittest
from audit_eval import check, compare, summarize, probes, sqlite_trials, ABSTAIN, FOUND


class Audit(unittest.TestCase):
    def test_precision_and_run_scope(self):
        report = dict(usage=dict(tool_calls=3,elapsed_ms=12,cpu_ms=5,peak_python_bytes=100,
                                 tokens=0,model_invocations=1,external_calls=0),
                      status=FOUND,confidence='medium')
        scope = dict(run='try1',asset='x',partition='t')
        report['evidence'] = {str(i):dict(source=s,**scope)
                              for i,s in enumerate(['runs','manifests','effects','logs'])}
        report['hypotheses'] = [dict(verdict='supported',rule='F8b',refs=list(report['evidence']),**scope)]
        row = check(FOUND, {('F8b','x','try1')}, report)
        self.assertEqual(row['exact'],1)
        self.assertEqual(row['unsupported'],0)
        wrong_run = check(FOUND, {('F8b','x','try2')},report)
        self.assertEqual(wrong_run['localized'],0)
        self.assertEqual(wrong_run['unsupported'],1)
        wrong_rule = check(FOUND, {('F8','x','try1')},report)
        self.assertEqual(wrong_rule['localized'],1)
        self.assertEqual(wrong_rule['correct'],0)
        self.assertEqual(summarize([wrong_run,row])['precision'],0.5)
        report['evidence']['2']['run'] = 'try2'
        self.assertEqual(check(FOUND,{('F8b','x','try1')},report)['ungrounded'],1)
        report.update(status=ABSTAIN,hypotheses=[])
        abstain = summarize([check(ABSTAIN,set(),report)])
        self.assertIsNone(abstain['precision'])
        self.assertEqual(abstain['appropriate_abstention'],1)

    def test_full_budget(self):
        for suite in (probes, sqlite_trials):
            with self.subTest(suite=suite.__name__):
                row, = compare(list(suite()), (50,), ('adaptive',))
                self.assertEqual(row['failures'],[])
                self.assertEqual(row['external_calls'],0)
                self.assertEqual(row['false_clearance'],0)

    def test_exhaustion_never_earns_precision(self):
        for row in compare(list(probes())[:1],(3,)):
            self.assertEqual(row['reads'],3)
            self.assertEqual(row['claims'],0)
            self.assertIsNone(row['precision'])
            self.assertEqual(row['recall'],0)
