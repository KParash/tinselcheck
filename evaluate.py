"""Run TinselCheck over the hand-written festive examples and print how it did.

The examples in examples/festive_examples.jsonl were written by the team for testing.
They are not a public benchmark.
"""

import json
import sys
from pathlib import Path

from chalicelib.scanner import analyse

THRESHOLD = 35  # "Be careful" or worse counts as flagged


def main() -> int:
    rows = [json.loads(l) for l in Path("examples/festive_examples.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    tp = fp = tn = fn = 0
    for row in rows:
        res = analyse(row["text"])
        flagged = res["risk"] >= THRESHOLD
        scam = row["label"] == "scam"
        tp += flagged and scam
        fn += (not flagged) and scam
        fp += flagged and not scam
        tn += (not flagged) and not scam
        mark = "ok " if flagged == scam else "MISS"
        print(f"{mark} {row['label']:4} risk={res['risk']:3}  {res['verdict']:12}  {row['text'][:70]}")
    print(f"\nScams caught: {tp}/{tp + fn}   Safe messages left alone: {tn}/{tn + fp}")
    return 0 if fn == 0 and fp == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
