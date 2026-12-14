"""Measure Mizan honestly on two test sets.

- sms.csv      : generated from the same templates the parser knows (easy)
- sms_hard.csv : hand-written, unseen formats (the number that matters)
Run: python evaluate.py
"""
from mizan.metrics import FIELDS, score

for name, path in [("Easy set (templates)", "data/sms.csv"),
                   ("Hard set (used to find + fix bugs)", "data/sms_hard.csv"),
                   ("Blind v1 (later used for fixes, no longer blind)", "data/sms_blind.csv"),
                   ("BLIND v2 (never tuned on: the honest number)", "data/sms_blind2.csv")]:
    s = score(path)
    print(f"\n== {name}: {s['messages']} SMS ==")
    print(f"  all 5 fields right : {100 * s['full_accuracy']:5.1f}%  ({s['transactions']} transactions)")
    for k in FIELDS:
        print(f"    {k:<10} {100 * s['field_accuracy'][k]:5.1f}%")
    print(f"  scam precision {s['scam_precision']:.2f} | recall {s['scam_recall']:.2f} | F1 {s['scam_f1']:.2f}"
          f"  (false alarms {s['false_alarms']}, missed {s['missed_scams']})")
