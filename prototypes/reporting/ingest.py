"""One consumer per reporting directory. A transient failure leaves work pending."""

import json
from pathlib import Path
import sys
import time

import pymysql

from prototypes.reporting.queue import sync_directory


def drain(root: Path, store) -> int:
    pending = root / "pending"
    count = 0
    for path in sorted(pending.glob("*.json")):
        try:
            item = json.loads(path.read_bytes())
            key = item["simulation_id"]
            digest = store.publish(key, item["record"])
        except (ValueError, TypeError, KeyError, IndexError, OverflowError, AttributeError,
                RecursionError, pymysql.DataError, pymysql.IntegrityError) as error:
            target = root / "rejected" / path.name
            print(f"Rejected {path.name} ({type(error).__name__})", file=sys.stderr, flush=True)
        else:
            target = root / "archive" / (key + "-" + digest + ".json")
            print(f"Indexed {key} {digest}", flush=True)
            count += 1
        path.replace(target)
        sync_directory(target.parent)
        sync_directory(pending)
    return count


def watch(root: Path, store):
    for name in ("pending", "archive", "rejected"):
        (root / name).mkdir(mode=0o700, exist_ok=True)
    while True:
        drain(root, store)
        time.sleep(2)
