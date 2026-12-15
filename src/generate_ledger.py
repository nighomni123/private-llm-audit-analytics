"""Reproduce the 64K or 128K population with 28 rows representing 20 events."""
from __future__ import annotations

import argparse
import csv
import random
from datetime import date, timedelta
from pathlib import Path

CATEGORIES = ("duplicate_payment", "unusual_journal_entry", "round_amount", "weekend_posting", "suspicious_reversal")
ACCOUNTS = ("1000", "1100", "5000", "5100", "6200", "6300", "2000", "2100")
VENDORS = ("Acme Supplies", "Northwind Traders", "Contoso Ltd", "Fabrikam Inc", "Initech", "Globex Corp")
PREPARERS = ("U001", "U002", "U003", "U004", "U005")
DESCS = ("Invoice payment", "Accrual entry", "Expense reimbursement", "Client receipt",
         "Bank transfer", "Petty cash", "Payroll posting", "Supplier settlement")
FIELDS = ["entry_id", "posting_date", "account_code", "description", "amount", "preparer", "vendor", "reference"]


def _weekday_date(rng: random.Random, start: date, end: date) -> date:
    """Random date in range (weekdays allowed; caller may force weekends)."""
    return start + timedelta(days=rng.randrange((end - start).days + 1))


def _business_day(rng: random.Random, start: date, end: date) -> date:
    """Random date in range, pushed forward onto Monday if it lands on a weekend."""
    d = _weekday_date(rng, start, end)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d


