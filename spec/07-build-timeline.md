# 07 — Build Timeline

> Agent-facing build spec. Scope: build order + time budget (target: one
> day, 2026-12-27). Status: **APPROVED 2026-12-27**.

**Pre-gate (before block 1):** the unit/integration test plan for specs
01–06 is written and **reviewed/approved by the owner**. Tests are the
agent's steering wheel — an objective pass/fail signal — not afterthought
QA. No implementation code before the test plan is approved.

| # | Block | Produces | ~ |
|---|---|---|---|
| 0 | Test plan for specs 01–06 → owner review | agreed `tests/` layout | 30 min |
| 1 | `uv init` + deps; `freeze.py`; run freeze | `data/frozen_uids.json` | 20 min |
| 2 | `embedder.py` + `store.py` + `ingest.py` → `--count 50` (incl. one-time ~1.21GB model download) | 50 cases indexed | 40 min |
| 3 | `rag.py` + CLI smoke test against `:8083` | cited answer | 30 min |
| 4 | Author `eval/test_questions.json` from the 50 ingested texts; `eval.py` → first hit-rate | `eval/results.json` | 30 min |
| 5 | `app.py` (Gradio, all six components) | UI at localhost:7860 | 45 min |
| 6 | `ingest --count 70`; author `eval/demo_incremental.json`; verify miss → hit | +20 demo ready | 15 min |
| 7 | README (diagram, runbook, decisions, results incl. hit-rate) | CV artifact | 30 min |
| 8 | `git push` to the GitLab remote | done | 5 min |

Total ≈ 3.5h of work inside the one-day window. If time runs short, cut in
this order: block 7 polish → block 5 case browser → nothing else (blocks 1–4
and 6 are the core story).
