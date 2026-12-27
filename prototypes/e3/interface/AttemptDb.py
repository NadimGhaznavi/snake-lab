"""Private restart information. Keep the owner token out of client responses."""

from prototypes.e2.entity import Attempt
from prototypes.e2.interface.ExecutionDb import ExecutionDb


class AttemptDb(ExecutionDb):
    def last_attempt(self, simulation_id):
        with self.db.transaction(read_only=True):
            row = self._run(simulation_id)
            number = row["attempt"]
            if not number:
                return row["status"], None, None
            key = dict(simulation_id=simulation_id, attempt=number)
            owner = self.db.select("e2_attempts", ("owner",), where=key, one=True)
            binding = self.db.select("e2_pods", ("namespace", "pod_uid"), where=key, one=True)
            identity = (binding["namespace"].decode(), binding["pod_uid"].decode()) if binding else None
            return row["status"], Attempt(simulation_id, number, owner["owner"]), identity
