"""T06: fail on either side of the commit and reconnect a fresh reader."""

from unittest.mock import Mock, patch
from uuid import uuid4

import pymysql
import zmq

from prototypes.e1.interface.LocalWorker import WorkerLimitExceeded
from prototypes.e2.activity.Sidecar import Sidecar, persist
from prototypes.e2.activity.Supervisor import Supervisor
from prototypes.e2.entity import RetiredAttempt
from tests.e2_support import E2Fixture, member_sockets, report, socket_manager


class RecoveryTests(E2Fixture):
    def setUp(self):
        super().setUp()
        self.seed_catalogue()
        self.config["epochs"] = 1500
        self.run_id = self.client.submit(self.config)["simulation_id"]
        self.attempt = self.store.claim(uuid4().hex)

    def drop_reply(self, committed, *, switch_member=False):
        connection = self.store.db.manager._connection
        original_session = connection.thread_id()
        commit = connection.commit
        count = 0

        def interrupted():
            nonlocal count
            count += 1
            if count > 1:
                return commit()
            if committed:
                commit()
            # Force reconciliation to open a new database session in both cases.
            connection.close()
            if switch_member:
                self.store.db.connect = lambda: socket_manager(self.database, 1)
            raise pymysql.OperationalError(2013, "injected loss of commit reply")

        with patch.object(connection, "commit", interrupted), patch.object(
                self.store, "finish", wraps=self.store.finish) as writes:
            persist(self.store, self.attempt, report(self.config["epochs"]), retry_delay=0)
            self.assertEqual(writes.call_count, 1 if committed else 2)
            connection = self.store.db.manager._connection
            if switch_member:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT @@wsrep_node_name AS member, @@wsrep_sync_wait AS wait_mode")
                    self.assertEqual(cursor.fetchone(), {"member": "node2", "wait_mode": 1})
            else:
                self.assertNotEqual(connection.thread_id(), original_session)
        recovered = self.connection(member=-1).read(self.run_id)
        self.assertEqual(recovered, self.connection().read(self.run_id))
        self.assertEqual(recovered["status"], "completed")
        self.assertEqual(recovered["attempt"], 1)
        self.assertEqual(recovered["result"], report(self.config["epochs"]))

    def test_reconcile_on_another_member(self):
        if len(member_sockets()) == 1:
            self.skipTest("Requires the three-member Galera harness")
        self.drop_reply(True, switch_member=True)

    def test_retry_on_another_member(self):
        if len(member_sockets()) == 1:
            self.skipTest("Requires the three-member Galera harness")
        self.drop_reply(False, switch_member=True)

    def test_ack_lost_after_commit(self):
        self.drop_reply(True)

    def test_disconnect_before_commit(self):
        self.drop_reply(False)

    def test_buffer_lost_after_commit_does_not_replay(self):
        self.store.finish(self.attempt, report(self.config["epochs"]))
        supervisor = Supervisor(self.connection(), Mock())
        completed = supervisor.reap(self.attempt, Mock(wait=lambda: 1))
        self.assertEqual(completed["status"], "completed")
        self.assertIsNone(supervisor.dispatch())
        supervisor.launch.assert_not_called()

    def test_replacement_rejects_stale_buffer(self):
        self.store.lost(self.attempt, "buffer lost")
        replacement = self.connection().claim(uuid4().hex)
        with self.assertRaises(RetiredAttempt):
            persist(self.store, self.attempt, report(self.config["epochs"]), retry_delay=0)
        self.store.finish(replacement, report(self.config["epochs"]))
        self.assertEqual(self.store.read(self.run_id)["attempt"], 2)

    def test_unknown_commit_cannot_authorize_replacement(self):
        current = self.store.read
        reads = 0

        def interrupted_read(run_id):
            nonlocal reads
            reads += 1
            if reads == 1:
                raise pymysql.OperationalError(2013, "injected read fault")
            return current(run_id)

        finish = self.store.finish
        writes = 0

        def interrupted_write(attempt, result):
            nonlocal writes
            writes += 1
            if writes == 1:
                raise pymysql.OperationalError(2013, "injected write fault")
            return finish(attempt, result)

        with patch.object(self.store, "read", interrupted_read), patch.object(
                self.store, "finish", interrupted_write):
            persist(self.store, self.attempt, report(self.config["epochs"]), retry_delay=0)
        self.assertEqual((reads, writes), (2, 2))
        self.assertEqual(current(self.run_id)["attempt"], 1)

    def test_halt_requires_explicit_reconciliation(self):
        self.store.lost(self.attempt, "eviction", retries=0)
        restarted = self.connection()
        self.assertIsNone(restarted.claim(uuid4().hex))
        with self.assertRaises(RetiredAttempt):
            restarted.authorize_retry("0" * 32, "operator-1")
        restarted.authorize_retry(self.run_id, "operator-1")
        self.assertEqual(restarted.claim(uuid4().hex).number, 2)
        with self.assertRaises(RetiredAttempt):
            restarted.authorize_retry(self.run_id, "operator-1")

    def test_limit_is_terminal_and_cannot_trigger_infrastructure_replay(self):
        sidecar = Sidecar(self.store, self.catalogue, None)
        with patch.object(sidecar, "_run", side_effect=WorkerLimitExceeded("CPU time")):
            result = sidecar.run_once(self.attempt.owner)
        self.assertEqual(result["status"], "failed")
        self.assertIsNone(self.store.claim(uuid4().hex))
        record = self.store.read(self.run_id)
        self.assertEqual(record["diagnostic"]["operation"], "resource_limit")
        self.assertNotIn("result", record)

    def test_permanent_commit_fault_is_not_retried(self):
        with patch.object(self.store.db.manager, "insert", side_effect=pymysql.DataError(1406, "too long")):
            with self.assertRaises(pymysql.Error):
                persist(self.store, self.attempt, report(self.config["epochs"]), retry_delay=0)
        self.assertEqual(self.store.read(self.run_id)["status"], "running")

    def test_telemetry_failure_is_nonfatal(self):
        publisher = Mock()
        publisher.send_json.side_effect = zmq.Again()
        Sidecar(self.store, self.catalogue, None, publisher)._event(self.attempt, "epoch")
        publisher.send_json.assert_called_once()
