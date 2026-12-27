"""Entry point mounted inside the local E1 sandbox. No database connection."""

import ast
from contextlib import redirect_stdout
import importlib.metadata
import inspect
import json
from pathlib import Path
import resource
import socket
import subprocess
import time
import sys
import types

sys.path.insert(0, "/app")
from prototypes.e1.entity import FACTORIES, Role


def install(pins):
    if not pins:
        return
    options = ["--find-links=/wheels"] if Path("/wheels").is_dir() else []
    packages = [f"{name}=={value}" for name, value in pins.items()]
    result = subprocess.run(
        [sys.executable, "-IBm", "pip", "--isolated", "--disable-pip-version-check",
         "install", "--no-cache-dir", "--no-index", "--only-binary=:all:",
         "--prefix=/tmp/local", *options, *packages],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    if result.returncode:
        raise RuntimeError("Offline provisioning failed: " + result.stdout[-500:])
    for directory in Path("/tmp/local/lib").glob("python*/site-packages"):
        sys.path.insert(0, str(directory))


def load(role, source):
    module = types.ModuleType("selected_" + role)
    sys.modules[module.__name__] = module
    exec(compile(source, module.__name__ + ".py", "exec"), module.__dict__)
    for name, parameters in (("validate_config", ("config",)), FACTORIES[role]):
        fn = getattr(module, name, None)
        if not callable(fn) or inspect.iscoroutinefunction(fn) or inspect.isgeneratorfunction(fn) or inspect.isasyncgenfunction(fn):
            raise TypeError(f"Expected synchronous {name}")
        signature = inspect.signature(fn)
        if tuple(signature.parameters) != parameters or any(
            arg.kind not in (arg.POSITIONAL_ONLY, arg.POSITIONAL_OR_KEYWORD)
            for arg in signature.parameters.values()
        ):
            raise TypeError(f"Expected {name}({', '.join(parameters)})")
    return module


def handle(request):
    operation = request["operation"]
    if operation == "parse":
        try:
            return {"tree": ast.dump(ast.parse(request["source"]))}
        except (SyntaxError, ValueError) as exc:
            return {"error": str(exc)}
    install(request["pins"])
    if operation == "inspect":
        try:
            load(Role(request["role"]), request["source"])
        except Exception as exc:
            return {"error": f"{type(exc).__name__}: {exc}"}
        return {"checked": True}
    if operation == "run":
        from prototypes.e1.runtime import execute

        environment = {}
        for dist in importlib.metadata.distributions():
            environment.setdefault(dist.metadata["Name"], dist.version)
        if Path("/feed/epochs.sock").exists():
            with socket.socket(socket.AF_UNIX) as stream:
                stream.connect("/feed/epochs.sock")
                stream.settimeout(30)
                sent = 0.0

                def emit(row):
                    nonlocal sent
                    start = time.monotonic()
                    stream.sendall((json.dumps(row, allow_nan=False) + "\n").encode())
                    sent += time.monotonic() - start

                started = time.monotonic()
                result = execute(request["config"], request["sources"], load, emit)
                if result["status"] == "completed":
                    result.pop("epochs")
                    result["metrics"] = dict(simulator_s=time.monotonic() - started,
                                             send_s=sent, worker_peak_kib=resource.getrusage(
                                                 resource.RUSAGE_SELF).ru_maxrss)
        else:
            result = execute(request["config"], request["sources"], load)
        return result | {"packages": environment, "python": sys.version.split()[0]}
    raise ValueError("Unknown worker request")


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        response = handle(json.load(sys.stdin))
    print(json.dumps({"ok": True, **response}, allow_nan=False))
