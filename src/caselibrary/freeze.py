import argparse
import os

DEFAULT_DATA_DIR = "/mnt/hdd-r0/plaksha-confai26/data/open-i"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="caselibrary.freeze")
    parser.add_argument("--force", action="store_true",
                        help="overwrite existing frozen_uids.json")
    parser.add_argument("--data-dir", default=None,
                        help="override OPENI_DATA_DIR")
    args = parser.parse_args(argv)

    data_dir = args.data_dir or os.environ.get("OPENI_DATA_DIR") or DEFAULT_DATA_DIR
    print(f"data dir: {data_dir}")

    # next: load uids → validate → shuffle → write
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
