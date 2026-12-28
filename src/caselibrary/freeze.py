import argparse
import os
import random
import sys
from pathlib import Path

import pyarrow.parquet as pq

DEFAULT_DATA_DIR = "/mnt/hdd-r0/plaksha-confai26/data/open-i"
EXPECTED_UID_COUNT = 3851
SEED = 42
FROZEN_PATH = Path(__file__).resolve().parents[2] / "data" / "frozen_uids.json"


def load_uids(data_dir):
    uids = []
    for path in sorted(Path(data_dir).glob("*.parquet")):
        uids.extend(pq.read_table(path, columns=["uid"]).column("uid").to_pylist())
    return uids


def validate_uids(uids):
    if len(uids) != EXPECTED_UID_COUNT:
        raise ValueError(f"expected {EXPECTED_UID_COUNT} uids, got {len(uids)}")
    if any(type(u) is not int for u in uids):
        raise ValueError("non-int uid in dataset")
    if len(set(uids)) != len(uids):
        raise ValueError(f"duplicate uids: {len(uids) - len(set(uids))} extras")


def format_frozen(uids):
    return "[\n" + ",\n".join(str(u) for u in uids) + "\n]\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="caselibrary.freeze")
    parser.add_argument(
        "--force", action="store_true", help="overwrite existing frozen_uids.json"
    )
    parser.add_argument("--data-dir", default=None, help="override OPENI_DATA_DIR")
    args = parser.parse_args(argv)

    data_dir = args.data_dir or os.environ.get("OPENI_DATA_DIR") or DEFAULT_DATA_DIR
    print(f"data dir: {data_dir}")

    uids = load_uids(data_dir)
    validate_uids(uids)

    frozen = list(uids)
    random.Random(SEED).shuffle(frozen)

    if FROZEN_PATH.exists() and not args.force:
        print(f"refusing to overwrite {FROZEN_PATH} (use --force)", file=sys.stderr)
        return 1
    FROZEN_PATH.parent.mkdir(parents=True, exist_ok=True)
    FROZEN_PATH.write_text(format_frozen(frozen))
    print(f"froze {len(frozen)} uids -> {FROZEN_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
