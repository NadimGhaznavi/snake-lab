"""Controller transitions in the history selected by the operator."""

from prototypes.e2.entity import Attempt, RetiredAttempt
from prototypes.e2.interface.ExecutionDb import ExecutionDb
from prototypes.e2.interface.PodDb import BindingError


class AttemptDb(ExecutionDb):
    def last_attempt(self, simulation_id):
        with self.db.transaction(read_only=True) as db:
            row = self._run(simulation_id)
            if not self.approval.matches(row):
                raise BindingError("Cannot operate on a prior approval")
            number = row["attempt"]
            if not number:
                return row["status"], None, None
            key = (simulation_id, number)
            owner = db.query("SELECT owner FROM e2_attempts WHERE simulation_id=%s AND attempt=%s", key)[0]
            pods = db.query("SELECT namespace,pod_uid FROM e2_pods WHERE simulation_id=%s AND attempt=%s", key)
            identity = (pods[0]["namespace"].decode(), pods[0]["pod_uid"].decode()) if pods else None
            return row["status"], Attempt(simulation_id, number, owner["owner"]), identity

    def retired(self, attempt, uid):
        with self.db.transaction() as db:
            row = self._run(attempt.simulation_id)
            if (not self.approval.matches(row) or row["attempt"] != attempt.number
                    or row["status"] == "running"):
                raise RetiredAttempt(attempt.simulation_id)
            key = (attempt.simulation_id, attempt.number, uid)
            where = "WHERE simulation_id=%s AND attempt=%s AND pod_uid=%s"
            if not db.query("SELECT retired FROM e2_pods " + where, key):
                raise BindingError("Missing retirement binding")
            db.execute("UPDATE e2_pods SET retired=1 " + where, key)

    def unrecorded(self, run_id, attempt):
        """Resolve only a never-claimed reservation or a definitive denial during drain."""
        with self.db.transaction() as db:
            slot = self._slot()
            row = self._run(run_id)
            if (db.query("SELECT phase FROM e3_approval WHERE singleton=1")[0]["phase"] != "draining"
                    or slot["simulation_id"] != run_id or slot["halted"]
                    or db.query("SELECT 1 FROM e2_pods WHERE simulation_id=%s AND retired=0", (run_id,))):
                raise BindingError("Cannot release this reservation")
            if attempt:
                self._owned(attempt)
                if db.query("SELECT 1 FROM e2_pods WHERE simulation_id=%s AND attempt=%s",
                            (run_id, attempt.number)):
                    raise BindingError("A pod is already bound")
                db.execute("UPDATE e2_attempts SET status='unrecorded',ended_at=CURRENT_TIMESTAMP(6) "
                           "WHERE owner=%s", (attempt.owner,))
            elif slot["owner"] or row["status"] != "reserved":
                raise BindingError("Claim needs reconciliation")
            db.execute("UPDATE e2_runs SET status='unrecorded',ended_at=CURRENT_TIMESTAMP(6) "
                       "WHERE simulation_id=%s", (run_id,))
            db.execute("UPDATE e2_slot SET simulation_id=NULL,owner=NULL WHERE slot_id=1")
        return "unrecorded"
