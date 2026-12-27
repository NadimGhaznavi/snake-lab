"""Durable admission, single-slot ownership and conditional result publication."""

import hashlib
import json
from uuid import uuid4

from pymysql.constants import ER

from prototypes.admission import Outcome, Record, decide
from prototypes.e2.entity import Attempt, RetiredAttempt, encode, request_for, validate_report
from snakelab.database.DbMgr import DatabaseError, DbMgr, SqlValue

SLOT = {"slot_id": 1}
NOW = SqlValue.CURRENT_TIMESTAMP
FIELDS = ("simulation_id", "config", "status", "attempt", "failed_at", "diagnostic")


class ExecutionDb:
    def __init__(self, manager: DbMgr):
        self.db = manager

    def _slot(self):
        return self.db.select("e2_slot", ("simulation_id", "owner", "halted"),
                              where=SLOT, one=True, for_update=True)

    def _run(self, simulation_id):
        row = self.db.select("e2_runs", FIELDS, where={"simulation_id": simulation_id}, one=True)
        if not row:
            raise LookupError(simulation_id)
        return row

    @staticmethod
    def _status(row):
        return {"simulation_id": row["simulation_id"], "status": row["status"],
                "attempt": row["attempt"], "config": json.loads(row["config"]),
                "diagnostic": json.loads(row["diagnostic"]) if row["diagnostic"] else None}

    def reserve(self, config, *, allow_new=True):
        # Two members can hold local slot locks. Galera can abort one transaction
        # at commit. Re-evaluate the entire decision once with a fresh snapshot.
        try:
            return self._reserve(config, allow_new)
        except DatabaseError as error:
            cause = error.__cause__
            if not cause or not cause.args or cause.args[0] != ER.LOCK_DEADLOCK:
                raise
            return self._reserve(config, allow_new)

    def _reserve(self, config, allow_new):
        request = request_for(config)
        key = hashlib.sha256(request.identity.encode()).digest()
        with self.db.transaction():
            # Lock before taking the history snapshot. A waiting contender sees the winner.
            slot = self._slot()
            history = []
            rows = self.db.select("e2_runs", FIELDS, where={"identity_key": key})
            for row in rows:
                if row["simulation_id"] == slot["simulation_id"]:
                    continue
                outcome = {"completed": Outcome.COMPLETED, "rejected": Outcome.REJECTED,
                           "failed": Outcome.CLIENT_ERROR if row["failed_at"] else Outcome.REJECTED,
                           }.get(row["status"])
                if outcome:
                    history.append(Record(row["simulation_id"], request_for(json.loads(row["config"])),
                                          outcome, row["failed_at"]))
            active = None
            if slot["simulation_id"] and not slot["halted"]:
                current = self._run(slot["simulation_id"])
                active = Record(current["simulation_id"], request_for(json.loads(current["config"])),
                                Outcome.ACTIVE)
            decision = decide(request, history, active=active, halted=slot["halted"])
            if decision.duplicate:
                return self._status(self._run(decision.simulation_id)) | {"duplicate": True}
            if decision.outcome != Outcome.RESERVE:
                return {"status": decision.outcome.value, "duplicate": False}
            # The database slot can be free while Pine is still retiring the pod.
            if not allow_new:
                return {"status": Outcome.BUSY.value, "duplicate": False}
            run_id = uuid4().hex
            self.db.insert("e2_runs", dict(simulation_id=run_id, identity_key=key,
                                          config=encode(config), status="reserved"))
            self.db.update("e2_slot", {"simulation_id": run_id}, where=SLOT)
            return self._status(self._run(run_id)) | {"duplicate": False}

    def claim(self, owner: str, *, simulation_id=None) -> Attempt | None:
        """A retry by the same worker can recover a lost claim reply."""
        if not owner or len(owner) != 32:
            raise ValueError("Expected a unique worker identity")
        with self.db.transaction():
            slot = self._slot()
            run_id = slot["simulation_id"]
            if simulation_id is not None and run_id != simulation_id:
                return None
            if not run_id or slot["halted"] or slot["owner"] not in (None, owner):
                return None
            row = self._run(run_id)
            if slot["owner"]:
                return Attempt(run_id, row["attempt"], owner)
            number = row["attempt"] + 1
            self.db.insert("e2_attempts", dict(simulation_id=run_id, attempt=number,
                                              owner=owner, status="running"))
            self.db.update("e2_runs", {"attempt": number, "status": "running"},
                           where={"simulation_id": run_id})
            self.db.update("e2_slot", {"owner": owner}, where=SLOT)
            return Attempt(run_id, number, owner)

    def _owned(self, attempt):
        slot = self._slot()
        row = self._run(attempt.simulation_id)
        if (slot["simulation_id"], slot["owner"], row["attempt"]) != (
                attempt.simulation_id, attempt.owner, attempt.number):
            raise RetiredAttempt(attempt.simulation_id)
        return row

    def bind_pod(self, attempt, namespace, uid):
        """Record the trusted provider's identity once, including after a lost reply."""
        if any(not isinstance(value, str) or not value.strip() or len(value.encode()) > 255
               for value in (namespace, uid)):
            raise ValueError("Expected a namespace and pod UID")
        key = {"simulation_id": attempt.simulation_id, "attempt": attempt.number}
        identity = {"namespace": namespace.encode(), "pod_uid": uid.encode()}
        with self.db.transaction():
            self._owned(attempt)
            current = self.db.select("e2_pods", tuple(identity), where=key, one=True)
            if current is None:
                self.db.insert("e2_pods", key | identity)
            elif current != identity:
                raise ValueError("Attempt is already bound to another pod")

    def active_pod(self):
        """Read the controller's restart target. Absence never proves pod loss."""
        with self.db.transaction(read_only=True):
            binding, _ = self._binding()
            return binding

    def pod_attempt(self, simulation_id, number, namespace, uid):
        """Resolve the existing attempt without ever claiming an unbound slot."""
        with self.db.transaction(read_only=True):
            binding, owner = self._binding()
            if binding is None:
                return None
            if binding != dict(simulation_id=simulation_id, attempt=number,
                               namespace=namespace, pod_uid=uid):
                raise RetiredAttempt(simulation_id)
            return Attempt(simulation_id, number, owner)

    def _binding(self):
        slot = self.db.select("e2_slot", ("simulation_id", "owner"), where=SLOT, one=True)
        if not slot["owner"]:
            return None, None
        run = self._run(slot["simulation_id"])
        key = {"simulation_id": run["simulation_id"], "attempt": run["attempt"]}
        binding = self.db.select("e2_pods", ("namespace", "pod_uid"), where=key, one=True)
        if not binding:
            return None, None
        return key | {"namespace": binding["namespace"].decode(),
                      "pod_uid": binding["pod_uid"].decode()}, slot["owner"]

    def lost(self, attempt, cause, retries=3):
        """Only call after the workload supervisor positively confirms loss."""
        with self.db.transaction():
            self._owned(attempt)
            diagnostic = encode({"infrastructure": cause})
            self.db.update("e2_attempts", dict(status="lost", diagnostic=diagnostic, ended_at=NOW),
                           where={"owner": attempt.owner})
            exhausted = attempt.number > retries
            self.db.update("e2_runs", dict(status="halted" if exhausted else "reserved",
                                          diagnostic=diagnostic if exhausted else None),
                           where={"simulation_id": attempt.simulation_id})
            self.db.update("e2_slot", dict(owner=None, halted=int(exhausted),
                                          simulation_id=attempt.simulation_id),
                           where=SLOT)

    def authorize_retry(self, run_id, operator_id):
        """Trusted management boundary only. No simulation control calls this method."""
        if not operator_id.strip():
            raise ValueError("Missing operator identity")
        with self.db.transaction():
            slot = self._slot()
            if not slot["halted"] or slot["owner"] or slot["simulation_id"] != run_id:
                raise RetiredAttempt(run_id)
            row = self._run(run_id)
            if row["status"] != "halted":
                raise RuntimeError("Inconsistent halt state")
            self.db.insert("e2_interventions", dict(simulation_id=run_id, attempt=row["attempt"],
                                                    operator_id=operator_id))
            self.db.update("e2_runs", dict(status="reserved", diagnostic=None),
                           where={"simulation_id": run_id})
            self.db.update("e2_slot", {"halted": 0}, where=SLOT)

    def finish(self, attempt, report):
        """One result, finish record and slot release in the same transaction."""
        run_id = attempt.simulation_id
        with self.db.transaction():
            row = self._owned(attempt)
            validate_report(report, json.loads(row["config"])["epochs"])
            status = report["status"]
            diagnostic = None
            if status == "completed":
                self.db.insert("e2_results", dict(simulation_id=run_id, attempt=attempt.number,
                                                 config=row["config"], report=encode(report)))
            else:
                diagnostic = encode(report)
            values = dict(status=status, ended_at=NOW, diagnostic=diagnostic)
            self.db.update("e2_attempts", values, where={"owner": attempt.owner})
            self.db.update("e2_runs", values | {"failed_at": report.get("epoch")},
                           where={"simulation_id": run_id})
            self.db.update("e2_slot", dict(simulation_id=None, owner=None), where=SLOT)

    def read(self, run_id, bounds=None):
        with self.db.transaction(read_only=True):
            status = self._status(self._run(run_id))
            history = self.db.select("e2_attempts", ("attempt", "status", "diagnostic",
                                     "started_at", "ended_at"), where={"simulation_id": run_id})
            status["attempts"] = sorted(history, key=lambda item: item["attempt"])
            if status["status"] != "completed":
                return status
            result = self.db.select("e2_results", ("attempt", "config", "report"),
                                    where={"simulation_id": run_id}, one=True)
            if (not result or result["attempt"] != status["attempt"]
                    or json.loads(result["config"]) != status["config"]):
                raise RuntimeError("Missing or inconsistent completion")
            report = json.loads(result["report"])
            lo, hi = (1, len(report["epochs"])) if bounds is None else bounds
            if type(lo) is not int or type(hi) is not int or not 1 <= lo <= hi <= len(report["epochs"]):
                raise ValueError("Invalid inclusive epoch interval")
            report["epochs"] = report["epochs"][lo - 1:hi]
            return status | {"range": (lo, hi), "result": report}
