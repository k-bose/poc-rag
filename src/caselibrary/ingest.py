import argparse
import json
import os
import sys
from pathlib import Path

import pyarrow.parquet as pq

from .embedder import embed
from .store import CaseRecord, CaseStore

DEFAULT_DATA_DIR = "/mnt/hdd-r0/plaksha-confai26/data/open-i"
FROZEN_PATH = Path(__file__).resolve().parents[2] / "data" / "frozen_uids.json"
ROW_COLUMNS = ["uid", "MeSH", "indication", "comparison", "findings", "impression"]


def load_frozen_uids():
    if not FROZEN_PATH.exists():
        raise FileNotFoundError(f"{FROZEN_PATH} not found — run caselibrary.freeze first")
    return json.loads(FROZEN_PATH.read_text())


def load_rows(data_dir, uids):
    wanted = set(uids)
    rows = {}
    for path in sorted(Path(data_dir).glob("*.parquet")):
        table = pq.read_table(path, columns=ROW_COLUMNS)
        for row in table.to_pylist():
            if row["uid"] in wanted:
                rows[row["uid"]] = row
    return rows


def build_text(row):
    if row["findings"] is None and row["impression"] is None:
        return None
    lines = []
    for label, key in [
        ("Indication", "indication"),
        ("Comparison", "comparison"),
        ("Findings", "findings"),
        ("Impression", "impression"),
    ]:
        value = row[key]
        if value:
            lines.append(f"{label}: {value}")
    lines.append(f"MeSH: {row['MeSH']}")
    return "\n".join(lines)


def build_record(uid, row, text, vector):
    return CaseRecord(
        uid=uid,
        text=text,
        mesh=[t.strip() for t in row["MeSH"].split(";")],
        indication=row["indication"],
        comparison=row["comparison"],
        findings=row["findings"],
        impression=row["impression"],
        status="approved",
        vector=vector,
    )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="caselibrary.ingest")
    parser.add_argument("--count", type=int, required=True, help="first N frozen uids to ingest")
    args = parser.parse_args(argv)

    data_dir = os.environ.get("OPENI_DATA_DIR") or DEFAULT_DATA_DIR

    uids = load_frozen_uids()[: args.count]
    print(f"ingesting first {len(uids)} frozen uids")

    rows = load_rows(data_dir, uids)
    print(f"loaded {len(rows)} rows from {data_dir}")

    pairs = []  # (uid, text) — kept paired so vectors[i] maps to pairs[i]
    for uid in uids:
        if uid not in rows:
            raise ValueError(f"frozen uid {uid} not found in parquet shards")
        text = build_text(rows[uid])
        if text is None:
            print(f"skipped uid={uid}: no findings and no impression", file=sys.stderr)
            continue
        pairs.append((uid, text))
    print(f"built {len(pairs)} texts ({len(uids) - len(pairs)} skipped)")

    vectors = embed([text for _, text in pairs])
    records = [
        build_record(uid, rows[uid], text, vectors[i].tolist())
        for i, (uid, text) in enumerate(pairs)
    ]

    store = CaseStore()
    store.upsert_cases(records)

    print(f"ingested {len(uids)} uids → {len(records)} records ({len(uids) - len(records)} skipped); table size = {store.count()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
