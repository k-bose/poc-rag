from dataclasses import dataclass

from openai import OpenAI

from . import config as cfg
from .embedder import embed
from .store import CaseHit, CaseStore

SYSTEM_PROMPT = """You are a medical case-library assistant. Answer ONLY from the provided case
excerpts. Cite the case IDs you used in square brackets, e.g. [1234]. If the
provided excerpts do not contain the answer, reply that the case library has
no relevant case and cite nothing."""


@dataclass
class Answer:
    text: str
    sources: list[CaseHit]
    used_llm: bool


def build_prompt(question: str, hits: list[CaseHit]) -> tuple[str, str]:
    lines = [f"Question: {question}", "", "Case excerpts:"]
    for i, hit in enumerate(hits, start=1):
        lines.append(f"{i}. [uid={hit.uid}]")
        for label, value in [
            ("Indication", hit.indication),
            ("Findings", hit.findings),
            ("Impression", hit.impression),
        ]:
            if value:
                lines.append(f"   {label}: {value}")
    return SYSTEM_PROMPT, "\n".join(lines)


def answer(question: str, *, min_score: float | None = None) -> Answer:
    ms = min_score if min_score is not None else cfg.RETRIEVAL_MIN_SCORE
    vec = embed([question])[0].tolist()
    hits = CaseStore().search(vec, k=cfg.RETRIEVAL_K, min_score=ms, status="approved")
    if not hits:
        return Answer("No relevant case in the library for this query.", [], False)
    system, user = build_prompt(question, hits)
    client = OpenAI(base_url=cfg.LLM_BASE_URL, api_key=cfg.LLM_API_KEY)
    completion = client.chat.completions.create(
        model=cfg.LLM_MODEL,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        temperature=cfg.GEN_TEMPERATURE,
        max_tokens=cfg.GEN_MAX_TOKENS,
    )
    return Answer(completion.choices[0].message.content, hits, True)
