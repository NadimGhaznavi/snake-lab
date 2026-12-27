"""Exercise the approved BMOps bootstrap with synthetic files and a database-free socket peer."""

import argparse
import hashlib
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PEER = """
import hashlib, json, sys, os
from pathlib import Path
from prototypes.e1.entity import Role, VERSIONS
from prototypes.e2.activity.PodSidecar import PodSidecar
from prototypes.e2.entity import encode
from prototypes.e2.interface.PodDb import private_file
from prototypes.e2 import pod

for name in ("value", "ca.pem"):
    private_file(Path("/private/database") / name)
if os.geteuid() != 41002:
    raise RuntimeError("Incorrect companion identity")
cfg = json.loads(Path("examples/transformer-epsilon.json").read_text())
cfg.update(epochs=int(sys.argv[1]), model_options={}, replay_options={}, training_options={})
cfg.update(dict.fromkeys(VERSIONS.values(), 1))
from types import SimpleNamespace
modules = [SimpleNamespace(role=r, source=Path(f"prototypes/e1/builtin/{r}.py").read_text()) for r in Role]
report = PodSidecar(None, None, timeout=75)._run(None, cfg, modules, {})
if report["status"] != "completed":
    raise RuntimeError("Learner failed")
print(json.dumps(dict(summary=report["summary"], metrics=report["metrics"],
                      digest=hashlib.sha256(encode(report["epochs"]).encode()).hexdigest())))
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pine", type=Path, required=True, help="Verified BMOps release source")
    parser.add_argument("--image", default="localhost/snakelab4:e3-review")
    parser.add_argument("--epochs", type=int, choices=(4, 1500), default=4)
    args = parser.parse_args()
    receipt = json.loads((ROOT / ".agents/skills/bmops/adoption.json").read_text())
    bootstrap = subprocess.check_output(
        ["git", "-C", args.pine, "show", receipt["commit"] + ":bmops/interface/AttemptBootstrap.py"],
        text=True)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for name in ("feed", "private", "projection"):
            (work / name).mkdir(mode=0o750)
        (work / "projection/value").write_bytes(b"0" * 64)
        (work / "projection/ca.pem").write_text("-----BEGIN CERTIFICATE-----\\nfixture only")
        def run(user, cpu, memory, mounts, *command):
            argv = ["podman", "run", "--pull=never", "--rm", "--network=none", "--read-only",
                    "--cap-drop=all", "--security-opt=no-new-privileges", "--cpus", cpu, "--memory", memory,
                    "--userns=keep-id:uid=41002,gid=41000", "--user", f"{user}:41000"]
            for name, mode in mounts.items():
                argv.extend(["-v", f"{work/name}:/{name}:{mode}"])
            return subprocess.check_output([*argv, args.image, *command], text=True, timeout=1100)

        digest = hashlib.sha256((work / "projection/value").read_bytes() + b"\0" +
                                (work / "projection/ca.pem").read_bytes()).hexdigest()
        run(41002, "0.1", "64m", {"projection": "ro", "private": "rw"}, "-IBS", "-c", bootstrap, "stage", digest)
        with ThreadPoolExecutor(1) as executor:
            peer = executor.submit(run, 41002, "0.5", "512m", {"private": "ro", "feed": "rw"},
                                   "-B", "-c", PEER, str(args.epochs))
            run(41001, "1", "1g", {"feed": "ro"}, "-IBS", "-c", bootstrap, "learner")
            result = json.loads(peer.result())
        if args.epochs == 1500:
            expected = json.loads((ROOT / "artifacts/lca-pod.json").read_text())["baseline"]
            if result["digest"] != expected["canonical_epochs_sha256"]:
                raise ValueError("Epoch records differ from the E2 baseline")
        print(json.dumps(result))


if __name__ == "__main__":
    main()
