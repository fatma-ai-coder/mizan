"""Score Mizan on a labeled CSV. Used by evaluate.py AND the app, so the
numbers on screen are always the real, current numbers."""
import csv
from pathlib import Path

from mizan.parser import parse_sms
from mizan.scam import is_scam

FIELDS = ["amount", "merchant", "category", "direction", "date"]


def score(csv_path):
    with Path(csv_path).open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    # 1) Extraction: a message counts only if ALL 5 fields are right
    tx = [r for r in rows if r["is_scam"] == "0" and r["amount"] != ""]
    field_ok = {k: 0 for k in FIELDS}
    all_ok = 0
    for r in tx:
        got = parse_sms(r["text"])
        ok = True
        for k in FIELDS:
            truth = float(r[k]) if k == "amount" else r[k]
            hit = got[k] == truth
            field_ok[k] += hit
            ok &= hit
        all_ok += ok

    # 2) Scam detection: precision = "when we shout scam, are we right?"
    #                    recall    = "how many scams did we catch?"
    tp = fp = fn = 0
    for r in rows:
        pred, real = is_scam(r["text"]), r["is_scam"] == "1"
        tp += pred and real
        fp += pred and not real
        fn += (not pred) and real
    precision = tp / (tp + fp) if tp + fp else 1.0
    recall = tp / (tp + fn) if tp + fn else 1.0

    return {
        "messages": len(rows),
        "legit": sum(r["is_scam"] == "0" for r in rows),
        "scams": sum(r["is_scam"] == "1" for r in rows),
        "transactions": len(tx),
        "field_accuracy": {k: v / len(tx) for k, v in field_ok.items()},
        "full_accuracy": all_ok / len(tx),
        "scam_precision": precision,
        "scam_recall": recall,
        "scam_f1": 2 * precision * recall / (precision + recall) if precision + recall else 0.0,
        "false_alarms": fp,
        "missed_scams": fn,
    }
