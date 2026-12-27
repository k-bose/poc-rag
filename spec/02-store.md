# 02 — Store (LanceDB)

> Agent-facing build spec. Scope: `src/caselibrary/store.py`. For the *why*:
> `docs/PoC.md` §4.1. Status: **APPROVED 2026-12-27**.

## Choice (fixed)

**LanceDB**, embedded/in-process, disk-based (Lance columnar format). No
server, no daemon. At our scale (≤70 vectors) it does exact search — no ANN
index is created, so ANN-recall caveats do not apply. Disk-based means the
pipeline that indexes 50 reports today indexes the full 3,851 (or Open-i's
2.5M) later with zero code change.

Rejected: Chroma (HNSW RAM-resident; company pivoting away), sqlite-vec
(pre-1.0, brute-force only, weak filter language), Qdrant local mode
(crippled half of the server), FAISS (persistence/metadata/filters all DIY).

## Location

- Data dir: env `LANCEDB_DIR`, default `data/lancedb/`. **Never committed**
  (in `.gitignore`, spec 06).
- Single table: `cases`, schema per spec 01 §Record schema.

## store.py API

```python
class CaseStore:
    def __init__(self, data_dir: str | None = None)  # None → cfg.LANCEDB_DIR
    def upsert_cases(self, records: list[CaseRecord]) -> None
        # merge on `uid`: insert new, replace existing
    def search(self, query_vector: list[float], *, k: int = 3,
               min_score: float = 0.0,
               status: str = "approved") -> list[CaseHit]
        # CaseHit: uid (int), score (float, cosine), mesh, indication,
        # comparison, findings, impression
        # 1) filter `status == status` executed BEFORE vector search
        # 2) keep score >= min_score
        # 3) return top-k by score descending
    def list_cases(self) -> list[CaseRecord]  # for the case browser
    def set_status(self, uid: int, status: str) -> None
        # status in {"approved", "pending"}
    def count(self) -> int
```

## Behavior rules

- `search` with no rows matching the status filter returns `[]` — it never
  falls back to an unfiltered search (the sign-off gate is absolute).
- `set_status` on an unknown uid raises `KeyError`.
- `upsert_cases` is idempotent per uid.
- The store is the **only** handoff between the ingest and query phases — no
  in-memory cache of vectors outside a single request.

## Acceptance criteria

- [ ] Upsert the same uid twice with different vectors → 1 row, newest
      vector wins.
- [ ] `search(k=3)` returns ≤3 hits, scores descending.
- [ ] A case set to `pending` is excluded from
      `search(status="approved")` immediately (no re-index).
- [ ] `min_score=0.99` on random queries returns `[]`.
- [ ] `count()` matches the rows actually in the table after upserts and
      skips.
