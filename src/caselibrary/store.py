import os
from dataclasses import asdict, dataclass
from pathlib import Path

import lancedb
import pyarrow as pa

DEFAULT_LANCEDB_DIR = Path(__file__).resolve().parents[2] / "data" / "lancedb"

CASES_SCHEMA = pa.schema(
    [
        pa.field("uid", pa.int64()),
        pa.field("text", pa.string()),
        pa.field("mesh", pa.list_(pa.string())),
        pa.field("indication", pa.string()),
        pa.field("comparison", pa.string()),
        pa.field("findings", pa.string()),
        pa.field("impression", pa.string()),
        pa.field("status", pa.string()),
        pa.field("vector", pa.list_(pa.float32(), 768)),
    ]
)


@dataclass
class CaseRecord:
    uid: int
    text: str
    mesh: list[str]
    indication: str | None
    comparison: str | None
    findings: str | None
    impression: str | None
    status: str
    vector: list[float]


@dataclass
class CaseHit:
    uid: int
    score: float
    mesh: list[str]
    indication: str | None
    comparison: str | None
    findings: str | None
    impression: str | None


class CaseStore:
    def __init__(self, data_dir: str | None = None):
        resolved = data_dir or os.environ.get("LANCEDB_DIR") or str(DEFAULT_LANCEDB_DIR)
        self._db = lancedb.connect(resolved)
        if "cases" in self._db.table_names():
            self._table = self._db.open_table("cases")
        else:
            self._table = self._db.create_table("cases", schema=CASES_SCHEMA)

    def upsert_cases(self, records: list[CaseRecord]) -> None:
        if not records:
            return
        (
            self._table.merge_insert("uid")
            .when_matched_update_all()
            .when_not_matched_insert_all()
            .execute([asdict(r) for r in records])
        )

    def search(
        self,
        query_vector: list[float],
        *,
        k: int = 3,
        min_score: float = 0.0,
        status: str = "approved",
    ) -> list[CaseHit]:
        rows = (
            self._table.search(query_vector)
            .metric("cosine")
            .where(f"status = '{status}'")
            .limit(k)
            .to_list()
        )
        hits = [
            CaseHit(
                uid=row["uid"],
                score=1.0 - row["_distance"],
                mesh=row["mesh"],
                indication=row["indication"],
                comparison=row["comparison"],
                findings=row["findings"],
                impression=row["impression"],
            )
            for row in rows
            if 1.0 - row["_distance"] >= min_score
        ]
        hits.sort(key=lambda h: h.score, reverse=True)
        return hits

    def list_cases(self) -> list[CaseRecord]:
        return [CaseRecord(**row) for row in self._table.to_lance().to_table().to_pylist()]

    def set_status(self, uid: int, status: str) -> None:
        if status not in {"approved", "pending"}:
            raise ValueError(f"status must be 'approved' or 'pending', got {status!r}")
        if self._table.count_rows(f"uid = {uid}") == 0:
            raise KeyError(uid)
        self._table.update(where=f"uid = {uid}", values={"status": status})

    def count(self) -> int:
        return self._table.count_rows()
