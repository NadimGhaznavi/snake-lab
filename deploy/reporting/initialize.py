"""Provision the private development schema once. No passwords in argv or output."""

import json
import os
from pathlib import Path
import secrets
import subprocess


def main():
    state = Path("/var/lib/snakelab4-report")
    sql = ["CREATE DATABASE reports CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;",
           "USE reports;", Path("prototypes/reporting/schema.sql").read_text()]
    for role, grants in (("reader", "SELECT"), ("writer", "SELECT, INSERT")):
        password = secrets.token_hex(32)
        path = state / (role + ".json")
        with path.open("x") as stream:
            json.dump(dict(unix_socket="/socket/db.sock", database="reports", user=role,
                           password=password), stream)
        path.chmod(0o400)
        os.chown(path, 65532, 65532)
        sql.append(f"CREATE USER '{role}'@'localhost' IDENTIFIED BY '{password}';")
        sql.append(f"GRANT {grants} ON reports.* TO '{role}'@'localhost';")
    result = subprocess.run(["podman", "exec", "-i", "snakelab4-report-db", "mariadb",
                             "--no-defaults", "--socket=/socket/db.sock", "-umysql"],
                            text=True, input="\n".join(sql), stderr=subprocess.PIPE)
    if result.returncode:
        raise RuntimeError("Reporting schema initialization failed. Check the private database state.")


if __name__ == "__main__":
    main()
