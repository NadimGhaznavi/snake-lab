"""Local MCP listener. Each accepted stdio relay owns an independent session."""

import json
import os
from pathlib import Path
from socketserver import StreamRequestHandler, ThreadingUnixStreamServer
import stat

from prototypes.interface.DbMgr import DbMgr
from prototypes.reporting.interface.Mcp import Mcp
from prototypes.reporting.interface.ReaderDb import ReaderDb


def listen(path: Path, config: dict):
    class Session(StreamRequestHandler):
        timeout = 300

        def handle(self):
            with DbMgr(host="localhost", port=3306, **config) as db:
                server = Mcp(ReaderDb(db, config["database"]))
                while line := self.rfile.readline(1024 * 1024 + 1):
                    if not line.endswith(b"\n"):
                        return
                    reply = server.respond(line)
                    if reply is not None:
                        self.wfile.write((json.dumps(reply, allow_nan=False) + "\n").encode())

    # The service manager owns exactly one instance and a private runtime directory.
    with DbMgr(host="localhost", port=3306, **config) as db:
        ReaderDb(db, config["database"])
    if path.exists() and stat.S_ISSOCK(path.lstat().st_mode):
        path.unlink()
    os.umask(0o007)
    with ThreadingUnixStreamServer(str(path), Session) as server:
        path.chmod(0o660)
        server.serve_forever()
