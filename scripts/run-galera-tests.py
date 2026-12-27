#!/usr/bin/env python3
"""Exercise E2 against three temporary Galera members in a private Linux network."""

import argparse
from contextlib import ExitStack
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from uuid import uuid4

import pymysql


ROOT = Path(__file__).resolve().parents[1]
PROVIDER = Path("/usr/lib/galera/libgalera_smm.so")


def wait_for(server, path, size):
    deadline = time.monotonic() + 65
    status = {}
    while server.poll() is None and time.monotonic() < deadline:
        try:
            with pymysql.connect(unix_socket=str(path), user="root", connect_timeout=2,
                                 read_timeout=3, autocommit=True) as db, db.cursor() as cursor:
                cursor.execute("SHOW GLOBAL STATUS LIKE 'wsrep_%'")
                status = dict(cursor.fetchall())
                if (status.get("wsrep_cluster_size") == str(size)
                        and status.get("wsrep_cluster_status") == "Primary"
                        and status.get("wsrep_local_state_comment") == "Synced"
                        and status.get("wsrep_ready") == "ON"):
                    cursor.execute("SELECT VERSION(), @@wsrep_node_name, @@wsrep_sync_wait")
                    version, name, wait = cursor.fetchone()
                    return dict(member=name, size=size, server=version, sync_wait=wait,
                                provider=status["wsrep_provider_version"],
                                cluster=status["wsrep_cluster_state_uuid"])
        except pymysql.Error:
            pass
        time.sleep(0.2)
    raise RuntimeError(f"Galera failed to synchronize {path.name}: {status.get('wsrep_cluster_status')}")


def stop(server):
    if server.poll() is None:
        server.terminate()
        try:
            server.wait(timeout=20)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait()


def private_tls(work):
    # One-day test leaf and an unrelated trust anchor. Only the public leaf
    # is copied into the fixture's sidecar delivery directory.
    for name in ("loopback", "untrusted"):
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                        "-days", "1", "-subj", "/CN=galera-fixture",
                        "-addext", "subjectAltName=IP:127.0.0.1",
                        "-keyout", str(work / f"{name}.key"),
                        "-out", str(work / f"{name}.pem")],
                       stderr=subprocess.PIPE, check=True)


