"""Trusted local companion. Only the private measurement socket enters the sandbox."""

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import socket
import tempfile
import time
from uuid import uuid4

import pymysql
import zmq

from prototypes.e1.entity import VERSIONS, combine
from prototypes.e1.interface.LocalWorker import WorkerLimitExceeded, WorkerUnavailable
from prototypes.e2.entity import RetiredAttempt, validate_epoch
from prototypes.reporting.interface.ReportDb import public_record
from prototypes.reporting.queue import enqueue


def persist(store, attempt, report, retry_delay=0.1):
    """Keep the only live buffer until an authoritative answer or loss of ownership."""
    uncertain = False
    while True:
        try:
            if uncertain:
                current = store.read(attempt.simulation_id)
                if current["attempt"] != attempt.number:
                    raise RetiredAttempt(attempt.simulation_id)
                if current["status"] == report["status"]:
                    return
                if current["status"] != "running":
                    raise RetiredAttempt(attempt.simulation_id)
            store.finish(attempt, report)
            return
        except pymysql.Error as error:
            # Lost connections and transaction conflicts can be reconciled. A bad
            # schema, grant or payload requires intervention, not an endless retry.
            if not error.args or error.args[0] not in (0, 1205, 1213, 2006, 2013):
                raise
            uncertain = True
            time.sleep(retry_delay)


class Sidecar:
    def __init__(self, store, catalogue, worker, publisher=None, retries=3, timeout=900,
                 *, report_directory: Path | None = None):
        self.report_directory = report_directory
        self.store = store
        self.catalogue = catalogue
        self.worker = worker
        self.publisher = publisher
        self.retries = retries
        self.timeout = timeout

    def _event(self, attempt, event, **fields):
        if self.publisher is not None:
            try:
                self.publisher.send_json(dict(simulation_id=attempt.simulation_id,
                                              attempt=attempt.number, event=event, **fields),
                                         flags=zmq.DONTWAIT)
            except zmq.ZMQError:
                pass  # A missing subscriber cannot change execution or storage.

    def _run(self, attempt, config, modules, pins):
        rows = []
        size = 0
        started = time.monotonic()
        with tempfile.TemporaryDirectory(prefix="e2-") as tmp, socket.socket(socket.AF_UNIX) as server:
            server.bind(str(Path(tmp) / "epochs.sock"))
            server.listen(1)
            server.settimeout(0.1)
            with ThreadPoolExecutor(max_workers=1) as pool:
                job = pool.submit(self.worker.call, "run", config=config, pins=pins,
                                  sources={m.role: m.source for m in modules},
                                  feed=Path(tmp), timeout=self.timeout)
                while True:
                    try:
                        conn, _ = server.accept()
                        break
                    except socket.timeout:
                        if job.done():
                            # The connection can have arrived while checking the future.
                            server.setblocking(False)
                            try:
                                conn, _ = server.accept()
                                break
                            except BlockingIOError:
                                job.result()
                                raise WorkerUnavailable("Missing epoch connection")
                startup = time.monotonic() - started
                with conn, conn.makefile("rb") as stream:
                    while line := stream.readline(65537):
                        if len(line) > 65536 or len(rows) >= config["epochs"]:
                            raise ValueError("Excess measurement data")
                        row = json.loads(line)
                        validate_epoch(row, len(rows) + 1)
                        rows.append(row)
                        size += len(line)
                        self._event(attempt, "epoch", measurement=row)
                report = job.result()
        if report["status"] == "completed":
            report["epochs"] = rows
            report["metrics"].update(startup_s=startup, socket_bytes=size)
        return report

    def run_once(self, owner=None):
        """An independent supervisor can dispatch this after the reservation is committed."""
        attempt = self.store.claim(owner or uuid4().hex)
        if attempt is None:
            return None
        return self._execute(attempt)

    def _execute(self, attempt):
        config = self.store.read(attempt.simulation_id)["config"]
        modules = [self.catalogue.read(role, config[field]) for role, field in VERSIONS.items()]
        try:
            pins = combine(modules)
        except ValueError as exc:
            report = {"status": "rejected", "errors": [str(exc)]}
        else:
            try:
                report = self._run(attempt, config, modules, pins)
            except WorkerLimitExceeded as exc:
                report = {"status": "failed", "operation": "resource_limit", "error": str(exc)}
            except WorkerUnavailable as exc:
                # LocalWorker has waited for the disposable process to exit.
                self.store.lost(attempt, str(exc), retries=self.retries)
                return {"status": "lost", "attempt": attempt.number}
            except ValueError as exc:
                report = {"status": "failed", "operation": "measurements", "error": str(exc)}
        before_commit = time.monotonic()
        persist(self.store, attempt, report)
        commit_s = time.monotonic() - before_commit
        if report["status"] == "completed" and self.report_directory is not None:
            # Re-read the confirmed successful attempt, including after an uncertain commit.
            record = self.store.read(attempt.simulation_id)
            if record["attempt"] != attempt.number or record["status"] != "completed":
                raise RetiredAttempt(attempt.simulation_id)
            enqueue(self.report_directory, attempt.simulation_id, public_record(record))
        self._event(attempt, report["status"])
        return {"status": report["status"], "simulation_id": attempt.simulation_id,
                "attempt": attempt.number, "commit_s": commit_s}
