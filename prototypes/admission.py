"""UC-001 decision model. No storage, reservation, imports of client code or execution."""

from collections.abc import Iterable, Mapping, Set
from dataclasses import dataclass
from enum import StrEnum, auto
import json
from typing import Final


VERSION_FIELDS: Final = ("model_version", "replay_memory_version", "training_version")
BUDGET: Final = "epochs"
SEED: Final = "seed"


@dataclass(frozen=True)
class Request:
    """Snapshot after the host has validated the complete configuration schema."""

    identity: str
    epochs: int

    @classmethod
    def resolve(cls, config: dict, catalogue: Mapping[str, Set[int]]) -> "Request":
        settings = config.copy()
        epochs = settings.pop(BUDGET, None)
        if type(epochs) is not int or epochs < 1 or type(settings.get(SEED)) is not int:
            raise ValueError("A positive epoch count and explicit integer seed are required")
        for field in VERSION_FIELDS:
            version = settings.get(field)
            if type(version) is not int or version not in catalogue[field]:
                raise ValueError(f"Missing or unknown {field}")
        # Remove only the top-level budget. Nested options can also be named epochs.
        return cls(json.dumps(settings, sort_keys=True, allow_nan=False), epochs)


class Outcome(StrEnum):
    COMPLETED = auto()
    REJECTED = auto()
    CLIENT_ERROR = auto()
    ACTIVE = auto()
    HALTED = auto()
    BUSY = auto()
    RESERVE = auto()


@dataclass(frozen=True)
class Record:
    simulation_id: str
    request: Request
    outcome: Outcome
    failed_at: int | None = None

    def __post_init__(self):
        if self.outcome in (Outcome.HALTED, Outcome.BUSY, Outcome.RESERVE):
            raise ValueError("A slot decision is not a simulation record")
        if self.outcome is Outcome.CLIENT_ERROR:
            if type(self.failed_at) is not int or not 1 <= self.failed_at <= self.request.epochs:
                raise ValueError("A threshold needs an observed failure epoch")
        elif self.failed_at is not None:
            raise ValueError("Only a client execution error has a threshold")


@dataclass(frozen=True)
class Decision:
    outcome: Outcome
    simulation_id: str | None = None

    @property
    def duplicate(self) -> bool:
        return self.simulation_id is not None


def decide(request: Request, history: Iterable[Record], *, active: Record | None = None,
           halted: bool = False) -> Decision:
    """Read a consistent snapshot. RESERVE still needs the D-71 transaction."""
    if active is not None and active.outcome is not Outcome.ACTIVE:
        raise ValueError("The slot must reference active work")
    matches = []
    for row in history:
        if row.outcome is Outcome.ACTIVE:
            raise ValueError("Active work belongs in the single slot")
        if row.request.identity == request.identity:
            matches.append(row)
    completed = max((row for row in matches if row.outcome is Outcome.COMPLETED
                     and row.request.epochs >= request.epochs),
                    key=lambda row: row.request.epochs, default=None)
    if completed:
        return Decision(completed.outcome, completed.simulation_id)
    for row in matches:
        if row.outcome is Outcome.REJECTED and row.request == request:
            return Decision(row.outcome, row.simulation_id)
    for row in matches:
        if row.outcome is Outcome.CLIENT_ERROR and row.failed_at <= request.epochs:
            return Decision(row.outcome, row.simulation_id)
    if (active is not None and active.request.identity == request.identity
            and active.request.epochs >= request.epochs):
        return Decision(active.outcome, active.simulation_id)
    if halted:
        return Decision(Outcome.HALTED)
    return Decision(Outcome.BUSY if active else Outcome.RESERVE)
