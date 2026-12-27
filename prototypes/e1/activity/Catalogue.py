"""Identify a submission before performing a potentially expensive isolated check."""

import hashlib
import json

from prototypes.e1.entity import Registration, Role, normalize
from prototypes.e1.interface.CatalogueDb import CatalogueDb


class Catalogue:
    def __init__(self, store: CatalogueDb, worker):
        self.store = store
        self.worker = worker

    def register(self, role: Role, source: str, requirements: str = "", *,
                 builtin: bool = False) -> Registration:
        role = Role(role)
        parsed = self.worker.call("parse", source=source)
        error = parsed.get("error")
        try:
            pins = normalize(requirements)
        except ValueError as exc:
            error = str(exc)
            pins = None
        identity = [role, parsed.get("tree"), source if "tree" not in parsed else None,
                    requirements if pins is None else pins]
        key = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).digest()
        existing = self.store.lookup(role, key)
        if existing:
            return existing
        if not error:
            report = self.worker.call("inspect", role=role, source=source, pins=pins)
            error = report.get("error")
        return self.store.record(role, key, source, requirements,
                                 "builtin" if builtin else "client", error)
