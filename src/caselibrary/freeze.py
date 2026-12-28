import argparse
import os
import random
from pathlib import Path

import pyarrow.parquet as pq

DEFAULT_DATA_DIR = "/mnt/hdd-r0/plaksha-confai26/data/open-i"
EXPECTED_UID_COUNT = 3851
SEED = 42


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


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="caselibrary.freeze")
    parser.add_argument("--force", action="store_true",
                        help="overwrite existing frozen_uids.json")
    parser.add_argument("--data-dir", default=None,
                        help="override OPENI_DATA_DIR")
    args = parser.parse_args(argv)

    data_dir = args.data_dir or os.environ.get("OPENI_DATA_DIR") or DEFAULT_DATA_DIR
    print(f"data dir: {data_dir}")

    uids = load_uids(data_dir)
    validate_uids(uids)

    frozen = list(uids)
    random.Random(SEED).shuffle(frozen)

    # next: write frozen_uids.json (refuse overwrite without --force)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
