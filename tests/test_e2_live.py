"""E2 real CPU trials through disposable local workers. The long pair is opt-in."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

import zmq

from prototypes.e1.activity.Catalogue import Catalogue
from prototypes.e1.demo import HERE
from prototypes.e1.entity import Role
from prototypes.e1.interface.LocalWorker import LocalWorker
from scripts.check_epoch_prefix import compare
from tests.e2_support import E2Fixture


class LiveTests(E2Fixture):
    def setUp(self):
        super().setUp()
        catalogue = Catalogue(self.catalogue, LocalWorker())
        for role in Role:
            source = (HERE / "builtin" / f"{role}.py").read_text()
            registered = catalogue.register(role, source, builtin=True)
            self.assertEqual(registered.version, 1, registered)

    def trial(self, budget):
        config = self.config | {"epochs": budget}
        self.client.submit(config)  # Discard the commit acknowledgement.
        recovered = self.client.submit(config)
        self.assertTrue(recovered["duplicate"])
        run_id = recovered["simulation_id"]
        with tempfile.TemporaryDirectory() as tmp, zmq.Context() as ctx, ctx.socket(zmq.SUB) as events:
            endpoint = "ipc://" + str(Path(tmp) / "events")
            events.setsockopt(zmq.SUBSCRIBE, b"")
            events.connect(endpoint)
            started = time.monotonic()
            process = subprocess.Popen([sys.executable, "-B", "-m", "tests.e2_sidecar",
                                        self.database, endpoint], stdout=subprocess.PIPE, text=True)
            observed = 0
            try:
                while process.poll() is None:
                    if time.monotonic() - started > 950:
                        self.fail("Worker exceeded the trial deadline")
                    if events.poll(100):
                        message = events.recv_json()
                        self.assertEqual(message["simulation_id"], run_id)
                        if message["event"] == "epoch":
                            observed += 1
                            if observed == 400:
                                fresh = self.connection()
                                self.assertIsNone(fresh.claim("1" * 32))
                                self.assertNotIn("result", fresh.read(run_id))
                                self.assertEqual(self.client.submit(config)["simulation_id"], run_id)
                                self.assertEqual(self.client.submit(config | {"epochs": 2000})["status"], "busy")
                                print(f"E2 {budget}: reconnected at epoch 400", flush=True)
                output = process.communicate()[0]
                self.assertEqual(process.returncode, 0)
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait()
                process.stdout.close()
        sidecar = json.loads(output)
        reply = self.connection().read(run_id)
        self.assertEqual(reply["status"], "completed", reply.get("diagnostic"))
        self.assertEqual(len(reply["attempts"]), 1)
        self.assertEqual(len(reply["result"]["epochs"]), budget)
        metrics = reply["result"]["metrics"] | sidecar | {
            "budget": budget, "steps": reply["result"]["summary"]["total_steps"],
            "events_observed": observed, "total_s": time.monotonic() - started,
            "torch": reply["result"]["packages"]["torch"], "python": reply["result"]["python"],
        }
        print("E2 trial " + json.dumps(metrics), flush=True)
        return reply

    def test_smoke(self):
        result = self.trial(4)
        self.assertEqual(result["result"]["replay_calls"]["sample"], 4)

    @unittest.skipUnless(os.getenv("SNAKELAB_E2_LONG"), "opt-in 1000/1500 CPU pair")
    def test_prefix(self):
        short = self.trial(1000)
        long = self.trial(1500)
        self.assertNotEqual(short["simulation_id"], long["simulation_id"])
        short = self.connection().read(short["simulation_id"])
        check = compare(short["result"]["epochs"], long["result"]["epochs"])
        self.assertEqual(check["differences"], {})
        match = self.client.submit(self.config | {"epochs": 1000})
        self.assertTrue(match["duplicate"])
        self.assertEqual(match["simulation_id"], long["simulation_id"])
        print("E2 prefix " + json.dumps(check), flush=True)
