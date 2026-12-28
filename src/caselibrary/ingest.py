import argparse
import json
import os
from pathlib import Path

import pyarrow.parquet as pq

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


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="caselibrary.ingest")
    parser.add_argument("--count", type=int, required=True, help="first N frozen uids to ingest")
    args = parser.parse_args(argv)

    data_dir = os.environ.get("OPENI_DATA_DIR") or DEFAULT_DATA_DIR

    uids = load_frozen_uids()[: args.count]
    print(f"ingesting first {len(uids)} frozen uids")

    rows = load_rows(data_dir, uids)
    print(f"loaded {len(rows)} rows from {data_dir}")

    # next: build texts → batch embed → upsert → summary
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
