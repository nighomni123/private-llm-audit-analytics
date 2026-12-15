"""Score distinct entries and fully covered events separately."""
from collections import defaultdict


def score(rows, truth, flags):
    universe = {r["entry_id"] for r in rows}
    if len(universe) != len(rows):
        raise ValueError("Repeated entry IDs")
    events = defaultdict(set)
    for r in truth:
        events[r["category"], r["anomaly_id"]].add(r["entry_id"])
    predictions = {k: {r["entry_id"] for r in v} for k, v in flags.items()}
    if any(ids - universe for ids in [*events.values(), *predictions.values()]):
        raise ValueError("Unknown entry ID")
    categories = sorted({k for k, _ in events} | predictions.keys())
    result = []
    for category in categories + ["OVERALL"]:
        groups = [(k, ids) for (k, _), ids in events.items()
                  if category == "OVERALL" or category == k]
        expected = set().union(*(ids for _, ids in groups))
        actual = (set().union(*predictions.values()) if category == "OVERALL"
                  else predictions.get(category, set()))
        tp = len(actual & expected)
        fp, fn = len(actual - expected), len(expected - actual)
        found = sum(ids <= predictions.get(k, set()) for k, ids in groups)
        result.append(dict(category=category, events=len(groups), complete=found,
                           flagged=len(actual), tp=tp, fp=fp, fn=fn,
                           precision=tp / len(actual) if actual else None,
                           recall=tp / len(expected) if expected else None,
                           f1=2*tp/(2*tp+fp+fn) if expected or actual else None))
    return result
