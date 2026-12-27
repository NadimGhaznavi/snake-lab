"""Reconcile one bound attempt using a trusted, normalized workload observation."""

from prototypes.e2.entity import RetiredAttempt, matches_pod


class PodRecovery:
    """No cluster access here. Only the management adapter may supply observations."""

    def __init__(self, store, observe, retries=3):
        self.store = store
        self.observe = observe
        self.retries = retries

    def reconcile(self, simulation_id):
        """Return the durable outcome or the state of the surviving attempt."""
        binding = self.store.active_pod()
        if not binding or binding["simulation_id"] != simulation_id:
            return self._status(simulation_id)

        namespace, uid = binding["namespace"], binding["pod_uid"]
        try:
            observation = self.observe(namespace, uid)
        except (TimeoutError, ConnectionError):
            observation = None
        if not matches_pod(binding, observation):
            return self._status(simulation_id)

        # A commit or a change of owner may have occurred during the lookup.
        try:
            attempt = self.store.pod_attempt(simulation_id, binding["attempt"], namespace, uid)
            if attempt:
                state = observation.get("state")
                if state in ("healthy", "draining"):
                    return state
                if state == "evicted":
                    self.store.lost(attempt, "Confirmed pod eviction", self.retries)
                elif state == "limit_exceeded":
                    self.store.finish(attempt, dict(status="failed", operation="resource_limit",
                                                   error="Workload exceeded its assigned limit"))
        except RetiredAttempt:
            pass  # Re-read the winning transition. Never act on the new owner.
        return self._status(simulation_id)

    def _status(self, simulation_id):
        status = self.store.read(simulation_id)["status"]
        return "pending" if status == "running" else status
