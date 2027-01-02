"""Trusted host relay for one E1 request. Keep the worker outside the reporting mounts."""

import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from prototypes.reporting.queue import completed


def main():
    image = (HERE / "application.id").read_text().strip()
    command = ["/usr/bin/podman", "run", "--rm", "-i", "--pull=never", "--user=65532:65532",
               "--log-driver=none", "--network=none", "--read-only", "--cap-drop=all", "--security-opt=no-new-privileges",
               "--memory=3g", "--pids-limit=128", "--cpus=2", image, "-IB", "/app/prototypes/e1/worker.py"]
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL) as worker:
        os.setgroups([])
        os.setgid(65532)
        os.setuid(65532)
        data = sys.stdin.buffer.read(8 * 1024 * 1024 + 1)
        if len(data) > 8 * 1024 * 1024:
            raise ValueError("Worker request too large")
        request = json.loads(data)
        output, _ = worker.communicate(data)
        if worker.returncode:
            raise RuntimeError("Isolated worker failed")
    result = completed(Path("/var/lib/snakelab4-report/queue/pending"), request, json.loads(output))
    print(json.dumps(result, allow_nan=False), flush=True)


if __name__ == "__main__":
    main()
