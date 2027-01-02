"""One pre-bound attempt, independent learner and sidecar, one private socket."""

import json
from pathlib import Path
import socket
import time

from prototypes.e2.activity.Sidecar import Sidecar
from prototypes.e2.entity import encode, validate_epoch, validate_report


MAX_REPORT = 8 * 1024 * 1024


class PodSidecar(Sidecar):
    def __init__(self, store, catalogue, volume=Path("/feed"), publisher=None, timeout=900,
                 *, report_directory: Path | None = None):
        super().__init__(store, catalogue, None, publisher, timeout=timeout, report_directory=report_directory)
        self.volume = volume

    def run_once(self, simulation_id, number, namespace, uid, bind_timeout=45):
        deadline = time.monotonic() + bind_timeout
        while True:
            attempt = self.store.pod_attempt(simulation_id, number, namespace, uid)
            if attempt:
                return self._execute(attempt)
            if time.monotonic() >= deadline:
                raise TimeoutError("Controller has not confirmed the pod binding")
            time.sleep(0.1)

    def _run(self, attempt, config, modules, pins):
        started = time.monotonic()
        address = self.volume / "attempt.sock"
        # Only the sidecar mounts this fresh volume read/write.
        with socket.socket(socket.AF_UNIX) as listener:
            listener.bind(str(address))
            address.chmod(0o660)
            listener.listen(1)
            listener.settimeout(self.timeout)
            connection, _ = listener.accept()
        with connection:
            startup = time.monotonic() - started
            connection.settimeout(self.timeout)
            request = dict(config=config, pins=pins, sources={m.role: m.source for m in modules})
            connection.sendall(encode(request).encode())
            connection.shutdown(socket.SHUT_WR)
            with connection.makefile("rb") as stream:
                return self.receive(attempt, stream, config["epochs"], startup)

    def receive(self, attempt, stream, budget, startup):
        rows = []
        size = 0
        while True:
            line = stream.readline(MAX_REPORT + 1)
            if len(line) > MAX_REPORT:
                raise ValueError("Report exceeds the frame limit")
            if not line.endswith(b"\n"):
                # Keep the slot. Only the controller can establish the cause of loss.
                raise ConnectionError("Learner disconnected before the final report")
            item = json.loads(line)
            if isinstance(item, dict) and set(item) == {"report"}:
                report = item["report"]
                if stream.read(1):
                    raise ValueError("Unexpected data after final report")
                if not isinstance(report, dict) or "epochs" in report:
                    raise ValueError("Invalid final report")
                if report.get("status") not in ("completed", "failed", "rejected"):
                    raise ValueError("Missing outcome")
                if report["status"] == "completed":
                    if not all(isinstance(report.get(key), dict) for key in ("metrics", "summary")):
                        raise ValueError("Incomplete outcome")
                    report["epochs"] = rows
                    report["metrics"].update(startup_s=startup, socket_bytes=size)
                validate_report(report, budget)
                return report
            if len(line) > 65536 or len(rows) >= budget:
                raise ValueError("Excess measurement data")
            validate_epoch(item, len(rows) + 1)
            rows.append(item)
            size += len(line)
            self._event(attempt, "epoch", measurement=item)
