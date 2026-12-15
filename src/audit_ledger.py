"""Run the standalone rules, then evaluate and export synthetic results."""
from __future__ import annotations

import argparse
import json
import csv
import statistics
from collections import defaultdict
from datetime import date
from pathlib import Path

from evaluate import score

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

# Rule thresholds. round_amount_threshold mirrors the project analysis policy.
ROUND_THRESHOLD = 1000.0
UNUSUAL_Z = 3.5          # robust z-score vs account peers (median/MAD)
UNUSUAL_MIN_PEERS = 8    # below this an account cannot be judged
REVERSAL_WINDOW_DAYS = 30


def load_ledger(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        rows = []
        for line, raw in enumerate(csv.DictReader(f), 2):
            rows.append({**raw, "amount": float(raw["amount"]), "line": line})
        return rows


def _median_mad(values: list[float]):
    median = statistics.median(values)
    mad = statistics.median([abs(v - median) for v in values])
    return median, mad


def audit(rows: list[dict]) -> dict[str, list[dict]]:
    """Return {category: [row, ...]} flags. Keys match generator categories."""
    flags: dict[str, list[dict]] = defaultdict(list)
    seen: dict[tuple, list[dict]] = defaultdict(list)
    by_acct: dict[str, list[float]] = defaultdict(list)
    signed_by_key: dict[tuple, list[dict]] = defaultdict(list)

    for row in rows:
        key = (row["vendor"] or "", row["account_code"], round(row["amount"], 2), row["reference"])
        seen[key].append(row)
        by_acct[row["account_code"]].append(abs(row["amount"]))
        if row["amount"]:
            signed_by_key[(row["account_code"], round(abs(row["amount"]), 2))].append(row)

    for group in seen.values():
        if len(group) > 1:
            for row in group:
                flags["duplicate_payment"].append(row)

    for account, values in by_acct.items():
        if len(values) < UNUSUAL_MIN_PEERS:
            continue
        median, mad = _median_mad(values)
        scale = 1.4826 * mad
        if not scale:
            continue
        for row in rows:
            if row["account_code"] != account:
                continue
            z = abs(abs(row["amount"]) - median) / scale
            if z >= UNUSUAL_Z:
                flags["unusual_journal_entry"].append({**row, "robust_z": round(z, 2)})

    for row in rows:
        amount = abs(row["amount"])
        if amount and amount >= ROUND_THRESHOLD and amount % 1000 == 0:
            flags["round_amount"].append(row)
        posted = date.fromisoformat(row["posting_date"])
        if posted.weekday() >= 5:
            flags["weekend_posting"].append(row)

    for group in signed_by_key.values():
        positives = [r for r in group if r["amount"] > 0]
        negatives = [r for r in group if r["amount"] < 0]
        for pos, neg in ((p, n) for p in positives for n in negatives):
            if abs((date.fromisoformat(neg["posting_date"]) - date.fromisoformat(pos["posting_date"])).days) <= REVERSAL_WINDOW_DAYS:
                # Flag both legs: the exception is the pair, not just the negative.
                flags["suspicious_reversal"].append({**pos, "counterpart_entry_id": neg["entry_id"]})
                flags["suspicious_reversal"].append({**neg, "counterpart_entry_id": pos["entry_id"]})

    # One flag per entry per category, sorted by ledger line.
    return {k: sorted({(r["entry_id"], r["line"]): r for r in v}.values(), key=lambda r: r["line"]) for k, v in flags.items()}


def dedupe(flagged: list[dict]) -> list[dict]:
    """One flag per entry: keep first line, merge reasons across categories later."""
    seen, out = set(), []
    for row in flagged:
        if row["entry_id"] in seen:
            continue
        seen.add(row["entry_id"])
        out.append(row)
    return out


def write_excel(out: Path, flags: dict[str, list[dict]], report: list[dict]) -> Path:
    from openpyxl import Workbook
    from openpyxl.styles import Font
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    summary = wb.active
    summary.title = "Summary"
    summary.append(list(report[0]))
    for metric in report:
        summary.append(list(metric.values()))
    for i in range(1, 11):
        summary.column_dimensions[get_column_letter(i)].width = 28 if i == 1 else 14
    for cells in summary.iter_rows(min_row=2, min_col=8):
        for cell in cells:
            cell.number_format = '0.0%'
    summary.append([])
    summary.append(['Complete events', 'All entries flagged by the intended rule'])
    summary.append(['TP / FP / FN', 'Distinct entries compared with planted labels'])
    summary.append(['Scope', 'Seeded synthetic ledger only'])
    summary.freeze_panes = "B2"

    exceptions = wb.create_sheet("Exceptions")
    headers = ["entry_id", "line", "posting_date", "account_code", "amount", "preparer", "vendor", "reference",
               "categories", "robust_z", "counterpart_entry_id"]
    exceptions.append(headers)
    for cell in exceptions[1]:
        cell.font = Font(bold=True)
    merged: dict[str, dict] = {}
    for cat, flagged in flags.items():
        for row in dedupe(flagged):
            slot = merged.setdefault(row["entry_id"], {**row, "categories": []})
            slot["categories"].append(cat)
            for extra in ("robust_z", "counterpart_entry_id"):
                if extra in row and extra not in slot:
                    slot[extra] = row[extra]
    for slot in sorted(merged.values(), key=lambda r: (r["line"], r["entry_id"])):
        exceptions.append([slot["entry_id"], slot["line"], slot["posting_date"], slot["account_code"],
                           slot["amount"], slot["preparer"], slot["vendor"], slot["reference"],
                           ";".join(sorted(slot["categories"])), slot.get("robust_z", ""), slot.get("counterpart_entry_id", "")])
    exceptions.freeze_panes = "A2"
    exceptions.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{exceptions.max_row}"
    for i, width in enumerate((12, 8, 12, 13, 12, 10, 20, 14, 45, 9, 20), 1):
        exceptions.column_dimensions[get_column_letter(i)].width = width

    out.parent.mkdir(parents=True, exist_ok=True)
    from openpyxl.styles import PatternFill
    for sheet in wb:
        sheet.sheet_view.showGridLines = False
        sheet.row_dimensions[1].height = 24
        for cell in sheet[1]:
            cell.fill = PatternFill("solid", fgColor="153650")
            cell.font = Font(bold=True, color="FFFFFF")
        for cells in sheet.iter_rows(min_row=2):
            if cells[0].row % 2 == 0:
                for cell in cells:
                    cell.fill = PatternFill("solid", fgColor="E6F5F3")
    for cell in exceptions["E"][1:]:
        cell.number_format = '#,##0.00'
    wb.save(out)
    return out


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ledger", default=str(DATA / "synthetic-ledger.csv"))
    p.add_argument("--truth", default=str(DATA / "ground-truth.csv"))
    p.add_argument("--out", default=str(ROOT / "reports" / "exception-report.xlsx"))
    args = p.parse_args()

    rows = load_ledger(Path(args.ledger))
    flags = audit(rows)
    with Path(args.truth).open(newline="", encoding="utf-8") as f:
        truth = list(csv.DictReader(f))
    report = score(rows, truth, flags)
    out = write_excel(Path(args.out), flags, report)
    out.with_name("metrics.json").write_text(json.dumps(report, indent=2) + "\n")
    print(report[-1])


if __name__ == "__main__":
    main()
