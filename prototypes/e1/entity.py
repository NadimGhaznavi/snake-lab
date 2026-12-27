"""UC-005/006. Client-declared requirements and immutable catalogue records."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
import re
from typing import Final


class Role(StrEnum):
    MODEL = "model"
    REPLAY = "replay"
    TRAINING = "training"


FACTORIES: Final = {
    Role.MODEL: ("build_model", ("config",)),
    Role.REPLAY: ("build_replay", ("config",)),
    Role.TRAINING: ("build_trainer", ("config", "model", "replay")),
}
VERSIONS: Final = {
    Role.MODEL: "model_version",
    Role.REPLAY: "replay_memory_version",
    Role.TRAINING: "training_version",
}


@dataclass(frozen=True)
class Module:
    role: Role
    version: int
    source: str
    requirements: str
    origin: str
    registered_at: datetime | None = None


@dataclass(frozen=True)
class Registration:
    version: int | None
    duplicate: bool
    error: str | None = None


def normalize(requirements: str) -> dict[str, str]:
    """E1 accepts plain, exact distribution pins only."""
    pins = {}
    for number, line in enumerate(requirements.splitlines(), 1):
        text = line.partition("#")[0].strip()
        if not text:
            continue
        match = re.fullmatch(
            r"([a-z0-9](?:[a-z0-9._-]*[a-z0-9])?)\s*==\s*"
            r"([0-9]+(?:![0-9]+)?(?:\.[0-9]+)*(?:(?:a|b|rc)[0-9]+)?"
            r"(?:\.post[0-9]+)?(?:\.dev[0-9]+)?(?:\+[a-z0-9]+(?:[._-][a-z0-9]+)*)?)",
            text.lower(), re.ASCII,
        )
        if not match:
            raise ValueError(f"Expected an exact package pin on line {number}")
        name = re.sub(r"[-_.]+", "-", match[1])
        version = match[2].replace("_", ".").replace("-", ".")
        if pins.setdefault(name, version) != version:
            raise ValueError(f"Conflicting pins for {name}")
    return dict(sorted(pins.items()))


def combine(modules: list[Module]) -> dict[str, str]:
    pinned = {}
    owners = {}
    for module in modules:
        for name, version in normalize(module.requirements).items():
            if name in pinned and pinned[name] != version:
                raise ValueError(f"{name} conflict between {owners[name]}=={pinned[name]} "
                                 f"and {module.role}=={version}")
            pinned[name] = version
            owners[name] = module.role
    return pinned
