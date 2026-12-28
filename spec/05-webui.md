# 05 — WebUI (Gradio)

> Agent-facing build spec. Scope: `app.py` (single file at repo root). For
> the *why*: `docs/PoC.md` §8. Status: **APPROVED 2026-12-27**.

## Fixed choices

- **Gradio**, `gr.Blocks` layout — **not** `ChatInterface` (it cannot render
  interactive accordions inside chat bubbles).
- Single file `app.py`, ~150–250 lines, no build step, no JS.
- Serves at `localhost:7860` (`demo.launch()`).
- On-prem story: the app talks only to the local store and the local LLM
  endpoint from config.

## Layout

```
+---------------------------------------------+---------------------------+
|  Chat (gr.Chatbot + gr.Textbox + Submit)    |  Sources (3× gr.Accordion)|
|  assistant messages carry [uid] citations   |  one per retrieved case:  |
|                                             |  Case {uid} → indication, |
|                                             |  findings, impression,    |
|                                             |  MeSH                     |
+---------------------------------------------+---------------------------+
|  Threshold slider (0–1, step 0.05, default 0.30)                         |
|  [Ingest +20] button   Status line: N cases · embed model · LLM endpoint |
+--------------------------------------------------------------------------------+
|  Case browser: gr.Dataframe (uid, MeSH, status, findings excerpt ≤120 chars)|
|  status column editable (approved ↔ pending)                               |
+--------------------------------------------------------------------------------+
```

## Components & behavior

1. **Chat panel** — submit question → `rag.answer(question,
   min_score=slider.value)` → append assistant message (answer text with
   `[uid]` citations). The canned reply renders as-is.
2. **Sources panel** — after each answer, populate one accordion per hit in
   `Answer.sources` (max 3): header `Case {uid}`, body = indication /
   findings / impression / MeSH (null lines omitted). Cleared on the canned
   reply.
3. **Ingest +20 button** — runs ingest with `--count 70` (Option A full
   re-run, spec 01) in-process; progress via `gr.Progress`; on success:
   disable the button, label → `Ingested (70)`, refresh case browser +
   status line; new cases immediately retrievable. A second click is a
   no-op.
4. **Case browser** — `gr.Dataframe` from `store.list_cases()`: columns
   `uid, MeSH, status, findings (excerpt ≤120 chars)`; `edit=True` on the
   `status` column; a status-cell edit calls `store.set_status(uid, value)`
   and refreshes the row. This is the live sign-off-gate demo.
5. **Threshold slider** — `gr.Slider(0, 1, value=cfg.RETRIEVAL_MIN_SCORE,
   step=0.05)`; read on every chat submission.
6. **Status line** — `f"{store.count()} cases indexed · embeddings:
   {cfg.EMBED_MODEL} · LLM: {cfg.LLM_MODEL} @ {cfg.LLM_BASE_URL}"`;
   refreshed on load and after ingest/status changes.

## Out of scope (README roadmap only — do not build)

Auth/roles, real sign-off workflow (approval trail, comments), case editing,
synthetic-case creation, multi-conversation history, X-ray image display,
theming/branding.

## Demo script (what the owner shows)

1. Chat: *"What findings support a normal chest X-ray impression?"* → answer
   cites 3 uids; Sources panel shows the 3 expandable cases.
2. Click **Ingest +20** → 50 → 70 → ask the `demo_incremental` question → it
   now retrieves the new case.
3. Toggle one case to `pending` in the case browser → ask a question that
   gold-maps to it → it drops out of retrieval (sign-off gate).
4. Slide the threshold to 1.0 → canned "no relevant case" reply (relevance
   gate).
5. Show `eval/results.json` → the hit-rate@3 number from the README.

## Acceptance criteria

- [ ] `python app.py` serves at localhost:7860 with all six components
      present.
- [ ] Chat round-trip: the answer contains `[uid]` citations, all of which
      appear in the Sources panel.
- [ ] Threshold slider at 1.0 → canned reply, Sources panel empty.
- [ ] Ingest +20: table grows 50 → 70 (minus skips), button disabled
      afterwards, second click is a no-op.
- [ ] Status toggle: the toggled case disappears from chat retrieval
      immediately.
- [ ] Single file, no JS, no build step.
