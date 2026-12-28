import argparse
import json
from pathlib import Path

from . import config as cfg
from .embedder import embed
from .store import CaseStore

EVAL_DIR = Path(__file__).resolve().parents[2] / "eval"
DEFAULT_FILE = EVAL_DIR / "test_questions.json"
RESULTS_PATH = EVAL_DIR / "results.json"


def is_hit(gold_uids, retrieved_uids) -> bool:
    return any(uid in retrieved_uids for uid in gold_uids)


def load_questions(path: Path) -> list[dict]:
    questions = json.loads(path.read_text())
    for q in questions:
        if not {"id", "question", "gold_uids"} <= q.keys():
            raise ValueError(f"question entry missing keys: {q}")
    return questions


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="caselibrary.eval")
    parser.add_argument("--file", type=Path, default=DEFAULT_FILE, help="questions JSON")
    args = parser.parse_args(argv)

    questions = load_questions(args.file)
    store = CaseStore()

    per_question = []
    for q in questions:
        vec = embed([q["question"]])[0].tolist()
        hits = store.search(vec, k=cfg.RETRIEVAL_K, min_score=cfg.RETRIEVAL_MIN_SCORE, status="approved")
        retrieved = [h.uid for h in hits]
        per_question.append(
            {
                "id": q["id"],
                "question": q["question"],
                "retrieved_uids": retrieved,
                "gold_uids": q["gold_uids"],
                "hit": is_hit(q["gold_uids"], retrieved),
            }
        )

    total = len(per_question)
    hits = sum(1 for r in per_question if r["hit"])
    results = {
        "file": str(args.file),
        "k": cfg.RETRIEVAL_K,
        "min_score": cfg.RETRIEVAL_MIN_SCORE,
        "hit_rate": hits / total if total else 0.0,
        "total": total,
        "hits": hits,
        "per_question": per_question,
    }
    RESULTS_PATH.write_text(json.dumps(results, indent=2) + "\n")

    print(f"hit_rate@{cfg.RETRIEVAL_K} = {hits}/{total} ({hits / total * 100:.0f}%)")
    misses = [r for r in per_question if not r["hit"]]
    for r in misses:
        print(f"  MISS id={r['id']}: {r['question']} (gold={r['gold_uids']}, retrieved={r['retrieved_uids']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
