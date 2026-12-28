# Case Library RAG — Pipeline Flow

End-to-end flow of the built codebase (specs 01–04): raw Open-I parquet shards →
`freeze.py` (committed uid order) → `ingest.py` (project, template, embed, upsert)
→ LanceDB `cases` table → two consumers: `rag.answer` (embed question →
`store.search` → canned no-hit path or llama.cpp generation with `[uid]`
citations) and `eval.py` (gold questions → `store.search` with the app's exact
parameters → hit-rate@k → committed `results.json`; retrieval-only, no LLM).
`config.py` supplies env-driven settings to every stage (dashed).

```mermaid
flowchart TD
  subgraph SRC["Raw data (fixed, pre-de-identified)"]
    PQ[("5 parquet shards<br/>Open-I · 3,851 rows<br/>report text + image bytes")]
  end

  subgraph FREEZE["1 · freeze.py (run once)"]
    F1["read uid column only<br/>(pyarrow projection)"]
    F2["validate: 3,851 · int · unique"]
    F3["seeded shuffle (seed=42)"]
    F1 --> F2 --> F3
  end

  FJSON[("data/frozen_uids.json<br/>committed · never reshuffled")]

  subgraph INGEST["2 · ingest.py --count N (idempotent re-run)"]
    I1["load frozen uids<br/>take first N"]
    I2["load_rows: 6-column projection<br/>(image columns never read)"]
    I3{"build_text skip rule:<br/>findings AND impression<br/>both null?"}
    I4["text template<br/>Indication / Comparison / Findings /<br/>Impression / MeSH (null lines dropped)"]
    I5["embedder.embed (batch)<br/>embeddinggemma-300m-medical · CPU<br/>768-dim unit vectors"]
    I6["build_record → CaseRecord<br/>status = approved"]
    I7["store.upsert_cases<br/>merge on uid"]
    I1 --> I2 --> I3
    I3 -->|yes| SKIP["skip row + warn<br/>skipped uid=..."]
    I3 -->|no| I4 --> I5 --> I6 --> I7
  end

  subgraph STORE["3 · store.py — LanceDB (data/lancedb)"]
    TBL[("table cases<br/>uid · text · mesh · report fields ·<br/>status · vector fixed_size_list[768]")]
  end

  subgraph RAG["4 · rag.py — answer(question)"]
    Q0["user question"]
    R1["embed question<br/>(same embedder as ingest)"]
    Q1["store.search(query_vector)<br/>cosine · status filter before search ·<br/>min_score · top-k CaseHit desc"]
    R2{"hits empty?"}
    R3["canned reply<br/>used_llm = False (no LLM call)"]
    R4["build_prompt<br/>system (verbatim) + numbered<br/>[uid=N] excerpts · null lines omitted"]
    R5["llama.cpp :8083<br/>Qwen4-35B-A3B · temp 0.1 · max 512<br/>failover = manual .env change only"]
    R6["Answer(text, sources, used_llm)<br/>[uid] citations"]
    Q0 --> R1 --> Q1 --> R2
    R2 -->|yes| R3
    R2 -->|no| R4 --> R5 --> R6
  end

  subgraph EVAL["5 · eval.py — hit-rate@k (retrieval-only, no LLM)"]
    E0["test_questions.json<br/>~15 gold questions<br/>(authored from ingested texts)"]
    E1["embed question<br/>(same embedder)"]
    E2["store.search<br/>same k / min_score / status as app"]
    E3["hit-rate@k<br/>hit = any gold uid in top-k"]
    E4[("eval/results.json<br/>committed · hit_rate + per-question<br/>retrieved_uids audit trail")]
    E0 --> E1 --> E2 --> E3 --> E4
  end

  CFG["config.py — env-driven (.env)<br/>LLM_* · EMBED_MODEL · OPENI_DATA_DIR · LANCEDB_DIR ·<br/>RETRIEVAL_K · RETRIEVAL_MIN_SCORE · GEN_*"]

  PQ --> F1
  F3 --> FJSON
  FJSON --> I1
  PQ --> I2
  I7 --> TBL
  TBL -.-> Q1
  TBL -.-> E2
  CFG -.-> FREEZE
  CFG -.-> INGEST
  CFG -.-> STORE
  CFG -.-> RAG
  CFG -.-> EVAL

  classDef raw fill:#E8F5E9,stroke:#10B981,color:#1F2937
  classDef freeze fill:#EFF6FF,stroke:#2563EB,color:#1F2937
  classDef ingest fill:#F5F3FF,stroke:#7C3AED,color:#1F2937
  classDef store fill:#FFF7ED,stroke:#EA580C,color:#1F2937
  classDef rag fill:#FDF2F8,stroke:#DB2777,color:#1F2937
  classDef eval fill:#ECFEFF,stroke:#0891B2,color:#1F2937
  classDef cfg fill:#F1F5F9,stroke:#64748B,color:#1F2937
  classDef artifact fill:#FEF9C3,stroke:#CA8A04,color:#1F2937

  class PQ raw
  class F1,F2,F3 freeze
  class I1,I2,I3,I4,I5,I6,I7,SKIP ingest
  class TBL store
  class Q0,R1,Q1,R2,R3,R4,R5,R6 rag
  class E0,E1,E2,E3,E4 eval
  class CFG cfg
  class FJSON artifact
```
