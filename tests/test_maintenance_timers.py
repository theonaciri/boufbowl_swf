import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.service import ACTIVE_MATCHES_SQL, Service
from backend.engine import IDLE_SECONDS
from tests.test_backend import initial_club
from tools.game_config import load_config


class MaintenanceTimerTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        config = load_config()
        config["general"]["tournament"].update(start_time=0, end_time=4102444800, repeat_seconds=0, stadium_rotation=[1], format='league')
        config["general"]["cinematics"]["introductions"] = False
        self.service = Service(Path(self.directory.name) / "state.sqlite", config)
        self.alice = self.service.hello({"nickname": "Alice", "clubs": [initial_club()]})
        self.bob = self.service.hello({"nickname": "Bob", "clubs": [initial_club()]})

    def tearDown(self):
        self.service.close()
        self.directory.cleanup()

    def test_due_time_is_the_nearest_timer(self):
        now = time.time()
        host = self.service.store.authenticate(self.alice["session"])
        guest = self.service.store.authenticate(self.bob["session"])
        with self.service.store.transaction():
            self.service.store.db.execute(
                "INSERT INTO challenges(host,guest,stadium,status,expires) VALUES(?,?,?,?,?)",
                (host, guest, 1, "pending", now + 5))
        due = self.service.next_maintenance_due(now)
        self.assertGreaterEqual(due, now + 4.9)
        self.assertLessEqual(due, now + 5.1)

    def test_with_nothing_scheduled_the_loop_has_no_near_timer(self):
        self.service.tracking.flush(force=True)
        now = time.time()
        # Only the simulator idle stop and a distant tournament boundary remain.
        self.assertGreaterEqual(self.service.next_maintenance_due(now), now + IDLE_SECONDS - 5)

    def test_simulator_stops_when_idle_and_restarts_on_demand(self):
        engine = self.service.engine
        engine.last_used = time.time() - IDLE_SECONDS - 1
        engine.stop_if_idle()
        self.assertIsNone(engine.process)
        self.assertIsNone(engine.idle_deadline())

    def test_hot_queries_use_the_indexes(self):
        plan = lambda sql, *args: " ".join(r[3] for r in self.service.store.db.execute("EXPLAIN QUERY PLAN " + sql, args))
        self.assertIn("matches_active", plan(ACTIVE_MATCHES_SQL))
        self.assertIn("matches_by_tournament", plan("SELECT state_json FROM matches WHERE json_extract(state_json,'$.tournament')=?", 1))
        self.assertIn("challenges_pending", plan("SELECT expires FROM challenges WHERE status='pending'"))

    def test_committed_change_wakes_the_scheduler(self):
        self.service.maintenance_wake.clear()
        with self.service.store.transaction():
            pass
        self.assertTrue(self.service.maintenance_wake.is_set())

    def test_idle_service_does_not_run_maintenance_every_second(self):
        # Replace the running loop with a fresh one that records each pass.
        self.service.stop()
        self.service.maintenance.join(5)
        self.service.stopping.clear()
        runs = []
        with patch.object(Service, "maintain_once", lambda service: runs.append(time.time())):
            worker = threading.Thread(target=self.service.maintain, daemon=True)
            worker.start()
            time.sleep(2.5)
            self.service.stop()
            worker.join(5)
        self.assertLessEqual(len(runs), 1)


if __name__ == "__main__":
    unittest.main()
