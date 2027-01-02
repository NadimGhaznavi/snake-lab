"""Import one complete report or serve read-only MCP over stdio."""

import argparse
import json
from pathlib import Path
import signal
import sys

from prototypes.e2.interface.PodDb import private_file
from prototypes.interface.DbMgr import DbMgr
from prototypes.reporting.ingest import watch
from prototypes.reporting.interface.Listener import listen
from prototypes.reporting.interface.Mcp import Mcp
from prototypes.reporting.interface.ReaderDb import ReaderDb
from prototypes.reporting.interface.ReportDb import ReportDb


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--connection", type=Path, required=True, help="Private local socket configuration")
    commands = parser.add_subparsers(required=True, dest="command")
    commands.add_parser("load").add_argument("simulation_id")
    commands.add_parser("serve")
    commands.add_parser("listen").add_argument("socket", type=Path)
    commands.add_parser("watch").add_argument("directory", type=Path)
    args = parser.parse_args()
    config = json.loads(private_file(args.connection).read_text())
    if (set(config) != {"unix_socket", "database", "user", "password"}
            or not Path(config["unix_socket"]).is_absolute()):
        parser.error("Expected local unix_socket, database, user and password")
    if args.command in ("listen", "watch"):
        # As container PID 1, explicitly unwind the socket or open transaction.
        signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    if args.command == "listen":
        listen(args.socket, config)
        return
    with DbMgr(host="localhost", port=3306, **config) as db:
        if args.command == "watch":
            watch(args.directory, ReportDb(db))
            return
        if args.command == "load":
            print(ReportDb(db).publish(args.simulation_id, json.load(sys.stdin)))
            return
        server = Mcp(ReaderDb(db, config["database"]))
        for line in sys.stdin:
            reply = server.respond(line)
            if reply is not None:
                print(json.dumps(reply, allow_nan=False), flush=True)


if __name__ == "__main__":
    main()
