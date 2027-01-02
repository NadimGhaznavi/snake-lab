"""Atomic, append-only projection of completed Snake Lab evidence."""

from datetime import datetime
from hashlib import sha256
import re

from prototypes.e2.entity import encode, validate_report
from prototypes.interface.DbMgr import DbMgr


def public_record(record):
    """Keep E2 attempt timing, excluding internal failure diagnostics."""
    if "attempts" not in record:
        return record
    attempts = []
    for row in record["attempts"]:
        public = {key: row[key] for key in ("attempt", "status", "started_at", "ended_at")}
        for key in ("started_at", "ended_at"):
            if isinstance(public[key], datetime):
                public[key] = public[key].isoformat()
        attempts.append(public)
    return record | {"attempts": attempts}


def check_trace(rows, episode):
    if len(rows) != episode["steps"] or not rows:
        raise ValueError("Incomplete trace")
    for index, move in enumerate(rows, 1):
        suggested, action = move["model_action"], move["executed_action"]
        output = move["model_output"]
        source = "epsilon" if suggested is None else "model" if suggested == action else "epsilon_nice"
        if (type(move["step"]) is not int or move["step"] != index
                or move["terminal"] is not (index == len(rows))
                or type(action) is not int or (suggested is not None and type(suggested) is not int)
                or move["action_source"] != source or action not in range(3)
                or len(move["observation"]) != 24
                or (suggested is None) != (output is None)
                or (output is not None and (len(output) != 3 or suggested != output.index(max(output))))):
            raise ValueError("Invalid trace decision")
    for source in ("epsilon", "epsilon_nice"):
        total = episode[source + "_injections"]
        if total is not None and total != sum(m["action_source"] == source for m in rows):
            raise ValueError("Trace disagrees with exploration count")
    if (rows[-1]["outcome"] != episode["outcome"] or rows[-1]["score"] != episode["score"]
            or sum(m["reward"] for m in rows) != episode["reward"]):
        raise ValueError("Trace disagrees with episode")


class ReportDb:
    def __init__(self, db: DbMgr):
        self.db = db

    def publish(self, simulation_id: str, record: dict) -> str:
        """Accept full E2 reads or local request/result envelopes with a stable archive ID."""
        if not re.fullmatch(r"[a-z0-9][a-z0-9_.-]{0,127}", simulation_id):
            raise ValueError("Expected a lowercase simulation identifier")
        if record.get("simulation_id", simulation_id) != simulation_id:
            raise ValueError("Simulation ID mismatch")
        config = record["config"] if "config" in record else record["request"]
        report = record["result"]
        budget = config["epochs"]
        if ("config" in record and "request" in record) or (type(budget) is not int or budget < 1 or type(config["seed"]) is not int
                or config["seed"] < 0 or record.get("status", "completed") != "completed"
                or report.get("ok", True) is not True or report["status"] != "completed"):
            raise ValueError("Expected a successful completed simulation")
        validate_report(report, budget)
        summary, episodes = report["summary"], report["epochs"]
        traces = report.get("traces", {})
        if not isinstance(traces, dict) or not traces.keys() <= {str(i) for i in range(1, budget + 1)}:
            raise ValueError("Unexpected trace episode")
        for key, rows in traces.items():
            check_trace(rows, episodes[int(key) - 1])
        for row in episodes:
            if row["steps"] < 1 or row["seed"] < 0 or row["score"] < 0:
                raise ValueError("Invalid episode measurements")
        for field in ("epsilon_injections", "epsilon_nice_injections"):
            if summary.get(field) is not None and summary[field] != sum(r[field] for r in episodes):
                raise ValueError("Inconsistent exploration total")
        encoded = encode(public_record(record))
        digest = sha256(encoded.encode()).hexdigest()
        with self.db.transaction():
            existing = self.db.query("SELECT report_sha256 FROM simulations WHERE simulation_id=%s",
                                     (simulation_id,))
            if existing:
                if existing[0]["report_sha256"] != digest:
                    raise ValueError("Simulation ID already belongs to different evidence")
                return digest
            self.db.execute("INSERT INTO simulations VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                            (simulation_id, config["seed"], budget, summary["high_score"],
                             encode(config), encode(summary), digest, "replay_batches" in report))
            self.db.execute_many(
                "INSERT INTO episodes VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                [(simulation_id, r["episode"], r["seed"], r["score"], r["steps"], r["reward"],
                  r["outcome"], r["epsilon"], r["epsilon_injections"], r["epsilon_nice_injections"],
                  r["loss"], str(r["episode"]) in traces) for r in episodes])
            self.db.execute_many("INSERT INTO replay_batches VALUES (%s,%s,%s,%s,%s,%s)",
                                 [(simulation_id, b["episode"], b["sample"], b["size"], b["terminal"],
                                   b["positive_reward"]) for b in report.get("replay_batches", [])])
            for key, rows in traces.items():
                self.db.execute_many(
                    "INSERT INTO moves VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                    [(simulation_id, int(key), m["step"], m["model_action"], m["executed_action"],
                      m["action_source"], m["score"], m["reward"], m["outcome"], m["terminal"],
                      m["remaining_moves"], encode(m["head"]), encode(m["body"]), encode(m["heading"]),
                      encode(m["food"]), encode(m["observation"]),
                      None if m["model_output"] is None else encode(m["model_output"])) for m in rows])
            self.db.execute_many("INSERT INTO artifacts VALUES (%s,%s,%s)",
                                 [(simulation_id, i // 16384, encoded[i:i + 16384])
                                  for i in range(0, len(encoded), 16384)])
        return digest
