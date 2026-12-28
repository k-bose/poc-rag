# 99 — Decision Log (append-only)

> **Append-only.** Never edit or delete existing rows; add new rows at the
> bottom. Format: `| date | decision | reason / who |`. Mirrors
> `docs/PoC.md` §13 (PoC.md is the owner-facing copy; this file is the
> build-time working copy).

| Date | Decision | Reason / who |
|---|---|---|
| 2026-12-27 | Target post = PRS-II (Non-Medical); PoC mirrors its desirable list | owner |
| 2026-12-27 | Module 2 = AI-Augmented Island Case Library; PoC = on-prem RAG case library | agent, from notice |
| 2026-12-27 | Use real Open-i dataset at `/mnt/hdd-r0/plaksha-confai26/data/open-i/` instead of synthetic cases | owner (real clinical text + MeSH labels; already de-identified) |
| 2026-12-27 | Freeze a seeded list of all 3,851 uids; ingest first 50, demo +20 | owner (auditable, incremental-ingest demo) |
| 2026-12-27 | Skip de-identification stage | owner (data pre-de-identified) |
| 2026-12-27 | WebUI = Gradio (jump-start acceptable) | owner |
| 2026-12-27 | Embeddings = `sentence-transformers/embeddinggemma-300m-medical`, in-process CPU | owner |
| 2026-12-27 | Generation = OpenAI-compatible API, env-configured; **Ollama rejected** | owner |
| 2026-12-27 | Vector DB = LanceDB | agent, after 2026 web research (see PoC.md §4.1); owner approved |
| 2026-12-27 | Primary LLM endpoint = `http://localhost:8083/v1` (Qwen4-35B-A3B: fast, non-thinking) | owner |
| 2026-12-27 | Spec-development only until owner approves `docs/PoC.md`; no code before approval | owner |
| 2026-12-27 | Wipe premature `uv init` scaffold; start clean at build time | owner |
| 2026-12-27 | 50/20 ingest split approved (small numbers → quick testing) | owner |
| 2026-12-27 | k=3 accepted after top-k mechanics + rationale explained (PoC.md §4.5) | owner |
| 2026-12-27 | WebUI scope defined (PoC.md §8.1/8.2); Gradio chosen as boilerplate fit (§8.3) | owner + agent |
| 2026-12-27 | `LLM_MODEL=Qwen4-35B-A3B` confirmed via :8083 `/v1/models` | agent |
| 2026-12-27 | LanceDB dir + model weights stay local for now; commit decision deferred | owner (superseded below) |
| 2026-12-27 | Docker out of scope until pipeline works; image build comes after | owner |
| 2026-12-27 | Text template fixed: 5 labeled sections incl. Comparison; MeSH verbatim; null lines skipped; Problems unused (PoC.md §4.11) | owner |
| 2026-12-27 | Ingest re-run = Option A: full re-run of first N, idempotent upsert; delta ingest rejected for simplicity (PoC.md §4.10) | owner |
| 2026-12-27 | Retrieval guard = score threshold in code: RETRIEVAL_MIN_SCORE default 0.30, .env + WebUI slider, zero survivors → canned reply, no LLM call (PoC.md §4.5) | owner |
| 2026-12-27 | Generation params pinned: temperature=0.1, max_tokens=512; verified empirically at build time (PoC.md §4.6) | owner, after method explained |
| 2026-12-27 | WebUI = gr.Blocks with separate Sources panel (ChatInterface can't do in-bubble accordions) (PoC.md §8) | agent + owner |
| 2026-12-27 | Commit policy: data/lancedb/ + weights never commit; .gitignore = data/lancedb/, .env, .venv/, __pycache__/ (PoC.md §10.3) | owner |
| 2026-12-27 | Eval gold questions authored at build time from actual ingested texts; +20 demo question in eval/demo_incremental.json (PoC.md §4.7) | owner, after explanation |
| 2026-12-27 | uid = int64 everywhere (dataset fact: sequential 1–3,851); PoC.md §6 schema corrected | agent (fact) + owner |
| 2026-12-27 | Package name `caselibrary` confirmed (PoC.md §4.8) | owner |
| 2026-12-27 | Spec structure: docs/PoC.md = owner doc (the *why*); spec/00–07 + 99-decision-log = agent-facing build specs (the *what/how*) | owner |
| 2026-12-27 | **Spec APPROVED** | owner |
| 2026-12-27 | Test policy: unit/integration tests planned per spec; owner reviews tests before implementation; tests are the agent's steering wheel (objective pass/fail), not just QA | owner |
| 2026-12-28 | WebUI binds `server_name="0.0.0.0"` (not 127.0.0.1) so the demo is reachable from other machines on the network, e.g. a laptop projecting the interview | owner |
| 2026-12-28 | Environment management = pip + `pyproject.toml` (`pip install -e .`), not uv as originally specced | owner (pip already in use on the build host) |
| 2026-12-28 | `pylance` added to deps (beyond spec's `lancedb`) — required by `store.list_cases()` at runtime | agent (fact) + owner |
