"""Local E1 fixture only. A failed namespace launch never falls back to host execution."""

import json
from pathlib import Path
import subprocess
from tempfile import TemporaryFile
from typing import Final

ROOT: Final = Path(__file__).resolve().parents[3]
TIMEOUT_SECONDS: Final = 60
OUTPUT_LIMIT: Final = 8 * 1024 * 1024


class WorkerUnavailable(RuntimeError):
    pass


class WorkerLimitExceeded(RuntimeError):
    """A configured execution limit is distinct from infrastructure loss."""


class LocalWorker:
    def __init__(self, wheels: Path | None = None):
        self.wheels = wheels

    def command(self, feed=None):
        command = [
            "/usr/bin/prlimit", f"--fsize={OUTPUT_LIMIT}", "--core=0", "--",
            "/usr/bin/bwrap", "--unshare-all", "--unshare-user", "--disable-userns",
            "--new-session", "--die-with-parent", "--clearenv", "--cap-drop", "ALL",
            "--ro-bind", "/usr/lib", "/usr/lib", "--symlink", "usr/lib", "/lib",
            "--symlink", "usr/lib64", "/lib64", "--ro-bind", "/usr/lib64", "/usr/lib64",
            "--ro-bind", "/usr/bin/python3", "/usr/bin/python3",
            "--ro-bind", str(ROOT / "venv"), "/venv",
            "--ro-bind", str(ROOT / "snakelab"), "/app/snakelab",
            "--ro-bind", str(ROOT / "prototypes/e1"), "/app/prototypes/e1",
            "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp", "--chdir", "/tmp",
            "--setenv", "HOME", "/tmp", "--setenv", "PATH", "/venv/bin:/usr/bin",
        ]
        if feed is not None:
            command.extend(["--ro-bind", str(feed.resolve()), "/feed"])
        if self.wheels:
            command.extend(["--ro-bind", str(self.wheels.resolve()), "/wheels"])
        command.extend(["--", "/venv/bin/python", "-IB", "/app/prototypes/e1/worker.py"])
        return command

    def call(self, operation: str, *, feed: Path | None = None, timeout=TIMEOUT_SECONDS, **inputs) -> dict:
        command = self.command(feed)
        data = json.dumps({"operation": operation, **inputs}, allow_nan=False).encode()
        try:
            with TemporaryFile() as output, TemporaryFile() as errors:
                result = subprocess.run(command, input=data, stdout=output, stderr=errors,
                                        timeout=timeout, env={}, close_fds=True)
                if result.returncode:
                    errors.seek(0)
                    raise WorkerUnavailable(errors.read(512).decode(errors="replace"))
                output.seek(0)
                reply = json.load(output)
        except subprocess.TimeoutExpired as exc:
            raise WorkerLimitExceeded(f"Execution exceeded {timeout} seconds") from exc
        except (OSError, ValueError) as exc:
            raise WorkerUnavailable("Isolated worker did not return a report") from exc
        if not isinstance(reply, dict) or reply.get("ok") is not True:
            raise WorkerUnavailable("Invalid worker response")
        if operation == "run":
            if reply.get("status") not in ("completed", "rejected", "failed"):
                raise WorkerUnavailable("Missing execution outcome")
        elif "error" in reply:
            if not isinstance(reply["error"], str) or not reply["error"]:
                raise WorkerUnavailable("Missing diagnostic")
        elif operation == "parse" and not isinstance(reply.get("tree"), str):
            raise WorkerUnavailable("Missing syntax tree")
        elif operation == "inspect" and reply.get("checked") is not True:
            raise WorkerUnavailable("Missing inspection result")
        return reply
