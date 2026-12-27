# PoC Spec — Case Library RAG (TARANG-AI Module 2)

> **Status: SPEC — NOT APPROVED.** Do not write implementation code from this doc
> until the owner explicitly approves. We are in spec-development mode.
>
> Last updated: 2026-12-27
> Authors: agent (draft) + k-bose (decisions, in §13 decision log)
>
> **If you are a new agent reading this:** everything below is the product of a
> spec discussion with the owner. Each design choice carries its *why* inline and
> in §13. Do not re-litigate decided items; do flag anything that contradicts a
> hard constraint in §3.

---

## 1. Why this project exists

The owner is applying (deadline **2026-12-30**, interview **2027-01-07**) for the
**Project Research Scientist – II (Non-Medical)** post under the ICMR-funded
**TARANG-AI** project at ANIIMS (Andaman & Nicobar Islands Institute of Medical
Sciences). The full vacancy notice is in this repo:
`tarang-ai-vacancy-notice-2026-12-04.md`.

The post's *desirable* qualifications are the target skill list:

- Hands-on Python + deep-learning frameworks
- **Fine-tuning and deploying open-weight LLMs, including RAG**
- **Managing on-premise GPU servers (Linux, containerisation)**
- Full-stack web application development
- AI applications in healthcare / medical education

The PoC is a **CV artifact**: a small, real, working project that demonstrates
these skills concretely, built to mirror **Module 2 of TARANG-AI** so the owner
can walk through it at interview as "I have already built a working slice of
what this post will do."

Build window: **one day (2026-12-27)**, so scope is deliberately minimal.

## 2. What Module 2 is (from the notice)

Module 2 = **"AI-Augmented Island Case Library"** — a RAG-based medical case
library. The notice distributes its responsibilities across three roles:

| Capability | Source in notice |
|---|---|
| Ingest curated, de-identified institutional case records + open-access literature, per a data management plan | TS-III: *"Curate, clean and de-identify historical institutional case records… per the approved data management plan"* |
| Unique study IDs + restricted-access linkage log | TS-III |
| RAG pipeline over the library | PRS-II: *"…retrieval-augmented generation (RAG) pipelines for the Case Library and the Research-Mentorship Tool"* |
| AI-generated **synthetic** cases, clinically reviewed | PRS-I: *"Review every synthetic case generated for the AI-Augmented Island Case Library…"* |
| **Faculty sign-off** before any AI content reaches students | PRS-II (mandatory sign-off workflow) + PRS-I (routes for sign-off) |
| **Fully on-premise** — no identifiable data leaves the institute | PRS-II (first bullet) + common conditions |

## 3. Hard constraints (non-negotiable)

1. **On-premise only.** No cloud APIs, no hosted vector DB, no data egress.
   Local embeddings + local LLM + local index. This is both a TARANG-AI
   requirement and the point of the demo.
2. **Dataset (fixed):** `/mnt/hdd-r0/plaksha-confai26/data/open-i/`
   - 5 parquet shards, **3,851 rows** total, ~2GB (image bytes dominate).
   - Fields per row: `uid`, MeSH diagnosis terms, `Problems`, `indication`,
     `comparison`, `findings`, `impression`.
   - Modality: chest X-ray reports (frontal + lateral images embedded as binary).
   - **Already de-identified** (PHI tokenized as `XXXX`).
   - Chosen by owner over synthetic data: real clinical text + free MeSH labels.
3. **De-identification stage: OUT of scope.** The dataset is pre-de-identified;
   do not build a de-id pipeline. (Kept as a README roadmap line only.)
4. **Generation endpoint (fixed by owner):** llama.cpp OpenAI-compatible server
   at **`http://localhost:8083/v1`** — model **Qwen4-35B-A3B** (MoE, ~3B active
   params). Owner preference: fast, non-thinking (no reasoning mode).
   - Secondary/fallback server: `http://localhost:8084/v1` (Qwen3.8-27B-Q8).
   - **Ollama is explicitly rejected by the owner. Do not propose it.**
   - Endpoint must remain env-configured (`LLM_BASE_URL` / `LLM_API_KEY` /
     `LLM_MODEL`) so 8083 → 8084 (or any other OpenAI-compatible server) is a
     one-line `.env` change.
