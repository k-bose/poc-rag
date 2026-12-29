# Case Library RAG — fully on-prem PoC

A small, real, working RAG case library over chest X-ray report text (Open-I,
3,851 de-identified reports). Built as a working slice of the
**AI-Augmented Island Case Library** (Module 2) of the ICMR-funded
[TARANG-AI](https://aniims.res.in) project at ANIIMS — and as a reference for
the PRS-II post.

**Everything runs on one machine.** Local embeddings (in-process CPU), local
LLM (llama.cpp, OpenAI-compatible), embedded vector store (LanceDB). No cloud
APIs, no hosted services, no data egress — a hard constraint, not a preference:
the deployment target is an island hospital with unreliable connectivity.

## What it does

- Ingests the first N frozen uids from the Open-I dataset (image bytes never
  read — pyarrow column projection on text fields only).
- Answers questions like *"Which cases show pleural effusion?"* with
  `[uid]`-cited responses, showing the source cases in a side panel.
- Enforces a **sign-off gate**: cases can be flipped `approved ↔ pending` in
  the WebUI; pending cases drop out of retrieval immediately, no re-index.
- Enforces a **relevance gate**: below a cosine threshold the system returns a
  canned "no relevant case" reply instead of calling the LLM on weak evidence.

## Architecture

```
parquet shards ──▶ freeze.py ──▶ data/frozen_uids.json (committed, seed-42 shuffle)
                          │
                          ▼
        ingest.py ──▶ embedder (embeddinggemma-300m-medical, CPU, 768-d)
                          │
                          ▼
              LanceDB table `cases` (store.py)  ◀── config.py (env-driven)
                          │
        ┌─────────────────┴──────────────┐
        ▼                                ▼
   rag.py (answer)                  eval.py (hit-rate@k)
   retrieve → llama.cpp :8083       retrieval-only, zero LLM calls
        │
        ▼
   app.py (Gradio WebUI, :7860)
```

[Interactive diagram](docs/figures/pipeline-flow.mmd) · [rendered](docs/figures/pipeline-flow.png)

## Key decisions (and the trade-offs)

| Decision | Why | Trade-off |
|---|---|---|
| **LanceDB** (embedded) over Chroma / Qdrant-local / FAISS | Disk-based columnar, exact search at our scale (no ANN caveats), filters + persistence built in; indexes 50 or 2.5M cases with zero code change | Younger ecosystem; `pylance` needed for some read paths |
| **Ingest = Option A** (full re-run of first N, idempotent upsert on `uid`) | Deterministic embeddings → identical vectors; upsert merges; corpus never shrinks; no delta bookkeeping | Re-embeds what's already indexed (cheap at this scale) |
| **CPU embeddings, in-process** | Spec constraint (on-prem, no GPU dependency); 300M model embeds 50 texts in seconds | Slower than GPU — irrelevant at ≤3,851 docs |
| **Retrieval guard in code** (`RETRIEVAL_MIN_SCORE` = 0.30, slider in UI) | Zero survivors → canned reply, no LLM call on weak evidence; threshold visible and tunable live | 0.30 is a starting point, not a calibrated value — eval measures the cost |
| **Status filter *before* vector search** | Sign-off gate is absolute: a pending case is invisible, no fallback to unfiltered search | None at this scale |
| **No RAG framework** — plain `openai` client + ~100 lines | The whole pipeline is ~600 lines; every step is inspectable in an interview | You write the glue yourself |
| **Frozen uid list committed to git** | The ingest order is an audit artifact: reproducible, diffable, never reshuffled | 22KB JSON in the repo (fine) |
| **pip over uv** for environment management | Already in use on the build host; `pyproject.toml` keeps it reproducible | One less tool in the story |

## Results

**Retrieval (the part that's measurable without an LLM in the loop):**

- **hit-rate@3 = 80% (12/15)** on 15 gold questions authored from the actual
  50 ingested texts (`eval/results.json`, committed). The 3 misses are
  instructive: "cardiomegaly" retrieves *normal-heart-size* cases (the question
  is about the heart, so heart-size discussion wins on embedding similarity),
  and hedged language ("*may represent* mild pulmonary edema") embeds weakly.
- **Incremental demo:** a question gold-mapped to a case in uids 51–70
  (*"Which cases show left upper lobe pneumonia?"* → uid 1157) **misses at 50
  cases and hits after Ingest +20** — the library grows live.
- **50-case ingest runs in seconds** once the embedding model is cached
  (image columns are never loaded).

The generation quality is the LLM's; the retrieval evidence behind every answer
is cited as `[uid]` and inspectable in the Sources panel.

## Runbook

```bash
cd /mnt/hdd-r0/Projects/poc-rag
python -m venv .venv && .venv/bin/pip install -e .
cp .env.example .env

.venv/bin/python -m caselibrary.freeze             # once; skips if data/frozen_uids.json exists (it's committed)
.venv/bin/python -m caselibrary.ingest --count 50  # ~1.21GB one-time model download on first run
.venv/bin/python -m caselibrary.eval               # → eval/results.json (hit-rate@3)
.venv/bin/python app.py                            # → http://localhost:7860
```

In the WebUI: chat → **Ingest +20** (50→70) → ask the incremental question →
toggle a case to `pending` and watch it drop out of retrieval → slide the
threshold to 1.0 for the canned "no relevant case" reply.

Requires: a llama.cpp OpenAI-compatible server at `:8083`
(`Qwen4-35B-A3B`; fallback `:8084` `Qwen3.8-27B-Q8` is a manual `.env` change —
no automatic failover by design) and the Open-I dataset at
`/mnt/hdd-r0/plaksha-confai26/data/open-i/`.

## Repo layout

```
├── README.md                  # this file
├── pyproject.toml             # pip-managed deps (pip install -e .)
├── .env.example
├── app.py                     # Gradio WebUI (single file, no JS)
├── data/frozen_uids.json      # committed audit artifact (3,851 uids, seed 42)
├── src/caselibrary/
│   ├── config.py              # env-driven settings
│   ├── freeze.py              # uid freeze (run once)
│   ├── ingest.py              # Option A idempotent ingest
│   ├── embedder.py            # lazy singleton, CPU-pinned
│   ├── store.py               # CaseStore over LanceDB
│   ├── rag.py                 # retrieve + generate, [uid] citations
│   └── eval.py                # retrieval-only hit-rate@k
├── eval/                      # gold questions + committed results
├── spec/                      # agent-facing build specs (00–07, 99 decision log)
└── docs/PoC.md                # owner reference (the *why*)
```

**Not built (deliberate scope):** auth/roles, real sign-off workflow
(approval trail, comments), case editing, synthetic cases, multi-conversation
history, X-ray image display, Docker. All of it is a roadmap line, not code.
