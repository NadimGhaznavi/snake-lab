"""Trusted persistence process for the proposed Snake Lab 4.x development pod."""

import argparse
import json
import os
from pathlib import Path
import re

from prototypes.e1.interface.CatalogueDb import CatalogueDb
from prototypes.e2.activity.PodSidecar import PodSidecar
from prototypes.e2.interface.ExecutionDb import ExecutionDb
from prototypes.e2.entity import Approval
from prototypes.e2.interface.PodDb import ENDPOINT, check_target, connect_galera


class Milestones:
    """A sparse, best-effort signal for the joint restart exercise."""

    def send_json(self, event, flags):
        row = event.get("measurement", {})
        if row.get("episode") in (1, 400):
            try:
                print(json.dumps(dict(attempt=event["attempt"], epoch=row["episode"])), flush=True)
            except OSError:
                pass  # Losing the log reader cannot decide simulation success.


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", required=True, help="Operator-supplied Galera DNS name")
    parser.add_argument("--user", required=True, help="Dedicated runtime account")
    parser.add_argument("--delivery", type=Path, required=True)
    parser.add_argument("--simulation", required=True)
    parser.add_argument("--attempt", type=int, required=True)
    parser.add_argument("--namespace", required=True)
    parser.add_argument("--uid", required=True)
    args = parser.parse_args()
    if (not re.fullmatch("[0-9a-f]{32}", args.simulation) or args.attempt < 1
            or not args.namespace or not args.uid):
        parser.error("Invalid attempt identity")
    approval = Approval(os.environ["BMOPS_HISTORY"], os.environ["BMOPS_APPROVAL_REVISION"])
    database = os.environ["BMOPS_DATABASE"]
    check_target(approval, database)
    user = "snakelab4-sidecar" if approval.history == "primary" else "snakelab4-control-sidecar"
    if (args.host != ENDPOINT or args.user != user or args.delivery != Path("/private/database")
            or args.namespace != "snakelab4-dev"):
        parser.error("Unexpected managed delivery")
    db = connect_galera(host=ENDPOINT, port=3306, user=user, database=database, role="sidecar",
                        approval=approval, delivery=args.delivery)
    try:
        companion = PodSidecar(ExecutionDb(db), CatalogueDb(db), publisher=Milestones())
        result = companion.run_once(args.simulation, args.attempt, args.namespace, args.uid)
        print(json.dumps(result), flush=True)
    finally:
        db.close()


if __name__ == "__main__":
    main()
