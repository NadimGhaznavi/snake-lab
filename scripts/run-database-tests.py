#!/usr/bin/env python3
"""Run DAL tests on a disposable local MariaDB, then remove its data.

Run with: venv/bin/python scripts/run-database-tests.py
Add --e1 to include the local architecture fixtures (Linux bubblewrap required).
Requires mariadb-install-db and mariadbd, plus permission to open local sockets.
No installed Snake Lab database or credentials are used.
"""

import argparse
import os
import sys
from pathlib import Path
import socket
import subprocess
import tempfile
import time

import pymysql


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--e1", action="store_true", help="Include isolated Elaboration E1 checks")
    parser.add_argument("--all", action="store_true", help="Run full test discovery on the disposable database")
    parser.add_argument("--e2", action="store_true", help="Exercise durable E2 admission and recovery")
    parser.add_argument("--long", action="store_true", help="Run the E2 1000/1500 CPU pair and independent 1000 control")
    args = parser.parse_args()
    if args.long:
        args.e2 = True
    root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix='snake-live-dal-', dir='/tmp') as directory:
        work = Path(directory)
        data = work / 'data'
        initialized = subprocess.run([
            '/usr/bin/mariadb-install-db', '--no-defaults', f'--datadir={data}',
            '--auth-root-authentication-method=normal', '--skip-test-db',
        ], capture_output=True, text=True)
        if initialized.returncode:
            raise RuntimeError(initialized.stdout + initialized.stderr)
        with socket.socket() as probe:
            probe.bind(('127.0.0.1', 0))
            port = probe.getsockname()[1]
        db_socket = str(work / 'db.sock')
        with (work / 'server.log').open('w') as log:
            server = subprocess.Popen([
                '/usr/sbin/mariadbd', '--no-defaults', f'--datadir={data}',
                f'--socket={db_socket}', f'--pid-file={work / "db.pid"}',
                '--bind-address=127.0.0.1', f'--port={port}', '--skip-name-resolve',
                '--innodb-buffer-pool-size=64M', '--max-connections=20',
            ], stdout=log, stderr=subprocess.STDOUT)
            try:
                deadline = time.monotonic() + 25
                while True:
                    try:
                        connection = pymysql.connect(unix_socket=db_socket, user='root', connect_timeout=1)
                        with connection.cursor() as cursor:
                            cursor.execute('SELECT VERSION()')
                            print('Isolated MariaDB:', cursor.fetchone()[0], flush=True)
                        connection.close()
                        break
                    except pymysql.Error:
                        if server.poll() is not None or time.monotonic() >= deadline:
                            raise RuntimeError((work / 'server.log').read_text())
                        time.sleep(0.1)
                env = dict(os.environ, SNAKELAB_TEST_DB_SOCKET=db_socket, SNAKELAB_TEST_DB_PORT=str(port))
                if args.e1:
                    env["SNAKELAB_E1_LOCAL"] = "1"
                selection = [
                    'tests.test_database_integration', 'tests.test_database_migration',
                    'tests.test_dbmgr', 'tests.test_database', 'tests.test_benchmark', 'tests.test_reporting',
                ]
                if args.e1:
                    selection.extend(['tests.test_e1_catalogue', 'tests.test_e1_runtime'])
                if args.e2:
                    env["SNAKELAB_E2_LOCAL"] = "1"
                    selection.extend(["tests.test_e2_execution", "tests.test_e2_recovery", "tests.test_e2_live",
                                      "tests.test_pod_attempt"])
                if args.long:
                    env["SNAKELAB_E2_LONG"] = "1"
                if args.all:
                    selection = ['discover', '-s', 'tests']
                result = subprocess.run([sys.executable, '-B', '-m', 'unittest', *selection, '-v'],
                                        cwd=root, env=env)
            finally:
                server.terminate()
                try:
                    server.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait(timeout=5)
        return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
