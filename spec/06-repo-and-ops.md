# 06 — Repo & Ops

> Agent-facing build spec. Scope: repo layout, `pyproject.toml`,
> `.env.example`, `.gitignore`, runbook. For the *why*: `docs/PoC.md` §7,
> §10, §11. Status: **APPROVED 2026-12-27**.

## Repo layout (final)

```
poc-rag/
├── README.md                    # CV artifact: problem, decisions, runbook, eval numbers
├── docs/PoC.md                  # owner's reference spec (the *why*)
├── spec/                        # agent-facing build specs (this series)
├── tarang-ai-vacancy-notice-2026-12-04.md
├── pyproject.toml               # uv-managed
├── .env.example
├── .gitignore
├── data/frozen_uids.json        # committed (audit artifact)
├── src/caselibrary/
│   ├── __init__.py
│   ├── config.py                # env-driven, defaults per spec 03
│   ├── freeze.py
│   ├── ingest.py
│   ├── embedder.py
│   ├── store.py
│   ├── rag.py
│   └── eval.py
├── app.py                       # Gradio (single file)
└── eval/
    ├── test_questions.json      # committed
    └── demo_incremental.json    # committed
```

## Dependencies (uv)

`pyarrow`, `sentence-transformers`, `lancedb`, `openai`, `gradio`,
`python-dotenv`. No `pandas` (pyarrow covers parquet). No RAG framework.
`uv init` + `uv add` at build start. Python 3.14 — all deps verified
installable (lancedb via `cp311-abi3` stable-ABI wheels; the rest pure or
cp314 wheels).

## .env.example (verbatim)

```
LLM_BASE_URL=http://localhost:8083/v1
LLM_API_KEY=llama
LLM_MODEL=Qwen4-35B-A3B
EMBED_MODEL=sentence-transformers/embeddinggemma-300m-medical
OPENI_DATA_DIR=/mnt/hdd-r0/plaksha-confai26/data/open-i
LANCEDB_DIR=data/lancedb
RETRIEVAL_K=3
RETRIEVAL_MIN_SCORE=0.30
GEN_TEMPERATURE=0.1
GEN_MAX_TOKENS=512
```

## .gitignore (what commits vs what's ignored)

**Committed:** code, `README.md`, `docs/`, `spec/`,
`data/frozen_uids.json`, `eval/test_questions.json`,
`eval/demo_incremental.json`, `eval/results.json`, `.env.example`.

**.gitignore contents:**

```
data/lancedb/
.env
.venv/
__pycache__/
```

Model weights (HF cache, `~/.cache/huggingface`) and the LanceDB data dir are
**never** committed.

## Environment facts (verified 2026-12-27)

- Repo: `/mnt/hdd-r0/Projects/poc-rag`; git remote
  `http://100.96.35.15/k-bose/poc-rag.git` (self-hosted GitLab).
- Python 3.14.8 (system); `uv` 0.9.17 at `~/.local/bin/uv`.
- GPU: RTX 3090 24GB — **not used by this PoC** (embeddings on CPU; LLM on
  the llama.cpp servers).
- LLM servers (llama.cpp, OpenAI-compatible): `:8083` `Qwen4-35B-A3B`
  (preferred for generation), `:8084` `Qwen3.8-27B-Q8` (manual fallback).
- HuggingFace reachable; embedding model ~1.21GB one-time download.

## Runbook (full sequence)

```bash
cd /mnt/hdd-r0/Projects/poc-rag
uv sync                                  # or: uv venv + uv add <deps>
cp .env.example .env
python -m caselibrary.freeze             # once → data/frozen_uids.json
python -m caselibrary.ingest --count 50
python -m caselibrary.eval               # → eval/results.json
python app.py                            # → http://localhost:7860
# demo: click Ingest +20 in UI, then:
python -m caselibrary.eval --file eval/demo_incremental.json
git push
```

## Acceptance criteria

- [ ] `uv sync` from a clean clone succeeds on Python 3.14.
- [ ] `.env.example` contains exactly the keys above with the defaults
      above.
- [ ] `git status` after a full local build shows no untracked files outside
      the ignored set (nothing sensitive is committable).
- [ ] The runbook sequence runs end-to-end on this machine without manual
      steps.
