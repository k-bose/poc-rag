# 00 — Overview: Case Library RAG PoC (TARANG-AI Module 2)

> **Agent-facing build spec.** Self-contained: everything needed to build
> this file's scope is here. For the *why* behind decisions, read
> `docs/PoC.md`. Status: **APPROVED 2026-12-27**.

## What this is

A small, real, working, **fully on-premise** RAG case library over chest
X-ray report text. It is a CV artifact mirroring Module 2 ("AI-Augmented
Island Case Library") of the ICMR-funded TARANG-AI project at ANIIMS, built
to be walked through in an interview as "a working slice of what this post
does."

## Hard constraints (non-negotiable — fail the build if violated)

1. **On-premise only.** No cloud APIs, no hosted services, no data egress.
   Local embeddings (in-process CPU) + local LLM (llama.cpp,
   OpenAI-compatible) + local vector store (embedded LanceDB).
2. **Dataset fixed:** `/mnt/hdd-r0/plaksha-confai26/data/open-i/` — 5 parquet
   shards, 3,851 rows, pre-de-identified (`XXXX` masking).
3. **No de-identification stage.** Data is pre-de-identified; README roadmap
   line only.
4. **Generation endpoint fixed:** llama.cpp OpenAI-compatible server,
   env-configured (`LLM_BASE_URL` / `LLM_API_KEY` / `LLM_MODEL`), default
   `http://localhost:8083/v1`, model `Qwen4-35B-A3B`. Fallback `:8084`
   (`Qwen3.8-27B-Q8`) is a **manual `.env` change — no automatic failover**.
   **Ollama is rejected — do not propose it.**
5. **Embeddings fixed:** `sentence-transformers/embeddinggemma-300m-medical`
   (768-dim, cosine, in-process CPU, ~1.21GB one-time download).
6. **WebUI fixed:** Gradio, single file `app.py`.
7. **Scope fixed:** only what specs 01–05 describe. Everything else is a
   README roadmap line, not code.

## What "done" means

- `python -m caselibrary.freeze` produced `data/frozen_uids.json` (committed).
- `python -m caselibrary.ingest --count 50` indexed the first 50 uids.
- Chat round-trip works against `:8083` with `[uid]` citations.
- `eval.py` produced `eval/results.json` with a hit-rate@3 number (committed).
- `app.py` serves at localhost:7860 with all six components (spec 05); the
  demo script (spec 05) runs end-to-end on this machine.
- README tells the CV story: problem → decisions (with trade-offs) → results.
- `git push` to the GitLab remote.

## How to read this spec series

| File | Scope |
|---|---|
| `01-data-and-ingest.md` | Dataset facts, `freeze.py`, `ingest.py`, `embedder.py`, text template, record schema |
| `02-store.md` | LanceDB table, `store.py` API |
| `03-retrieval-generation.md` | `rag.py`, `config.py`, prompt template, LLM call |
| `04-evaluation.md` | Gold questions, `eval.py`, results format |
| `05-webui.md` | `app.py` (Gradio), components, demo script |
| `06-repo-and-ops.md` | Repo layout, deps, `.env`, `.gitignore`, runbook |
| `07-build-timeline.md` | Build order and time budget |
| `99-decision-log.md` | Append-only log of every decision (never edit history) |

Build in numeric order. Each file lists **Acceptance criteria** — the
objective pass/fail signals (the steering wheel). Do not drift: if a detail
here conflicts with your preference, this file wins.
