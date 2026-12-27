"""Inject a verified Galera transport into the existing prototype DAL."""

import os
from pathlib import Path
import re
import ssl
import stat

import pymysql

from snakelab.database.DbMgr import DbMgr


def private_file(path: Path):
    if not path.is_absolute() or path.resolve() != path:
        raise ValueError("Expected a direct, absolute credential path")
    info = path.stat()
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
            or info.st_uid not in (0, os.geteuid()) or stat.S_IMODE(info.st_mode) != 0o400):
        raise ValueError("Expected a private read-only file")
    return path


def connect_galera(*, delivery, user, host, port, database):
    """Use the BMOps consumer file layout. No default connection or downgrade."""
    if pymysql.VERSION[:3] < (1, 2, 0):
        raise ValueError("Expected PyMySQL 1.2.0 or later")
    info = delivery.lstat()
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid()
            or info.st_mode & 0o077):
        raise ValueError("Expected a private delivery directory")
    password = private_file(delivery / "value").read_bytes()
    if not re.fullmatch(rb"[0-9a-f]{64}", password):
        raise ValueError("Invalid delivered password format")
    context = ssl.create_default_context(cafile=str(private_file(delivery / "ca.pem")))
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    # Driver reconnects reapply the TLS context, collation and consistency setting.
    connection = pymysql.connect(
        user=user, password=password.decode("ascii"), database=database, host=host, port=port,
        ssl=context, charset="utf8mb4", collation="utf8mb4_unicode_ci",
        autocommit=False, cursorclass=pymysql.cursors.DictCursor,
        init_command="SET time_zone = '+00:00', wsrep_sync_wait = 1",
        sql_mode="STRICT_ALL_TABLES,NO_ENGINE_SUBSTITUTION",
        connect_timeout=5, read_timeout=30, write_timeout=30)
    try:
        with connection.cursor() as cursor:
            cursor.execute("SHOW SESSION STATUS WHERE Variable_name IN "
                           "('Ssl_version','Ssl_cipher','wsrep_ready','wsrep_cluster_status')")
            status = {row["Variable_name"]: row["Value"] for row in cursor.fetchall()}
            if (status.get("Ssl_version") != "TLSv1.3" or not status.get("Ssl_cipher")
                    or status.get("wsrep_ready") != "ON" or status.get("wsrep_cluster_status") != "Primary"):
                raise RuntimeError("Expected a ready Galera connection over TLS 1.3")
        return DbMgr(connection)
    except BaseException:
        connection.close()
        raise
