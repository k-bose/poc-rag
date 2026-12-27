# 01 — Data & Ingest

> Agent-facing build spec. Scope: `src/caselibrary/freeze.py`,
> `src/caselibrary/ingest.py`, `src/caselibrary/embedder.py`,
> `data/frozen_uids.json`. For the *why*: `docs/PoC.md` §4.3–4.4, §4.10–4.12.
> Status: **APPROVED 2026-12-27**.

## Dataset facts (verified 2026-12-27 — trust these, do not re-verify)

- Path: `/mnt/hdd-r0/plaksha-confai26/data/open-i/` (env: `OPENI_DATA_DIR`).
- 5 parquet shards (`train-0000X-of-00005-*.parquet`), **3,851 rows total**
  (771/770/770/770/770), ~2.1GB (image bytes dominate).
- Exact schema:

| Column | dtype | Notes |
|---|---|---|
| `uid` | int64 | sequential 1–3,851, **unique**, never null |
| `MeSH` | string | semicolon-joined terms, e.g. `"Cardiomegaly/borderline;Pulmonary Artery/enlarged"`; never null |
| `Problems` | string | **unused by this project** |
| `image` | string | modality label, e.g. `"Xray Chest PA and Lateral"`; not stored |
| `indication` | string | null in 86 rows (2.2%) |
| `comparison` | string | null in 1,166 rows (30.3%); literal `"None."` is a real value, not a null |
| `findings` | string | null in 514 rows (13.3%) |
| `impression` | string | null in 31 rows (0.8%) |
| `img_frontal` | binary | ~300KB avg; **never read** |
| `img_lateral` | binary | ~300KB avg; **never read** |

- No empty strings anywhere; missing values are nulls only.
- Text is pre-de-identified (`XXXX` tokens) — do not build any de-id logic.

## freeze.py — `python -m caselibrary.freeze`

Run once; output committed to git (the audit artifact).

1. Read **only the `uid` column** of every parquet shard in `OPENI_DATA_DIR`
   (pyarrow column selection — never load image columns).
2. Concatenate and verify: 3,851 uids, all int, all unique. On mismatch:
   raise with a clear message.
3. Seeded shuffle: `random.Random(42).shuffle(uids)`.
4. Write `data/frozen_uids.json`: a JSON array of 3,851 ints in shuffled
   order, pretty-printed (one uid per line) for git-diff friendliness.
5. If `data/frozen_uids.json` already exists: **refuse to overwrite** (exit
   non-zero with a message) unless `--force` is passed.

**Invariant:** the frozen order is never reshuffled; `ingest.py` always
draws from this list in order.

## Text template (fixed)

One document per report. Labeled sections; **null/empty lines skipped**:

```
Indication: {indication}
Comparison: {comparison}
Findings: {findings}
Impression: {impression}
MeSH: {MeSH verbatim}
```

- `Problems` is never included.
- If both `findings` and `impression` are null → **skip the row entirely**
  and log a warning: `skipped uid={uid}: no findings and no impression`.

## ingest.py — `python -m caselibrary.ingest --count N`

**Semantics (Option A — full re-run, idempotent upsert):** process the first
N uids of the frozen list — re-read, re-embed, and upsert **all** N, with no
skip for already-indexed uids. Re-runs are idempotent (deterministic
embeddings → identical vectors; upsert merges on `uid`). The corpus never
shrinks; a `--count` smaller than a previous run is still "first N" and
deletes nothing.

Steps:

1. Load `data/frozen_uids.json`; take `uids[:N]`.
2. Build a `uid → row` lookup: scan shards reading **only** the columns
   `[uid, MeSH, indication, comparison, findings, impression]`.
3. For each uid in frozen order: build `text` per template; apply the
   skip+warn rule; split `MeSH` on `";"` → `mesh` list (strip each term);
   build the record (schema below).
4. Embed all `text` values in one batch via the embedder.
5. Upsert records into the LanceDB table `cases` (spec 02).
6. Log summary: `ingested {N} uids → {M} records ({K} skipped); table size = {T}`.

## embedder.py

- `SentenceTransformer("sentence-transformers/embeddinggemma-300m-medical")`
  (env override: `EMBED_MODEL`).
- In-process, CPU. `encode(texts, normalize_embeddings=True)` → 768-dim f32
  unit vectors (cosine similarity = dot product).
- `max_seq_length` 1024 (model default; do not truncate below it).
- Lazy singleton: load once per process (the ~1.21GB download happens on
  first use).

## Record schema (table `cases`)

| Field | type | notes |
|---|---|---|
| `uid` | int64 | unique key for upsert |
| `text` | str | template output |
| `mesh` | list[str] | `MeSH` split on `";"`, each term stripped |
| `indication` | str \| null | |
| `comparison` | str \| null | |
| `findings` | str \| null | |
| `impression` | str \| null | |
| `status` | str | `"approved"` on ingest (public data); settable to `"pending"` |
| `vector` | fixed_size_list[768] f32 | unit vector |

## Acceptance criteria

- [ ] `freeze` on the real dataset writes a 3,851-int JSON array; re-running
      without `--force` exits non-zero.
- [ ] `freeze` is deterministic: two fresh runs (file deleted between) produce
      byte-identical files.
- [ ] Template builder: row with all fields → 5 lines; row with null
      `findings` → 4 lines and no `Findings:` line; row with null findings
      AND null impression → returns skip.
- [ ] `ingest --count 50` on real data: table `cases` contains exactly the
      first 50 frozen uids minus skipped rows; every vector has L2 norm ≈ 1.
- [ ] Re-running `ingest --count 50`: table size unchanged, no duplicates.
- [ ] Ingest of 50 completes quickly on this host once the model is cached
      (image columns are never loaded).
