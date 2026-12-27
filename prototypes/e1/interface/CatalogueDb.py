"""Transactional module registration using Snake Lab's existing MariaDB manager."""

from snakelab.database.DbMgr import DbMgr
from prototypes.e1.entity import Module, Registration, Role


class CatalogueDb:
    def __init__(self, db: DbMgr):
        self.db = db

    def read(self, role: Role, version: int) -> Module:
        if type(version) is not int or version < 1:
            raise ValueError(f"Invalid {role} version")
        row = self.db.select("e1_modules", ("source", "requirements", "origin", "registered_at"),
                             where={"role": role, "version": version}, one=True)
        if row is None:
            raise LookupError(f"Unknown {role} version {version}")
        return Module(role, version, **row)

    def lookup(self, role: Role, key: bytes) -> Registration | None:
        identity = {"role": role, "identity_key": key}
        row = self.db.select("e1_modules", ("version",), where=identity, one=True)
        if row:
            return Registration(row["version"], True)
        row = self.db.select("e1_rejections", ("error",), where=identity, one=True)
        if row:
            return Registration(None, True, row["error"])
        return None

    def record(self, role: Role, key: bytes, source: str, requirements: str,
               origin: str, error: str | None) -> Registration:
        # The isolated inspector has already exited. Lock only the affected role.
        with self.db.transaction():
            seq = self.db.select("e1_sequences", ("next_version",), where={"role": role},
                                 for_update=True, one=True)
            existing = self.lookup(role, key)
            if existing:
                return existing
            values = dict(role=role, identity_key=key, source=source, requirements=requirements)
            if error:
                self.db.insert("e1_rejections", values | {"error": error})
                return Registration(None, False, error)
            version = seq["next_version"]
            self.db.insert("e1_modules", values | {"origin": origin, "version": version})
            self.db.update("e1_sequences", {"next_version": version + 1}, where={"role": role})
            return Registration(version, False)
