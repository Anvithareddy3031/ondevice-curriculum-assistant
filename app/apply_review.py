"""Corrections from reading every answer by hand (the automatic word check is crude)."""
import csv
from pathlib import Path

CORRECTIONS = {  # (run, question id): (verdict, reason)
    ("tfidf", "6"): ("wrong", "quoted a note about open electives, never said what OE stands for"),
    ("tfidf", "16"): ("wrong", "named Project II (semester VIII) instead of Summer Internship II"),
    ("hybrid", "16"): ("wrong", "named Project II instead of Project I"),
}

results = Path(__file__).resolve().parent.parent / "results"
for run in ("tfidf", "hybrid"):
    rows = list(csv.DictReader(open(results / f"{run}.csv", encoding="utf-8-sig")))
    for row in rows:
        verdict, reason = CORRECTIONS.get((run, row["id"]), (row["verdict"], row.get("review_note", "")))
        row["verdict"], row["review_note"] = verdict, reason
    with open(results / f"{run}.csv", "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