def cluster(stack, work, tls=False):
    group = "snake-" + uuid4().hex[:12]
    members = []
    # TLS probes use three independent singletons. Only the TLS 1.3 server receives
    # test data. The other two must fail during connection establishment.
    for index in range(3):
        name = f"node{index + 1}"
        data = work / name
        path = work / f"{name}.sock"
        subprocess.run(["/usr/bin/mariadb-install-db", "--no-defaults", f"--datadir={data}",
                        "--auth-root-authentication-method=normal", "--skip-test-db"],
                       check=True, stdout=subprocess.DEVNULL)
        conf = work / f"{name}.cnf"
        transport = "skip_networking"
        if tls:
            transport = f"bind_address=127.0.0.1\nport={33306 + index}\n"
            if index == 2:
                transport += "skip_ssl"
            else:
                transport += (f"ssl_cert={work}/loopback.pem\nssl_key={work}/loopback.key\n"
                              f"tls_version={'TLSv1.3' if index == 0 else 'TLSv1.2'}")
        conf.write_text(f"""[mariadbd]
datadir={data}
socket={path}
pid_file={work}/{name}.pid
{transport}
skip_name_resolve
server_id={index + 1}
binlog_format=ROW
innodb_autoinc_lock_mode=2
innodb_buffer_pool_size=64M
wsrep_on=ON
wsrep_provider={PROVIDER}
wsrep_cluster_name={group + name if tls else group}
wsrep_node_name={name}
wsrep_node_address=127.0.0.1:{4567 + index}
wsrep_cluster_address=gcomm://{"127.0.0.1:4567" if index and not tls else ""}
wsrep_provider_options=gmcast.listen_addr=tcp://127.0.0.1:{4567 + index};ist.recv_addr=127.0.0.1:{4667 + index};gcache.size=16M
wsrep_sst_method=rsync
wsrep_sst_receive_address=127.0.0.1:{4767 + index}
wsrep_sync_wait=1
""")
        log = stack.enter_context((work / f"{name}.log").open("w"))
        server = subprocess.Popen(["/usr/sbin/mariadbd", f"--defaults-file={conf}"],
                                  cwd=work, stdout=log, stderr=subprocess.STDOUT)
        stack.callback(stop, server)
        members.append((server, path))
        wait_for(server, path, 1 if tls else len(members))
    if tls:
        print("TLS fixture: one Galera writer and two isolated negative endpoints", flush=True)
        return [members[0][1].as_posix()]
    observations = [wait_for(server, path, 3) for server, path in members]
    if (len({row["cluster"] for row in observations}) != 1
            or any(row["sync_wait"] != 1 for row in observations)):
        raise RuntimeError("Expected a single cluster with synchronized reads")
    print("Galera ready", json.dumps(observations), flush=True)
    return [str(path) for _, path in members]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    suite = parser.add_mutually_exclusive_group()
    suite.add_argument("--pod-tls", action="store_true", help="Test TLS independently of replication")
    suite.add_argument("--pod", action="store_true", help="Run the independent learner and sidecar rehearsal")
    suite.add_argument("--storage-only", action="store_true", help="Skip CPU workloads")
    parser.add_argument("--long", action="store_true", help="Include full CPU budgets in the selected suite")
    args = parser.parse_args()
    if args.long and args.storage_only:
        parser.error("--long requires CPU workloads")
    if not PROVIDER.is_file():
        parser.error(f"Missing Galera provider {PROVIDER}")
    if "SNAKELAB_PARENT_NET" not in os.environ:
        env = dict(os.environ, SNAKELAB_PARENT_NET=os.readlink("/proc/self/ns/net"))
        os.execvpe("unshare", ["unshare", "--user", "--map-current-user", "--keep-caps",
                              "--net", "sh", "-ec", 'ip link set lo up\n'
                              'exec setpriv --ambient-caps=-all --inh-caps=-all "$@"',
                              "galera", sys.executable, "-B", *sys.argv], env)
    if (os.environ.pop("SNAKELAB_PARENT_NET") == os.readlink("/proc/self/ns/net")
            or socket.if_nameindex() != [(1, "lo")]):
        parser.error("A new loopback-only network namespace is required")
    with tempfile.TemporaryDirectory(prefix="snake-galera-", dir="/tmp") as tmp, ExitStack() as stack:
        work = Path(tmp)
        try:
            if args.pod_tls:
                private_tls(work)
            members = cluster(stack, work, tls=args.pod_tls)
            env = dict(os.environ, SNAKELAB_E2_LOCAL="1", SNAKELAB_TEST_DB_SOCKET=members[0])
            env.pop("SNAKELAB_POD_TLS_FIXTURE", None)
            env.pop("SNAKELAB_TEST_GALERA", None)
            if args.pod_tls:
                env["SNAKELAB_POD_TLS_FIXTURE"] = str(work)
            else:
                env["SNAKELAB_TEST_GALERA"] = json.dumps(members)
            env.pop("SNAKELAB_POD_LONG", None)
            env.pop("SNAKELAB_E2_LONG", None)
            if args.long:
                env["SNAKELAB_POD_LONG" if args.pod or args.pod_tls else "SNAKELAB_E2_LONG"] = "1"
            selection = ["tests.test_e2_execution", "tests.test_e2_recovery", "tests.test_e3_controller"]
            if not args.storage_only:
                selection.extend(["tests.test_e2_live", "tests.test_pod_attempt", "tests.test_e3_migration"])
            if args.pod or args.pod_tls:
                selection = ["tests.test_pod_attempt", "tests.test_e3_migration"]
            return subprocess.run([sys.executable, "-B", "-m", "unittest", "-v", *selection],
                                  cwd=ROOT, env=env).returncode
        except Exception:
            for log in sorted(work.glob("*.log")):
                lines = log.read_text().splitlines()
                errors = [line for line in lines if "[ERROR]" in line]
                print(log.name, *errors[-12:], *lines[-8:], sep="\n", file=sys.stderr)
            raise


if __name__ == "__main__":
    sys.exit(main())
