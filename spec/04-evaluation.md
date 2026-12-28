# 04 — Evaluation

> Agent-facing build spec. Scope: `eval/test_questions.json`,
> `eval/demo_incremental.json`, `src/caselibrary/eval.py`. For the *why*:
> `docs/PoC.md` §4.7. Status: **APPROVED 2026-12-27**.

## Metric

**hit-rate@k** with k = `RETRIEVAL_K` (3): a question is a **hit** if *any*
of its gold uids appears in the retrieved top-k. Retrieval-only — **no LLM
calls**, so eval is free, fast, and deterministic. k and the metric stay
aligned by construction.

## Gold questions — authoring method (fixed)

`eval/test_questions.json` — ~15 questions:

- Authored **at build time from the actual 50 ingested texts** (after
  `ingest --count 50`), never before ingest, never from assumptions.
- Two flavors:
  - **Label-driven:** pick a case's MeSH term → a question a user would ask
    about that label (e.g. MeSH `Pneumonia` → "Which cases in the library
    show findings consistent with pneumonia?").
  - **Content-driven:** pick a distinctive finding/impression → a question
    about it (e.g. "left pleural effusion" → "What did the library report in
    cases with pleural effusion?").
- Gold = the uid(s) whose text entails the answer (include near-duplicate
  cases that also answer it).
- Only tie a question to rows that actually contain the answer (null fields
  do not count).

Format (JSON array):

```json
[
  {"id": 1, "question": "...", "gold_uids": [1234]},
  {"id": 2, "question": "...", "gold_uids": [56, 57]}
]
```

`eval/demo_incremental.json` — exactly one question:

- Authored **after** `ingest --count 70`, from a case among frozen uids
  51–70 whose content no case among 1–50 answers (verify this before
  writing the question).
- Same format. Used for the +20 demo: miss before the second ingest, hit
  after.

## eval.py — `python -m caselibrary.eval [--file PATH]`

1. Load questions from `--file` (default `eval/test_questions.json`).
2. For each: embed question → `store.search(k=RETRIEVAL_K,
   min_score=RETRIEVAL_MIN_SCORE, status="approved")` — **the same
   parameters the app uses**.
3. Hit if any gold uid ∈ retrieved uids.
4. Write `eval/results.json`:

```json
{
  "file": "eval/test_questions.json",
  "k": 3,
  "min_score": 0.3,
  "hit_rate": 0.93,
  "total": 15,
  "hits": 14,
  "per_question": [
    {"id": 1, "question": "...", "retrieved_uids": [1, 2, 3], "gold_uids": [2], "hit": true}
  ]
}
```

5. Print `hit_rate@3 = {hits}/{total} ({pct}%)` and list the misses.

## Acceptance criteria

- [ ] Hit logic (unit, synthetic store): gold in top-k → hit; gold absent →
      miss; multiple golds → any one suffices.
- [ ] `results.json` matches the schema above; `hit_rate = hits/total`.
- [ ] Eval makes zero LLM calls (the `openai` client is never constructed).
- [ ] On the real 50-ingest corpus: `test_questions.json` has ~15 questions,
      all gold uids ∈ first 50 frozen uids; `results.json` is committed with
      the number quoted in the README.
- [ ] `demo_incremental.json` gold uid ∈ frozen uids 51–70; verified miss
      before the 70-ingest and hit after.
