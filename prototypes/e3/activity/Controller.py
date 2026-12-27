"""One owner-side step. Only the ticketless runner can touch durable state."""

from prototypes.e3.interface.Pine import Unrecorded
from prototypes.e3.protocol import require


class Controller:
    def __init__(self, runner, pine):
        self.run = runner
        self.pine = pine

    def step(self, run_id):
        row = self.run("state", simulation=run_id)
        status, number, uid = row["status"], row["attempt"], row["uid"]
        if status == "unrecorded":
            return status
        if not number:
            require(status == "reserved", "Missing durable reservation")
            return self._start(run_id, number, row["draining"])
        if not uid:
            require(status == "running", "Unbound terminal attempt needs review")
            return self._bind(run_id, number, "observe-attempt")

        event = self.pine.request("observe-attempt", run_id, number, uid)
        state = event["state"]
        if state in ("pending", "healthy", "draining"):
            return state
        # A successful container exit is never proof of a committed dataset.
        key = dict(simulation=run_id, number=number, uid=uid)
        outcome = self.run("reconcile", **key, state=state)
        if state != "retired":
            receipt = self.pine.request("retire-attempt", run_id, number, uid)
            if receipt["state"] != "retired":
                return "retiring"
        self.run("retired", **key)
        if outcome == "reserved":
            return self._start(run_id, number, row["draining"])
        return outcome

    def _start(self, run_id, previous, draining):
        if draining:
            return self.run("unrecorded", simulation=run_id, number=previous)
        self.pine.check("start-attempt")
        number = self.run("claim", simulation=run_id, number=previous)
        return self._bind(run_id, number, "start-attempt")

    def _bind(self, run_id, number, operation):
        # Only a confirmed new claim leads to start. A restart observes the durable key.
        try:
            event = self.pine.request(operation, run_id, number)
        except Unrecorded:
            return self.run("unrecorded", simulation=run_id, number=number)
        uid = event["attempt"].get("uid")
        if uid:
            self.run("bind", simulation=run_id, number=number, uid=uid)
        return "bound" if uid else "pending"
