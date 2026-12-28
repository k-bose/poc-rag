# 03 — Retrieval & Generation

> Agent-facing build spec. Scope: `src/caselibrary/config.py`,
> `src/caselibrary/rag.py`. For the *why*: `docs/PoC.md` §4.5–4.6.
> Status: **APPROVED 2026-12-27**.

## config.py

Env-driven (`.env` via python-dotenv), all keys with defaults:

| Key | default | meaning |
|---|---|---|
| `LLM_BASE_URL` | `http://localhost:8083/v1` | OpenAI-compatible server |
| `LLM_API_KEY` | `llama` | |
| `LLM_MODEL` | `Qwen4-35B-A3B` | model id exactly as served |
| `EMBED_MODEL` | `sentence-transformers/embeddinggemma-300m-medical` | |
| `OPENI_DATA_DIR` | `/mnt/hdd-r0/plaksha-confai26/data/open-i` | |
| `LANCEDB_DIR` | `data/lancedb` | |
| `RETRIEVAL_K` | `3` | top-k |
| `RETRIEVAL_MIN_SCORE` | `0.30` | cosine threshold (starting point, not a calibrated value) |
| `GEN_TEMPERATURE` | `0.1` | |
| `GEN_MAX_TOKENS` | `512` | |

## rag.py

```python
@dataclass
class Answer:
    text: str
    sources: list[CaseHit]  # what was actually passed to the prompt (0–k)
    used_llm: bool          # False on the canned-reply path

def answer(question: str, *, min_score: float | None = None) -> Answer
```

`answer()` steps:

1. `min_score = min_score if min_score is not None else cfg.RETRIEVAL_MIN_SCORE`
2. Embed the question (same embedder as ingest, spec 01).
3. `hits = store.search(vec, k=cfg.RETRIEVAL_K, min_score=min_score,
   status="approved")`.
4. **If `hits` is empty → return the canned reply, no LLM call:**
   `Answer("No relevant case in the library for this query.", [], False)`.
5. Build the prompt (below) and call the LLM: `openai` client,
   `chat.completions.create(model=cfg.LLM_MODEL,
   temperature=cfg.GEN_TEMPERATURE, max_tokens=cfg.GEN_MAX_TOKENS)`.
6. Return `Answer(llm_text, hits, True)`.

## Prompt template (verbatim)

System:

```
You are a medical case-library assistant. Answer ONLY from the provided case
excerpts. Cite the case IDs you used in square brackets, e.g. [1234]. If the
provided excerpts do not contain the answer, reply that the case library has
no relevant case and cite nothing.
```

User:

```
Question: {question}

Case excerpts:
1. [uid={uid}]
   Indication: {indication}
   Findings: {findings}
   Impression: {impression}
2. ...
```

- Excerpt lines with null values are omitted (same rule as the text
  template, spec 01).
- Numbering is 1-based, in retrieval-rank order.

## Endpoint rules

- Primary `:8083` (`Qwen4-35B-A3B`). Fallback `:8084` (`Qwen3.8-27B-Q8`) is
  a **manual `.env` change only** — no automatic failover, no cross-endpoint
  retry.
- No reasoning/thinking mode. No RAG framework — plain `openai` client plus
  ~100 lines.

## Acceptance criteria

- [ ] Config defaults match the table above (unit test with no `.env`
      present).
- [ ] Empty-hit path: with `min_score=1.0`, `answer()` returns the canned
      text, `used_llm=False`, and no LLM request is made (assert the client
      is never called).
- [ ] The prompt contains the system instruction verbatim and one numbered
      excerpt per hit, each headed `[uid=N]`.
- [ ] Live smoke (integration, requires `:8083` up): a question about content
      present in the 50 ingested cases returns `used_llm=True` and at least
      one `[uid]` citation that appears in `sources`.
