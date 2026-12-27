"""Durable admission, single-slot ownership and conditional result publication."""

import hashlib
import json
from uuid import uuid4

import pymysql
from pymysql.constants import ER

from prototypes.admission import Outcome, Record, decide
from prototypes.e2.entity import Attempt, RetiredAttempt, encode, request_for, validate_report
from prototypes.e2.interface.PodDb import HistoryDb


class ExecutionDb:
    def __init__(self, db: HistoryDb):
        self.db = db
        self.approval = db.approval

    def _slot(self):
        return self.db.manager.query("SELECT simulation_id,owner,halted FROM e2_slot "
                                     "WHERE slot_id=1 FOR UPDATE")[0]

    def _run(self, simulation_id):
        rows = self.db.manager.query("SELECT * FROM e2_runs WHERE simulation_id=%s", (simulation_id,))
        if not rows:
            raise LookupError(simulation_id)
        row = rows[0]
        if row["history"] != self.approval.history or (
                row["status"] in ("reserved", "running", "halted") and not self.approval.matches(row)):
            raise RetiredAttempt(simulation_id)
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
        except pymysql.OperationalError as error:
            if error.args[0] != ER.LOCK_DEADLOCK:
                raise
            return self._reserve(config, allow_new)

    def _reserve(self, config, allow_new):
        request = request_for(config)
        key = hashlib.sha256(request.identity.encode()).digest()
        with self.db.transaction(admission=True) as db:
            # Lock before taking the history snapshot. A waiting contender sees the winner.
            slot = self._slot()
            history = []
            rows = db.query("SELECT * FROM e2_runs WHERE identity_key=%s", (key,))
            for row in rows:
                if row["history"] != self.approval.history:
                    raise RetiredAttempt(row["simulation_id"])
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
            if not allow_new or db.query("SELECT 1 FROM e2_pods WHERE retired=0 LIMIT 1"):
                return {"status": Outcome.BUSY.value, "duplicate": False}
            run_id = uuid4().hex
            db.insert("INSERT INTO e2_runs (history,approval_revision,simulation_id,identity_key,config,status) "
                      "VALUES (%s,%s,%s,%s,%s,'reserved')",
                      (self.approval.history, self.approval.approval_revision, run_id, key, encode(config)))
            db.execute("UPDATE e2_slot SET simulation_id=%s WHERE slot_id=1", (run_id,))
            return self._status(self._run(run_id)) | {"duplicate": False}

    def claim(self, owner: str, *, simulation_id=None, previous=None) -> Attempt | None:
        """A retry by the same worker can recover a lost claim reply."""
        if not owner or len(owner) != 32:
            raise ValueError("Expected a unique worker identity")
        with self.db.transaction(admission=True) as db:
            slot = self._slot()
            run_id = slot["simulation_id"]
            if simulation_id is not None and run_id != simulation_id:
                return None
            if not run_id or slot["halted"] or slot["owner"] not in (None, owner):
                return None
            row = self._run(run_id)
            if previous is not None and (
                    row["attempt"] != previous or row["status"] != "reserved"
                    or db.query("SELECT 1 FROM e2_pods WHERE retired=0 LIMIT 1")):
                return None
            if slot["owner"]:
                return Attempt(run_id, row["attempt"], owner)
            number = row["attempt"] + 1
            db.insert("INSERT INTO e2_attempts (simulation_id,attempt,owner,status) VALUES (%s,%s,%s,'running')",
                      (run_id, number, owner))
            db.execute("UPDATE e2_runs SET attempt=%s,status='running' WHERE simulation_id=%s", (number, run_id))
            db.execute("UPDATE e2_slot SET owner=%s WHERE slot_id=1", (owner,))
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
        key = (attempt.simulation_id, attempt.number)
        with self.db.transaction() as db:
            self._owned(attempt)
            rows = db.query("SELECT namespace,pod_uid FROM e2_pods WHERE simulation_id=%s AND attempt=%s", key)
            if not rows:
                db.insert("INSERT INTO e2_pods (simulation_id,attempt,namespace,pod_uid) VALUES (%s,%s,%s,%s)",
                          (*key, namespace, uid))
            elif rows[0] != dict(namespace=namespace.encode(), pod_uid=uid.encode()):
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
        slot = self.db.manager.query("SELECT simulation_id,owner FROM e2_slot WHERE slot_id=1")[0]
        if not slot["owner"]:
            return None, None
        run = self._run(slot["simulation_id"])
        key = {"simulation_id": run["simulation_id"], "attempt": run["attempt"]}
        rows = self.db.manager.query("SELECT namespace,pod_uid FROM e2_pods "
                                     "WHERE simulation_id=%s AND attempt=%s",
                                     (run["simulation_id"], run["attempt"]))
        if not rows:
            return None, None
        binding = rows[0]
        return key | {"namespace": binding["namespace"].decode(),
                      "pod_uid": binding["pod_uid"].decode()}, slot["owner"]

    def lost(self, attempt, cause, retries=3):
        """Only call after the workload supervisor positively confirms loss."""
        with self.db.transaction() as db:
            self._owned(attempt)
            diagnostic = encode({"infrastructure": cause})
            db.execute("UPDATE e2_attempts SET status='lost', diagnostic=%s, ended_at=CURRENT_TIMESTAMP(6) "
                       "WHERE owner=%s", (diagnostic, attempt.owner))
            exhausted = attempt.number > retries
            db.execute("UPDATE e2_runs SET status=%s,diagnostic=%s WHERE simulation_id=%s",
                       ("halted" if exhausted else "reserved", diagnostic if exhausted else None,
                        attempt.simulation_id))
            db.execute("UPDATE e2_slot SET owner=NULL,halted=%s WHERE slot_id=1", (exhausted,))

    def authorize_retry(self, run_id, operator_id):
        """Trusted management boundary only. No simulation control calls this method."""
        if not operator_id.strip():
            raise ValueError("Missing operator identity")
        with self.db.transaction() as db:
            slot = self._slot()
            if not slot["halted"] or slot["owner"] or slot["simulation_id"] != run_id:
                raise RetiredAttempt(run_id)
            row = self._run(run_id)
            if row["status"] != "halted":
                raise RuntimeError("Inconsistent halt state")
            db.insert("INSERT INTO e2_interventions (simulation_id,attempt,operator_id) VALUES (%s,%s,%s)",
                      (run_id, row["attempt"], operator_id))
            db.execute("UPDATE e2_runs SET status='reserved',diagnostic=NULL WHERE simulation_id=%s", (run_id,))
            db.execute("UPDATE e2_slot SET halted=0 WHERE slot_id=1")

    def finish(self, attempt, report):
        """One result, finish record and slot release in the same transaction."""
        run_id = attempt.simulation_id
        with self.db.transaction() as db:
            row = self._owned(attempt)
            validate_report(report, json.loads(row["config"])["epochs"])
            status = report["status"]
            diagnostic = None
            if status == "completed":
                db.insert("INSERT INTO e2_results (simulation_id,attempt,config,report) VALUES (%s,%s,%s,%s)",
                          (run_id, attempt.number, row["config"], encode(report)))
            else:
                diagnostic = encode(report)
            db.execute("UPDATE e2_attempts SET status=%s,diagnostic=%s,ended_at=CURRENT_TIMESTAMP(6) "
                       "WHERE owner=%s", (status, diagnostic, attempt.owner))
            # Only the sidecar records an epoch for a client failure. A limit has none.
            if report.get("epoch") is not None:
                db.execute("UPDATE e2_runs SET failed_at=%s WHERE simulation_id=%s", (report["epoch"], run_id))
            db.execute("UPDATE e2_runs SET status=%s,diagnostic=%s,ended_at=CURRENT_TIMESTAMP(6) "
                       "WHERE simulation_id=%s", (status, diagnostic, run_id))
            db.execute("UPDATE e2_slot SET simulation_id=NULL,owner=NULL WHERE slot_id=1")

    def read(self, run_id, bounds=None):
        with self.db.transaction(read_only=True) as db:
            status = self._status(self._run(run_id))
            status["attempts"] = db.query("SELECT attempt,status,diagnostic,started_at,ended_at "
                                          "FROM e2_attempts WHERE simulation_id=%s ORDER BY attempt", (run_id,))
            if status["status"] != "completed":
                return status
            rows = db.query("SELECT attempt,config,report FROM e2_results WHERE simulation_id=%s", (run_id,))
            if (not rows or rows[0]["attempt"] != status["attempt"]
                    or json.loads(rows[0]["config"]) != status["config"]):
                raise RuntimeError("Missing or inconsistent completion")
            result = rows[0]
            report = json.loads(result["report"])
            lo, hi = (1, len(report["epochs"])) if bounds is None else bounds
            if type(lo) is not int or type(hi) is not int or not 1 <= lo <= hi <= len(report["epochs"]):
                raise ValueError("Invalid inclusive epoch interval")
            report["epochs"] = report["epochs"][lo - 1:hi]
            return status | {"range": (lo, hi), "result": report}
