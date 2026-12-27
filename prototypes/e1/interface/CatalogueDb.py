"""Transactional module registration in the approved catalogue."""

from prototypes.e1.entity import Module, Registration, Role


class CatalogueDb:
    def __init__(self, db):
        self.db = db

    def read(self, role: Role, version: int) -> Module:
        if type(version) is not int or version < 1:
            raise ValueError(f"Invalid {role} version")
        with self.db.transaction(read_only=True) as db:
            rows = db.query("SELECT source, requirements, origin, registered_at FROM e1_modules "
                            "WHERE role=%s AND version=%s", (role, version))
        if not rows:
            raise LookupError(f"Unknown {role} version {version}")
        return Module(role, version, **rows[0])

    @staticmethod
    def _lookup(db, role, key):
        rows = db.query("SELECT version FROM e1_modules WHERE role=%s AND identity_key=%s", (role, key))
        if rows:
            return Registration(rows[0]["version"], True)
        rows = db.query("SELECT error FROM e1_rejections WHERE role=%s AND identity_key=%s", (role, key))
        if rows:
            return Registration(None, True, rows[0]["error"])
        return None

    def lookup(self, role: Role, key: bytes) -> Registration | None:
        with self.db.transaction(read_only=True) as db:
            return self._lookup(db, role, key)

    def record(self, role: Role, key: bytes, source: str, requirements: str,
               origin: str, error: str | None) -> Registration:
        with self.db.transaction(admission=True) as db:
            seq = db.query("SELECT next_version FROM e1_sequences WHERE role=%s FOR UPDATE", (role,))[0]
            existing = self._lookup(db, role, key)
            if existing:
                return existing
            values = (role, key, source, requirements)
            if error:
                db.insert("INSERT INTO e1_rejections (role,identity_key,source,requirements,error) "
                          "VALUES (%s,%s,%s,%s,%s)", (*values, error))
                return Registration(None, False, error)
            version = seq["next_version"]
            db.insert("INSERT INTO e1_modules (role,identity_key,source,requirements,origin,version) "
                      "VALUES (%s,%s,%s,%s,%s,%s)", (*values, origin, version))
            db.execute("UPDATE e1_sequences SET next_version=%s WHERE role=%s", (version + 1, role))
            return Registration(version, False)
