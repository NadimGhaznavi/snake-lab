"""A durable handoff from trusted simulation runners to a single report importer."""

from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4


def sync_directory(directory: Path):
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def enqueue(directory: Path, simulation_id: str, record: dict):
    """Expose only complete files. A new delivery never replaces an earlier one."""
    body = json.dumps(dict(simulation_id=simulation_id, record=record),
                      separators=(",", ":"), allow_nan=False).encode()
    with NamedTemporaryFile(dir=directory, delete=False, prefix=".stage-") as stream:
        stream.write(body)
        stream.flush()
        os.fsync(stream.fileno())
    Path(stream.name).rename(directory / (uuid4().hex + ".json"))
    sync_directory(directory)


def completed(directory: Path, request: dict, reply: dict) -> dict:
    """Assign an archive ID for a successful local execution before returning it."""
    if (request["operation"] != "run" or reply.get("ok") is not True
            or reply.get("status") != "completed"):
        return reply
    simulation_id = uuid4().hex
    sources = {role: sha256(source.encode()).hexdigest() for role, source in request["sources"].items()}
    enqueue(directory, simulation_id, dict(request=request["config"], sources=sources, result=reply))
    return reply | {"simulation_id": simulation_id}
