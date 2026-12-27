"""One owner operation per invocation, scoped to the approved snakelab4/dev release."""

import argparse
import json
from pathlib import Path
import re
import subprocess

from prototypes.e1.activity.Catalogue import Catalogue
from prototypes.e1.demo import HERE
from prototypes.e1.entity import Role
from prototypes.e1.interface.CatalogueDb import CatalogueDb
from prototypes.e1.interface.LocalWorker import LocalWorker
from prototypes.e2.activity.Admission import Admission
from prototypes.e2.interface.PodDb import connect_galera
from prototypes.e3.activity.Controller import Controller
from prototypes.e3.interface.AttemptDb import AttemptDb
from prototypes.e3.interface.Pine import Pine, ROOT, Unconfirmed, require


def register(catalogue):
    service = Catalogue(catalogue, LocalWorker())
    modules = [(role, HERE / "builtin" / f"{role}.py", 1) for role in Role]
    modules.append((Role.REPLAY, HERE / "examples/recent_replay.py", 2))
    for role, path, version in modules:
        source = path.read_text()
        receipt = service.register(role, source, builtin=version == 1)
        if receipt.error or receipt.version != version or catalogue.read(role, version).source != source:
            raise ValueError(f"Review registration for {role} v{version}")
    return {"builtin_versions": 1, "replacement_replay": 2}


def verify_checkout(pine):
    def output(*args):
        return subprocess.check_output(args, cwd=ROOT, text=True).strip()

    require(re.fullmatch(r"0\.6\.\d+", output("bmops", "--version")), "Use Pine 0.6.x")
    commit = pine.image["git_commit"]
    require(output("git", "rev-parse", f"refs/tags/{pine.image['tag']}^{{commit}}") == commit
            and output("git", "rev-parse", "HEAD") == commit
            and not output("git", "status", "--porcelain"), "Use a clean, reviewed release checkout")


def execute(args):
    pine = Pine(**json.loads(args.release.read_text()))
    verify_checkout(pine)
    if args.action == "preflight":
        pine.check("start-attempt")
        return {"publication": "verified", "start_offer": True}
    if args.action == "submit":
        allow_new = pine.available("start-attempt")
    if args.action == "register":
        pine.verify_publication()
    db = connect_galera(host=args.host, port=3306, delivery=args.delivery,
                        user=args.user, database="bmdevsnakelab4")
    try:
        catalogue = CatalogueDb(db)
        store = AttemptDb(db)
        if args.action == "register":
            return register(catalogue)
        if args.action == "submit":
            config = json.loads(args.config.read_text())
            return Admission(catalogue, store).submit(config, allow_new=allow_new)
        if args.action == "step":
            state = Controller(store, pine).step(args.simulation)
            return dict(simulation_id=args.simulation, state=state)
        record = store.read(args.simulation)
        if args.output and record["status"] == "completed":
            with args.output.open("x") as output:
                json.dump(record, output, default=str, allow_nan=False)
        return dict(simulation_id=args.simulation, status=record["status"], attempt=record["attempt"],
                    history=[a["status"] for a in record["attempts"]])
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", type=Path, required=True, help="Reviewed tag, commit and digest JSON")
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("preflight")
    for name in ("register", "submit", "step", "read"):
        cmd = commands.add_parser(name)
        cmd.add_argument("--host", default="db.lab.osoyalce.com", choices=["db.lab.osoyalce.com"])
        cmd.add_argument("--user", required=True)
        cmd.add_argument("--delivery", required=True, type=Path)
        if name in ("step", "read"):
            cmd.add_argument("--simulation", required=True)
        if name == "read":
            cmd.add_argument("--output", type=Path)
        if name == "submit":
            cmd.add_argument("--config", required=True, type=Path)
    args = parser.parse_args()
    if hasattr(args, "simulation") and not re.fullmatch("[0-9a-f]{32}", args.simulation):
        parser.error("Expected a lowercase simulation ID")
    try:
        print(json.dumps(execute(args), default=str, allow_nan=False))
    except Unconfirmed as error:
        parser.exit(2, f"Pending operator or database reconciliation. {error}\n")


if __name__ == "__main__":
    main()
