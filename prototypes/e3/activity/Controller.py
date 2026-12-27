"""Advance a single simulation by one observation. All restart state is durable."""

from uuid import uuid4

from prototypes.e2.activity.PodRecovery import PodRecovery
from prototypes.e3.interface.Pine import NAMESPACE, TERMINAL, require


class Controller:
    def __init__(self, store, pine):
        self.store = store
        self.pine = pine

    def step(self, run_id):
        status, attempt, binding = self.store.last_attempt(run_id)
        if not attempt:
            require(status == "reserved", "Missing durable reservation")
            return self._start(run_id)
        if not binding:
            require(status == "running", "Unbound terminal attempt needs review")
            return self._bind(attempt)

        namespace, uid = binding
        require(namespace == NAMESPACE, "Unexpected bound namespace")
        event = self.pine.request("observe-attempt", run_id, attempt.number, uid)
        state = event["state"]
        if state in ("pending", "healthy", "draining"):
            return state
        if state in TERMINAL:
            observation = event["attempt"]["observation"]
            PodRecovery(self.store, lambda ns, identity: observation).reconcile(run_id)

        # A successful container exit is never proof of a committed dataset.
        result = self.store.read(run_id)
        require(result["attempt"] == attempt.number and result["status"] != "running",
                "Terminal pod without a reconciled database outcome")
        if state != "retired":
            receipt = self.pine.request("retire-attempt", run_id, attempt.number, uid)
            if receipt["state"] != "retired":
                return "retiring"
        if result["status"] == "reserved":
            return self._start(run_id)
        return result["status"]

    def _start(self, run_id):
        self.pine.check("start-attempt")
        attempt = self.store.claim(uuid4().hex, simulation_id=run_id)
        require(attempt, "Reservation changed before claim")
        return self._bind(attempt)

    def _bind(self, attempt):
        # Replaying the identical Pine key recovers a lost reply before UID binding.
        event = self.pine.request("start-attempt", attempt.simulation_id, attempt.number)
        uid = event["attempt"].get("uid")
        if uid:
            self.store.bind_pod(attempt, NAMESPACE, uid)
        return "bound" if uid else "pending"
