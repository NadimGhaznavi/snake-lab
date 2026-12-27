"""UC-001. Validate the complete request before trying to reserve the slot."""

from copy import deepcopy
from prototypes.e1.activity.Experiment import check_config
from prototypes.e1.entity import VERSIONS
from prototypes.e1.interface.CatalogueDb import CatalogueDb
from prototypes.e2.interface.ExecutionDb import ExecutionDb


class Admission:
    def __init__(self, catalogue: CatalogueDb, executions: ExecutionDb):
        self.catalogue = catalogue
        self.executions = executions

    def submit(self, config, *, allow_new=True):
        snapshot = deepcopy(config)
        check_config(snapshot)
        for role, field in VERSIONS.items():
            self.catalogue.read(role, snapshot[field])
        return self.executions.reserve(snapshot, allow_new=allow_new)
