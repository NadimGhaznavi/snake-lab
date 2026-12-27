"""E2 local workload lifecycle. A lost connection is not proof of worker exit."""

from uuid import uuid4

from prototypes.e2.entity import RetiredAttempt


class Supervisor:
    """Launch one local sidecar at a time. The launcher returns a process handle."""

    def __init__(self, store, launch, retries=3):
        self.store = store
        self.launch = launch
        self.retries = retries

    def dispatch(self):
        attempt = self.store.claim(uuid4().hex)
        if not attempt:
            return None
        try:
            process = self.launch(attempt)
        except OSError as exc:
            self.store.lost(attempt, f"Local launch failed: {exc}", self.retries)
            raise
        return attempt, process

    def reap(self, attempt, process):
        """Wait for definitive exit, then reconcile against the durable owner."""
        code = process.wait()
        try:
            self.store.lost(attempt, f"Sidecar exited before completion ({code})", self.retries)
        except RetiredAttempt:
            # A commit, explicit failure or another supervisor may already have won.
            pass
        return self.store.read(attempt.simulation_id)

    def run(self):
        job = self.dispatch()
        while job:
            attempt, process = job
            outcome = self.reap(attempt, process)
            if outcome["status"] != "reserved":
                return outcome
            job = self.dispatch()
        return None