5. **Embeddings (fixed by owner):** `sentence-transformers/embeddinggemma-300m-medical`
   — 302M params, 768-dim, cosine, max 1024 tokens, Apache-2.0. Runs
   **in-process on CPU** (no GPU, no server). Verified to exist on HuggingFace
   (fine-tune of `google/embeddinggemma-300m` on MIRIAD medical data).
6. **WebUI: Gradio** (owner: "if Gradio jump-starts the WebUI then use it").
   Single-file app.
7. **Build window: today.** Anything not in §7's core scope is a README roadmap
   item, not code.

## 4. Design decisions (choice + why + rejected alternatives)

### 4.1 Vector DB → **LanceDB** (embedded, in-process)

Researched 2026 embedded-vector-store comparisons (web, Dec 2027 session):
tier lists, measured benchmarks (100k-vector recall/latency studies), and
vendor status.

- **Why LanceDB:**
  - In-process, no server → matches the on-prem/no-ops story and the single-day
    build window.
  - **Native metadata filters executed before vector search** → the faculty
    sign-off gate (`status == "approved"`) is a first-class query filter, which
    is a headline Module 2 feature we demo live.
  - **Disk-based (Lance columnar format)** → scales past RAM. The pipeline that
    indexes 50 reports today indexes the full 3,851 (or Open-i's 2.5M) later
    with zero code change. Strong interview story.
  - **Versioning** built in → audit-friendly, echoes the research-data
    management theme.
  - **Multimodal headroom**: text + vectors + metadata + (future) X-ray image
    bytes in one table — one-line README roadmap item.
  - At our scale (50–70 vectors) it does exact search (no ANN index created),
    so ANN-recall caveats (e.g., default IVF_PQ recall issues reported at
    100k+) do not apply.
- **Rejected:**
  - *Chroma* — friendliest DX, but HNSW index must be RAM-resident, and
    Chroma Cloud is winding down (Dec 2026) as the company pivots; weaker
    forward story for a CV project.
  - *sqlite-vec* — great at ≤50k, zero deps, but pre-1.0, brute-force only,
    weak filter language.
  - *Qdrant local mode* — local mode drops HNSW/filtering features of the
    server; we'd be using the crippled half.
  - *FAISS* — fastest exact search, but persistence, metadata, and filtering
    are all DIY; more code for no benefit at this scale.

### 4.2 Embeddings → `sentence-transformers/embeddinggemma-300m-medical`

Owner-fixed (§3.5). Rationale recorded for future readers: it is a
**medical-domain** embedding model (MIRIAD fine-tune), which is a defensible,
explainable choice for a medical case library; 768-dim; ~1.2GB F32 download;
CPU inference is fine for 50–70 documents and single-query latency at this
corpus size.

### 4.3 Ingest auditability → **frozen UID manifest**

- `freeze.py` (run once, committed output): seeded shuffle (seed=42) of all
  3,851 `uid`s → `data/frozen_uids.json`.
- `ingest.py` always draws from this list in order, with an explicit count
  (`--count 50`, later `--count 70` for the +20 demo).
- **Why:** mirrors the real data-management-plan idea (restricted, auditable,
  reproducible ingest; unique study IDs). The manifest is committed to git =
  the audit artifact. Makes the incremental-ingest demo deterministic.

### 4.4 Corpus split → **50 initial, +20 incremental**

Owner-suggested. The +20 step demos append-friendliness (LanceDB upsert; no
re-index from scratch) with one UI button / one command.

### 4.5 Retrieval → **top-k = 3**, filtered to `status == "approved"`

**How top-k works:** the question is embedded with the same model that
embedded the cases; cosine similarity is computed against all indexed case
vectors; cases are ranked; **k = how many top-ranked cases are inserted into
the LLM prompt** as "provided evidence". k=3 → exactly 3 case excerpts in the
prompt; the model is instructed to answer from them and cite by uid.

**Why 3 (owner asked for rationale, 2026-12-27):**
1. Open-i reports are short (findings ~225 chars, impression ~75 chars avg) →
   3 excerpts ≈ 1KB of context — trivial for a 65K-ctx model, zero cost on the
   fast MoE at :8083.
2. k=1 risks missing the right case on a near-miss; k=3 gives redundancy.
3. k=5+ piles in near-duplicate reports (radiology text is repetitive) —
   prompt bloat, no new information, dilution.
4. Three citations are digestible in the chat UI (one expandable source each).
5. The eval metric (hit-rate@3, §4.7) measures exactly "is the gold case in
   the set we would show the user" — k and metric stay aligned.
6. k is a config constant (`RETRIEVAL_K`), tunable after eval numbers; not an
   architectural decision.

The `approved` filter *is* the sign-off-gate demo: every ingested record
starts `approved` (public data); the demo flips one to `pending` and shows it
drop out of retrieval.

### 4.6 Generation → prompt with mandatory citations

Prompt template: system = "medical case-library assistant; answer only from
the provided case excerpts; cite case IDs as [uid]"; user = question +
numbered case excerpts (uid, indication, findings, impression). Model:
Qwen4-35B-A3B @ 8083, low temperature. No RAG framework (LangChain etc.) —
plain `openai` Python client + ~100 lines; fewer deps, easier to explain.

### 4.7 Evaluation → **hit-rate@3** on a gold question set

- `eval/test_questions.json`: ~15 questions, each with gold `uid`s (hand-picked
  from the 50 ingested, using MeSH labels to construct questions the corpus
  must answer).
- `eval.py` runs retrieval only (no LLM cost), writes `eval/results.json`:
  hit-rate@3, per-question misses. Number quoted in README.
- Kept deliberately simple; LLM-as-judge faithfulness scoring is a roadmap item.

### 4.8 Naming

Repo stays `poc-rag`. **App/package name: not yet decided by owner.**
Working proposal: package `caselibrary`, app header "Case Library RAG —
TARANG-AI Module 2 PoC". The owner asked where a project name would even be
used (package dir, README title, Gradio header, Docker image name) — answer:
those four places, and it can be renamed cheaply before the UI exists.

### 4.9 Deliberately OUT of scope (README roadmap section)

- De-identification pipeline (data pre-de-identified)
- Fine-tuning any model
- Synthetic-case generation (the "AI-Augmented" half of Module 2) — roadmap
- Multi-user auth, roles, real sign-off workflow UI
- Image retrieval / multimodal search (Lance headroom noted)
- Docker Compose (optional stretch only if time remains)

## 5. Architecture

```mermaid
flowchart TD
    subgraph P1["Phase 1 — Ingest (offline, batch: runs when we add cases)"]
        direction TB
        A["Open-i parquet shards<br/>3,851 chest-X-ray reports, pre-de-identified"]
        Z["freeze.py — run ONCE<br/>read uid column only → seeded shuffle (seed=42)"]
        C["data/frozen_uids.json<br/>frozen order, committed to git<br/>(audit artifact, never reshuffled)"]
        B["ingest.py --count N<br/>take first N uids in frozen order<br/>read THEIR text from shards (skip image bytes)<br/>normalize: one document per report"]
        D["embeddinggemma-300m-medical<br/>SentenceTransformer, in-process CPU, 768-dim"]

        A -->|"uids only"| Z
        Z --> C
        C -->|"which uids, in what order"| B
        A -->|"text of selected uids only"| B
        B --> D
    end

    E[("LanceDB table: cases<br/>uid · text · mesh · indication · findings · impression · status · vector<br/>— the only handoff point between the two phases —")]

    subgraph P2["Phase 2 — Query (online, per user question)"]
        direction TB
        F["User question<br/>Gradio chat"]
        G["rag.py<br/>embed question → retrieve top-3<br/>filter status == 'approved' (sign-off gate)<br/>build prompt with cited case excerpts"]
        H["llama.cpp :8083 — Qwen4-35B-A3B<br/>OpenAI-compatible /chat/completions<br/>(env-configured: LLM_BASE_URL / LLM_API_KEY / LLM_MODEL)"]
        I["Answer + [uid] citations<br/>rendered in Gradio chat with expandable sources"]

        F --> G
        G --> H
        H --> I
    end

    D -->|"upsert (append-friendly)"| E
    E --> G
```

## 6. Data plan

| Step | Command (proposed) | Effect |
|---|---|---|
| Freeze | `python -m caselibrary.freeze` | writes `data/frozen_uids.json` (3,851 uids, seed=42) |
| Initial ingest | `python -m caselibrary.ingest --count 50` | indexes first 50 uids |
| Incremental demo | `python -m caselibrary.ingest --count 70` | upserts next 20 |

Record schema in LanceDB: `uid (str, pk)`, `text (str)`, `mesh (list[str])`,
`indication`, `findings`, `impression` (str), `status (str: approved|pending)`,
`vector (768-dim f32)`.

## 7. Repo layout (proposed)

```
poc-rag/
├── README.md               # CV artifact: problem, decisions, runbook, eval numbers
├── docs/PoC.md             # this spec
├── tarang-ai-vacancy-notice-2026-12-04.md
├── pyproject.toml          # uv-managed
├── .env.example            # LLM_BASE_URL=http://localhost:8083/v1, LLM_API_KEY=llama,
│                           # LLM_MODEL=<model id at 8083>, EMBED_MODEL=...,
│                           # OPENI_DATA_DIR=/mnt/hdd-r0/plaksha-confai26/data/open-i
├── data/frozen_uids.json
├── src/caselibrary/
│   ├── config.py           # env-driven
│   ├── freeze.py
│   ├── ingest.py
│   ├── embedder.py
│   ├── store.py            # LanceDB upsert + filtered query
│   ├── rag.py
│   └── eval.py
├── app.py                  # Gradio: chat + source panel + "ingest +20" button + status toggle
└── eval/test_questions.json
```

Dependencies (proposed): `pyarrow`, `pandas`, `sentence-transformers`,
`lancedb`, `openai`, `gradio`, `python-dotenv`. Managed with `uv`.

## 8. WebUI scope & demo script

### 8.1 What the WebUI is (decided 2026-12-27)

One local web app (`app.py`, served at localhost:7860) with four components:

1. **Chat panel** — question → answer with `[uid]` citations; each citation
   expandable (accordion) to show the source case text (indication / findings
   / impression + MeSH labels).
2. **"Ingest +20" button** — runs incremental ingest (count 50 → 70) with
   progress feedback; new cases immediately retrievable after.
3. **Case browser** — table of indexed cases (uid, MeSH, status, findings
   excerpt) with a per-row status toggle `approved ↔ pending` — the live
   sign-off-gate demo.
4. **Status line** — indexed-case count, embedding model, LLM endpoint/model.

### 8.2 Out of scope (README roadmap)

- Auth / roles (faculty vs student views)
- Real sign-off workflow (approval trail, comments, multi-step review)
- Case editing, synthetic-case creation
- Multi-conversation history / persistence
- X-ray image display (the :8083 model is multimodal-capable — future hook)
- Theming / branding polish

### 8.3 Framework → **Gradio** (owner's condition: must be a good boilerplate)

- All four in-scope components are native Gradio primitives
  (`ChatInterface`, `Button` handlers, `Dataframe`, `Accordion`); single file
  (~100–150 lines), no build step, no JS; self-serves at localhost:7860 →
  consistent with the on-prem story.
- Alternatives considered: Streamlit (also single-file, but the
  script-reruns-on-every-interaction model is awkward for a long-running
  "Ingest +20" button; weaker layout control); FastAPI + custom HTML (full
  control, hours of frontend work — breaks the one-day window); NiceGUI/
  Panel (smaller ecosystems).
- Decision: Gradio.

### 8.4 Demo script (what the owner shows)

1. Chat: *"What findings support a normal chest X-ray impression?"* → answer
   cites 3 uids; each source expandable.
2. Click **"Ingest +20"** → index 50 → 70 → a question only answerable by a
   new case now retrieves it.
3. Toggle one case to `pending` → it disappears from retrieval (sign-off gate).
4. Show `eval/results.json` → hit-rate@3 number.

## 9. Build timeline (target: same day)

| # | Block | ~ |
|---|---|---|
| 1 | `uv init` + deps; `freeze.py`; verify parquet schema/columns | 20 min |
| 2 | `embedder.py` + `store.py` + `ingest.py` → 50 indexed (incl. ~1.2GB model download) | 40 min |
| 3 | `rag.py` + CLI smoke test against 8083 | 30 min |
| 4 | `eval/test_questions.json` + `eval.py` → first hit-rate number | 30 min |
| 5 | `app.py` (Gradio) + +20 button + status toggle | 45 min |
| 6 | README (diagram, runbook, decisions, results) | 30 min |

## 10. Open questions — status (updated 2026-12-27)

1. **Spec approval**: 50/20 split ✅ approved. k=3 ✅ accepted after
   explanation (§4.5). Gradio ✅ decided after WebUI scope was defined (§8).
   Package name: working proposal `caselibrary` stands (no objection raised —
   confirm at build start). **Overall spec: pending final approval.**
2. **Model id at :8083**: ✅ confirmed via `/v1/models` → **`Qwen4-35B-A3B`**
   (llama.cpp, GGUF Q4_K-Medium, 65K ctx, multimodal input capable).
   `.env` gets `LLM_MODEL=Qwen4-35B-A3B`.
3. **Committing artifacts**: deferred — LanceDB data dir and model weights
   stay local for now; commit decision later. (`frozen_uids.json` commits
   either way.)
4. **Docker**: out of scope for now. Docker image gets built **after** the
   working pipeline exists (owner).

## 11. Environment facts (verified 2026-12-27)

- Host: Linux; repo at `/mnt/hdd-r0/Projects/poc-rag`; git remote
  `http://100.96.35.15/k-bose/poc-rag.git` (self-hosted GitLab).
- GPU: NVIDIA RTX 3090 24GB (VRAM often occupied by other workloads — owner
  manages/clears it; PoC needs **no** GPU: embeddings on CPU, LLM on the
  llama.cpp servers).
- Python: system 3.14.8; `uv` available at `~/.local/bin/uv`.
- LLM servers (llama.cpp, OpenAI-compatible):
  - `:8083` Qwen4-35B-A3B (MoE, 3B active) — **preferred for generation**
  - `:8084` Qwen3.8-27B-Q8 — fallback
- Web search: Firecrawl is blocked from this IP (VPN flag) without an API key;
  **Keenable (keyless)** works — use `keenable_search.py` from the ARIS tools
  dir for web research.

## 12. What "done" means

- All §9 blocks complete; demo script (§8) runs end-to-end on this machine.
- README tells the CV story: problem → decisions (with trade-offs) → results.
- `git push` to the GitLab remote.

## 13. Decision log (append-only)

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
| 2026-12-27 | Vector DB = LanceDB | agent, after 2026 web research (see §4.1); pending owner approval |
| 2026-12-27 | Primary LLM endpoint = `http://localhost:8083/v1` (Qwen4-35B-A3B: fast, non-thinking) | owner |
| 2026-12-27 | Spec-development only until owner approves `docs/PoC.md`; no code before approval | owner |
| 2026-12-27 | Wipe premature `uv init` scaffold; start clean at build time | owner |
| 2026-12-27 | 50/20 ingest split approved (small numbers → quick testing) | owner |
| 2026-12-27 | k=3 accepted after top-k mechanics + rationale explained (§4.5) | owner |
| 2026-12-27 | WebUI scope defined (§8.1/8.2); Gradio chosen as boilerplate fit (§8.3) | owner + agent |
| 2026-12-27 | `LLM_MODEL=Qwen4-35B-A3B` confirmed via :8083 `/v1/models` | agent |
| 2026-12-27 | LanceDB dir + model weights stay local for now; commit decision deferred | owner |
| 2026-12-27 | Docker out of scope until pipeline works; image build comes after | owner |
