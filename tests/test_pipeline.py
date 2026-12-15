import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from audit_ledger import audit, load_ledger
from evaluate import score
from generate_ledger import generate


class Benchmark(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = load_ledger(ROOT / "data/synthetic-ledger.csv")
        with (ROOT / "data/ground-truth.csv").open() as f:
            cls.truth = list(csv.DictReader(f))
        cls.flags = audit(cls.rows)

    def test_seed(self):
        with tempfile.TemporaryDirectory() as directory:
            for path in generate(out_dir=Path(directory)):
                self.assertEqual(path.read_bytes(), (ROOT / "data" / path.name).read_bytes())
        self.assertEqual(len(self.rows), 10008)
        self.assertEqual(len({t['anomaly_id'] for t in self.truth}), 20)
        self.assertEqual(len({t['entry_id'] for t in self.truth}), 28)

    def test_no_labels(self):
        # Remove category hints, preserve only equality of references.
        refs = {}
        clean = [dict(r, reference=str(refs.setdefault(r['reference'], len(refs))),
                      description='') for r in reversed(self.rows)]
        from unittest.mock import patch
        with patch('builtins.open', side_effect=AssertionError), patch.object(Path, 'open', side_effect=AssertionError):
            flags = audit(clean)
        self.assertEqual({(k, r['entry_id']) for k, rows in flags.items() for r in rows},
                         {(r['category'], r['entry_id']) for r in self.truth})

    def test_partial_pair_and_false_alarm(self):
        result = score(self.rows, self.truth[:2], {'duplicate_payment': [self.truth[0], self.rows[0]]})[-1]
        self.assertEqual([result[k] for k in ('tp','fp','fn','complete','precision','recall','f1')],
                         [1,1,1,0,0.5,0.5,0.5])

    def test_exports(self):
        scores = score(self.rows, self.truth, self.flags)
        self.assertEqual(scores, json.loads((ROOT / 'reports/metrics.json').read_text()))
        wb = load_workbook(ROOT / 'reports/exception-report.xlsx')
        self.assertEqual(list(wb['Summary'].values)[1:7], [tuple(r.values()) for r in scores])
        actual = list(wb['Exceptions'].values)[1:]
        self.assertEqual(len(actual), 28)
        self.assertEqual({(r[0],r[8]) for r in actual},
                         {(r['entry_id'],r['category']) for r in self.truth})
        self.assertEqual(scores[-1]['complete'], 20)

    def test_corrected_population(self):
        with tempfile.TemporaryDirectory() as directory:
            ledger, truth = generate(out_dir=Path(directory), rows_total=10000)
            rows = load_ledger(ledger)
            flags = audit(rows)
            with truth.open() as f:
                labels = list(csv.DictReader(f))
        self.assertEqual(len(rows), 10000)
        self.assertEqual({(k, r["entry_id"]) for k, items in flags.items() for r in items},
                         {(r["category"], r["entry_id"]) for r in labels})
        self.assertEqual(score(rows, labels, flags)[-1]["complete"], 20)
        wb = load_workbook(ROOT / "reports/exception-report-10000.xlsx")
        self.assertEqual(list(wb["Summary"].values)[1:7],
                         [tuple(m.values()) for m in score(rows, labels, flags)])
        self.assertEqual(list(wb["Exceptions"].values)[1:],
                         [(r["entry_id"], r["line"], r["posting_date"], r["account_code"],
                           r["amount"], r["preparer"], r["vendor"] or None, r["reference"],
                           k, r.get("robust_z"), r.get("counterpart_entry_id"))
                          for k, r in sorted(((k, r) for k, items in flags.items() for r in items),
                                             key=lambda pair: pair[1]["line"])])
