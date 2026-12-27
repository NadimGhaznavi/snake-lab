"""Run identity, immutable attempt ownership and completed dataset checks."""

from dataclasses import dataclass
import json
import math
import re

from prototypes.admission import Request
from prototypes.e1.entity import VERSIONS


def encode(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))


def request_for(config):
    # The activity has already looked up these exact immutable catalogue entries.
    return Request.resolve(config, {field: {config[field]} for field in VERSIONS.values()})


@dataclass(frozen=True)
class Approval:
    history: str
    approval_revision: str

    def __post_init__(self):
        if (self.history not in ("primary", "control")
                or not isinstance(self.approval_revision, str)
                or not re.fullmatch("[a-f0-9]{32}", self.approval_revision)):
            raise ValueError("Expected an approved history and a 32-digit revision")

    def matches(self, row):
        return (isinstance(row, dict) and row.get("history") == self.history
                and row.get("approval_revision") == self.approval_revision)


@dataclass(frozen=True)
class Attempt:
    simulation_id: str
    number: int
    owner: str


def matches_pod(binding, metadata):
    """Compare trusted pod metadata with the durable binding. Health is separate."""
    return bool(binding and metadata and binding["namespace"] == metadata.get("namespace")
                and binding["pod_uid"] == metadata.get("uid"))


class RetiredAttempt(RuntimeError):
    """A late worker cannot act for the current owner."""


def validate_epoch(row, ordinal):
    if not isinstance(row, dict) or row.get("episode") != ordinal:
        raise ValueError(f"Expected epoch {ordinal}")
    for key in ("episode", "seed", "score", "steps"):
        if type(row.get(key)) is not int:
            raise ValueError(f"Invalid {key} at epoch {ordinal}")
    for key in ("epsilon_injections", "epsilon_nice_injections"):
        if key not in row or (row[key] is not None and type(row[key]) is not int):
            raise ValueError(f"Invalid {key} at epoch {ordinal}")
    for key in ("reward", "epsilon", "loss"):
        if key != "reward" and key in row and row[key] is None:
            continue
        if type(row.get(key)) not in (int, float) or not math.isfinite(row[key]):
            raise ValueError(f"Invalid {key} at epoch {ordinal}")
    if not isinstance(row.get("outcome"), str) or not row["outcome"]:
        raise ValueError(f"Missing outcome at epoch {ordinal}")


def validate_report(report, budget):
    status = report["status"]
    if status in ("failed", "rejected"):
        if "epochs" in report:
            raise ValueError("Failure cannot include a dataset")
        ordinal = report.get("epoch")
        if ordinal is not None and (status != "failed" or type(ordinal) is not int
                                    or not 1 <= ordinal <= budget):
            raise ValueError("Invalid failure epoch")
        return
    if status != "completed" or len(report["epochs"]) != budget:
        raise ValueError("Expected a complete dataset")
    rows = report["epochs"]
    for ordinal, row in enumerate(rows, 1):
        validate_epoch(row, ordinal)
    summary = report["summary"]
    for field, expected in (("epochs", budget), ("completed_epochs", budget),
                            ("total_steps", sum(row["steps"] for row in rows)),
                            ("high_score", max(row["score"] for row in rows)),
                            ("total_reward", sum(row["reward"] for row in rows)),
                            ("last_loss", rows[-1]["loss"])):
        if field not in summary or summary[field] != expected:
            raise ValueError(f"Inconsistent {field}")
