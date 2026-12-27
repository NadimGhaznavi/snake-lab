"""A scoped history and one verified MariaDB connection per consumer."""

from contextlib import contextmanager
import os
from pathlib import Path
import re
import stat

import pymysql

from prototypes.interface.DbMgr import DbMgr
from prototypes.e2.entity import Approval


class BindingError(RuntimeError):
    """Stop before using uncertain delivery, approval or database state."""


def private_file(path: Path):
    if not path.is_absolute() or path.resolve() != path:
        raise ValueError("Expected a direct, absolute credential path")
    info = path.stat()
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
            or info.st_uid not in (0, os.geteuid()) or stat.S_IMODE(info.st_mode) != 0o400):
        raise ValueError("Expected a private read-only file")
    return path


ENDPOINT = "db.lab.osoyalce.com"
PRIMARY = "bmdevsnakelab4"


def check_target(approval, database):
    if (not isinstance(database, str) or not re.fullmatch(PRIMARY + r"[a-z0-9]{0,50}", database)
            or (database == PRIMARY) != (approval.history == "primary")):
        raise BindingError("Invalid managed target")


def connect_galera(*, delivery, user, host, port, database, approval, role):
    def connect():
        info = delivery.lstat()
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid()
                or info.st_mode & 0o077):
            raise ValueError("Expected a private delivery directory")
        password = private_file(delivery / "value").read_bytes()
        if not re.fullmatch(rb"[0-9a-f]{64}", password):
            raise ValueError("Invalid delivered password format")
        return DbMgr(user=user, password=password.decode("ascii"), database=database,
                     host=host, port=port, ssl_ca=str(private_file(delivery / "ca.pem")),
                     connect_timeout=5)

    return HistoryDb(connect, approval, role, database, user)


class HistoryDb:
    """Serialize each write with the DBA's gate, including across Galera members."""

    def __init__(self, connect, approval: Approval, role, database, user):
        if role not in ("registrar", "controller", "sidecar"):
            raise BindingError("Unknown consumer")
        self.connect = connect
        self.approval = approval
        self.role = role
        self.database = database
        self.user = user
        self.manager = None
        self._session()

    def draining(self):
        with self.transaction(read_only=True) as db:
            return db.query("SELECT phase FROM e3_approval WHERE singleton=1")[0]["phase"] == "draining"

    def close(self):
        if self.manager is not None:
            manager, self.manager = self.manager, None
            try:
                manager.close()
            except pymysql.Error:
                pass  # Never reuse a broken session.

    def _session(self):
        if self.manager is None:
            self.manager = self.connect()
            try:
                self.manager.execute("SET SESSION wsrep_sync_wait = 1")
                self.cluster = self._cluster(self.manager)
            except BaseException:
                self.close()
                raise
        return self.manager

    @staticmethod
    def _cluster(db):
        status = {row["Variable_name"]: row["Value"] for row in db.query(
            "SHOW SESSION STATUS WHERE Variable_name IN "
            "('Ssl_version','Ssl_cipher','wsrep_cluster_state_uuid')")}
        if (status.get("Ssl_version") != "TLSv1.3" or not status.get("Ssl_cipher")
                or not status.get("wsrep_cluster_state_uuid")):
            raise BindingError("Expected Galera cluster identity over TLS 1.3")
        return status["wsrep_cluster_state_uuid"]

    def _gate(self, db, read_only):
        rows = db.query("SELECT *, DATABASE() AS db, SUBSTRING_INDEX(CURRENT_USER(),'@',1) AS account,"
                        " @@wsrep_sync_wait AS causal, @@collation_connection AS collation_name "
                        "FROM e3_approval WHERE singleton=1" + ("" if read_only else " FOR UPDATE"))
        if not rows:
            raise BindingError("No approved history")
        row = rows[0]
        if (not self.approval.matches(row) or row["catalogue"] != self.database
                or row["db"] != self.database or row["account"] != self.user
                or row["causal"] != 1 or row["collation_name"] != "utf8mb4_unicode_ci"
                or row["cluster_uuid"] != self.cluster or row[self.role] != self.user
                or row["phase"] not in ("open", "draining")):
            raise BindingError("History, revision, consumer or delivery mismatch")
        return row["phase"]

    @contextmanager
    def transaction(self, *, read_only=False, admission=False):
        try:
            db = self._session()
            with db.transaction(read_only=read_only):
                phase = self._gate(db, read_only)
                if not read_only:
                    if phase != "open" and (admission or self.role == "registrar"):
                        raise BindingError("Admission closed")
                    # Local locks alone do not conflict across Galera members.
                    db.execute("UPDATE e3_approval SET write_seq=write_seq+1 WHERE singleton=1")
                yield db
        except (pymysql.Error, BindingError):
            self.close()
            raise