def generate(seed: int = 42, out_dir: Path | None = None, *, rows_total: int = 10008) -> tuple[Path, Path]:
    rng = random.Random(seed)
    start, end = date(2025, 1, 1), date(2025, 12, 31)
    rows: list[dict] = []

    def add(row: dict) -> dict:
        row["entry_id"] = f"JE{len(rows):06d}"
        rows.append(row)
        return row

    if rows_total < 28:
        raise ValueError("Need at least 28 rows")
    n_base = rows_total - 28
    for i in range(n_base):
        # Business days only: a Saturday posting is then genuinely anomalous,
        # not the expected pattern of a uniform calendar.
        posted = _business_day(rng, start, end)
        amount = round(rng.uniform(50, 9_500), 2)
        if rng.random() < 0.04:  # occasional negative
            amount = -amount
        add({
            "posting_date": posted.isoformat(),
            "account_code": rng.choice(ACCOUNTS),
            "description": rng.choice(DESCS),
            "amount": amount,
            "preparer": rng.choice(PREPARERS),
            "vendor": rng.choice(VENDORS),
            "reference": f"REF{i:05d}",
        })

    # ---- anomaly 1: duplicate payments (same vendor+amount+reference re-posted) ----
    # Both legs form ONE anomaly; truth is derived from the REFDUP prefix below.
    for i in range(4):
        posted = _business_day(rng, start, end)
        amount = round(rng.uniform(500, 9_000), 2)
        vendor, reference = VENDORS[i], f"REFDUP{i:05d}"
        add({"posting_date": posted.isoformat(), "account_code": "5100", "description": "Invoice payment",
             "amount": amount, "preparer": rng.choice(PREPARERS), "vendor": vendor, "reference": reference})
        add({"posting_date": _business_day(rng, start, end).isoformat(),
             "account_code": "5100", "description": "Invoice payment", "amount": amount,
             "preparer": rng.choice(PREPARERS), "vendor": vendor, "reference": reference})

    # ---- anomaly 2: unusual journal entries (robust-z outliers vs account peers) ----
    for i in range(4):
        account = ACCOUNTS[i]
        # Uniform baseline (median ~4.7k, MAD scale ~3.5k) needs ~4x the peer median
        # to clear the z >= 3.5 gate; 8-15x keeps all four safely above it.
        add({"posting_date": _business_day(rng, start, end).isoformat(), "account_code": account,
             "description": "One-off correction",
             "amount": round(rng.uniform(8_000, 20_000) * rng.uniform(3.5, 8), 2),
             "preparer": rng.choice(PREPARERS), "vendor": "", "reference": f"REFUN{i:05d}"})

    # ---- anomaly 3: round amounts (>= 1000 and exact multiple of 1000) ----
    for i in range(4):
        add({"posting_date": _business_day(rng, start, end).isoformat(), "account_code": rng.choice(ACCOUNTS),
             "description": "Provision transfer", "amount": float(rng.randrange(2, 10) * 1000),
             "preparer": rng.choice(PREPARERS), "vendor": "", "reference": f"REFRND{i:05d}"})

    # ---- anomaly 4: weekend postings (forced Sat/Sun) ----
    for i in range(4):
        # Pick the weekend day directly; pushing a random date over can overshoot
        # past Sunday back onto a weekday.
        weekend = start + timedelta(days=rng.randrange((end - start).days + 1))
        while weekend.weekday() < 5:
            weekend += timedelta(days=1)
        add({"posting_date": weekend.isoformat(), "account_code": rng.choice(ACCOUNTS),
             "description": "Manual weekend adjustment", "amount": round(rng.uniform(100, 5_000), 2),
             "preparer": "U005", "vendor": "", "reference": f"REFWK{i:05d}"})

    # ---- anomaly 5: suspicious reversals (opposite sign, same account+amount, <= 30 days apart) ----
    # Both legs form ONE anomaly: a reversal is only suspicious because its
    # counterpart exists, and the rule keys on sign+account+amount, so the
    # original leg must be embedded too or precision suffers.
    for i in range(4):
        account, amount = ACCOUNTS[3 + i], round(rng.uniform(2_000, 8_000), 2)
        posted = _business_day(rng, start, end)
        add({"posting_date": posted.isoformat(), "account_code": account, "description": "Reversal",
             "amount": -amount, "preparer": rng.choice(PREPARERS), "vendor": "", "reference": f"REFREV{i:05d}"})
        rev_date = posted + timedelta(days=rng.randrange(1, 30))
        while rev_date.weekday() >= 5:
            rev_date += timedelta(days=1)
        add({"posting_date": rev_date.isoformat(), "account_code": account, "description": "Original posting",
             "amount": amount, "preparer": rng.choice(PREPARERS), "vendor": "", "reference": f"REFREV{i:05d}"})

    # ---- ground truth: 20 anomalies (pairs share one anomaly_id), derived from refs ----
    category_by_prefix = {"REFDUP": "duplicate_payment", "REFUN": "unusual_journal_entry",
                          "REFRND": "round_amount", "REFWK": "weekend_posting", "REFREV": "suspicious_reversal"}
    groups: dict[str, list[str]] = {}
    for row in rows:
        for prefix in category_by_prefix:
            if row["reference"].startswith(prefix):
                groups.setdefault(row["reference"], []).append(row["entry_id"])
    truth: list[dict] = []
    for anomaly_id, (reference, entry_ids) in enumerate(sorted(groups.items()), start=1):
        category = next(cat for prefix, cat in category_by_prefix.items() if reference.startswith(prefix))
        for entry_id in entry_ids:
            truth.append({"anomaly_id": f"A{anomaly_id:02d}", "entry_id": entry_id, "category": category})

    out_dir = out_dir or Path(__file__).resolve().parent.parent / "data"
    out_dir.mkdir(parents=True, exist_ok=True)
    ledger, truth_path = out_dir / "synthetic-ledger.csv", out_dir / "ground-truth.csv"
    with ledger.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
    with truth_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["anomaly_id", "entry_id", "category"]); w.writeheader(); w.writerows(truth)
    return ledger, truth_path


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rows", type=int, default=10008)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out-dir", default=None)
    args = p.parse_args()
    ledger, truth = generate(args.seed, Path(args.out_dir) if args.out_dir else None, rows_total=args.rows)
    print(f"ledger={ledger}\ntruth={truth}")


if __name__ == "__main__":
    main()
