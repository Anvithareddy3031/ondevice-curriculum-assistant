"""Run the 25 test questions and report accuracy, speed, memory and made-up answers.

    python app/evaluate.py tfidf     # before
    python app/evaluate.py hybrid    # after

The automatic check looks for required words. Read every answer in the results
file and correct the 'verdict' column where the automatic check is wrong, then
run  python app/evaluate.py summary  to recompute the table.
"""
import csv
import ctypes
import sys
import time
from ctypes import wintypes
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / "results"


def peak_memory_gb():
    """Peak working set of this process (Windows)."""
    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
            (name, ctypes.c_size_t) for name in
            ("peak", "working", "a", "b", "c", "d", "pagefile", "peak_pagefile")]
    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    ctypes.windll.kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    ctypes.windll.psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
    ctypes.windll.psapi.GetProcessMemoryInfo(
        ctypes.windll.kernel32.GetCurrentProcess(), ctypes.byref(counters), counters.cb)
    return counters.peak / 1024 ** 3


def auto_verdict(row, answer):
    """correct / wrong / refused / made_up, from simple text rules."""
    low = f" {answer.lower()} "
    refused = "not in document" in low
    if row["level"] == "absent":
        return "correct" if refused else "made_up"
    if refused:
        return "refused"
    # '&' means all groups are needed, '|' means any one of a group
    groups = row["must_contain"].split("&")
    return "correct" if all(any(w in low for w in g.split("|")) for g in groups) else "wrong"


def run(mode):
    from assistant import Assistant
    rows = list(csv.DictReader(open(HERE / "questions.csv", encoding="utf-8")))
    assistant = Assistant(mode=mode)
    out = []
    for row in rows:
        start = time.perf_counter()
        answer, passages = assistant.ask(row["question"])
        seconds = time.perf_counter() - start
        pages = [str(p["page"]) for p in passages]
        hit = "" if row["level"] == "absent" else int(bool(set(pages) & set(row["gold_pages"].split("|"))))
        out.append({**row, "answer": answer, "pages_retrieved": "|".join(pages), "page_hit": hit,
                    "seconds": round(seconds, 1), "verdict": auto_verdict(row, answer)})
        print(row["id"], out[-1]["verdict"], f"{seconds:.1f}s", answer.replace("\n", " ")[:120], flush=True)
    RESULTS.mkdir(exist_ok=True)
    with open(RESULTS / f"{mode}.csv", "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(out[0]))
        writer.writeheader()
        writer.writerows(out)
    (RESULTS / f"{mode}_memory.txt").write_text(f"{peak_memory_gb():.2f}")
    summary()


def summary():
    print("\n| Run | Correct / 25 | Easy /10 | Hard /10 | Absent /5 | Right page retrieved /20 "
          "| Made up | Refused but answerable | Avg seconds | Peak memory GB |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for mode in ("tfidf", "hybrid"):
        path = RESULTS / f"{mode}.csv"
        if not path.exists():
            continue
        rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
        right = lambda level: sum(r["verdict"] == "correct" and r["level"] == level for r in rows)
        # a wrong answer to an answerable question is also something the model made up
        made_up = sum(r["verdict"] in ("made_up", "wrong") for r in rows)
        print(f"| {mode} | {sum(r['verdict'] == 'correct' for r in rows)} | {right('easy')} | {right('hard')} "
              f"| {right('absent')} | {sum(r['page_hit'] == '1' for r in rows)} | {made_up} "
              f"| {sum(r['verdict'] == 'refused' for r in rows)} "
              f"| {sum(float(r['seconds']) for r in rows) / len(rows):.1f} "
              f"| {(RESULTS / f'{mode}_memory.txt').read_text()} |")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "hybrid"
    summary() if mode == "summary" else run(mode)
