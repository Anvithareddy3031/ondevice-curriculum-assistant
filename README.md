# On-device curriculum assistant

Ask questions about the 157-page AICTE Model Curriculum for B.Tech AI & Data Science and get an
answer with the pages it came from. It runs on a laptop CPU. No paid API, no cloud model.

## Run it

Python 3.11. The first setup downloads about 1.1 GB for the model, plus PyTorch and a small
embedding model, so the time depends on your connection.

```
python -m venv .venv
.venv\Scripts\activate          # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python app/setup_files.py
python app/assistant.py "What is the total number of credits for the degree?"
python app/assistant.py         # interactive
```

## How it works

1. `pypdf` reads each page. Pages are cut into 160-word pieces with 40 words of overlap, so each
   piece belongs to exactly one page.
2. Retrieval picks 4 pieces. `tfidf` matches words. `hybrid` also matches meaning with a
   multilingual MiniLM model and merges the two rankings (reciprocal rank fusion).
3. `Qwen2.5-1.5B-Instruct` (Q4_K_M, about 1.5 billion parameters) answers from those pieces only,
   and is told to reply `NOT IN DOCUMENT` otherwise.
4. Every answer is printed with the passages and PDF page numbers used. The list of passages is
   the reliable citation; the page the model writes inside its answer is sometimes wrong.

## Results (i5-10210U, 8 GB RAM, no GPU)

25 questions: 10 easy, 10 hard, 5 not answerable from the document. The one change tested was the
retrieval method.

| | Before: TF-IDF | After: hybrid |
|---|---|---|
| Correct out of 25 | 17 | 16 |
| Easy (10) | 8 | 8 |
| Hard (10) | 4 | 3 |
| Refused the unanswerable ones (5) | 5 | 5 |
| Right page among the passages (20) | 18 | 18 |
| Wrong or made-up answers | 8 | 6 |
| Refused although the answer exists | 0 | 3 |
| Average seconds per answer | 25.4 | 30.5 |
| Peak memory | 1.68 GB | 1.76 GB |

**Hybrid retrieval did not improve accuracy.** It gave two fewer wrong answers, but refused three
questions it could have answered and was about 5 seconds slower. The right page was retrieved in 18
of 20 cases both times, so the weak point is the small model reading the passage, not finding it.

Grading: an automatic word check, then every answer read by hand and three verdicts corrected
(`app/apply_review.py`). Full answers are in `results/tfidf.csv` and `results/hybrid.csv`.

## Three worst failures and next fixes

1. **Confident wrong rule.** Asked how practical courses split marks, it answered with the 40%
   pass mark, even though page 21 was retrieved. Fix: split by heading, not by word count, so the
   theory, practical and pass-mark rules are separate passages.
2. **Tables lose their columns.** Semester VII courses and the semester of the first open elective
   came out wrong because table rows become a run of numbers. Fix: extract tables with column names
   and index each row as a sentence.
3. **Totals from the wrong table.** Semester V total credits came out as 16 (the figure for project
   work) instead of 22; the semester table was not retrieved. Fix: add the section title, such as
   "Semester V", to every passage from that section.

Next after those: try a 3B model and compare accuracy against response time.

## Other parts

- `results/universities.csv` — 25 private universities, scored. Method in
  `docs/universities.md`.
- `app/questions.csv` — the test questions with expected answers and source pages.

To reproduce the test: `python app/evaluate.py tfidf`, `python app/evaluate.py hybrid`,
`python app/apply_review.py`, `python app/evaluate.py summary`. The verdict corrections apply to the
answers this run produced; check them again if your answers differ.

## AI tools used

Claude Code wrote the code, drafted the test questions and expected answers, graded the answers,
built the university scoring and drafted these documents. The assistant itself runs on
Qwen2.5-1.5B-Instruct and a multilingual MiniLM model.
