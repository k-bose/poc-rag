import argparse
import json
from pathlib import Path

FROZEN_PATH = Path(__file__).resolve().parents[2] / "data" / "frozen_uids.json"


def load_frozen_uids():
    if not FROZEN_PATH.exists():
        raise FileNotFoundError(
            f"{FROZEN_PATH} not found — run caselibrary.freeze first"
        )
    return json.loads(FROZEN_PATH.read_text())


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="caselibrary.ingest")
    parser.add_argument(
        "--count", type=int, required=True, help="first N frozen uids to ingest"
    )
    args = parser.parse_args(argv)

    uids = load_frozen_uids()[: args.count]
    print(f"ingesting first {len(uids)} frozen uids")

    # next: load rows → build texts → batch embed → upsert → summary
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
