"""
In-memory state of the platform (configurations, jobs, tasks, queue),
persisted as JSON in DATA_DIR so a restart of the API does not lose history.

One re-entrant lock (LOCK) protects everything: the cluster poller, the task
manager threads and the HTTP handlers all take it before touching state.
"""
import json
import os
import threading
import time

from . import settings

LOCK = threading.RLock()

STATE_FILE = os.path.join(settings.DATA_DIR, "state.json")


def now():
    return time.time()


class State(object):
    def __init__(self):
        self.configs = {}     # id -> config dict
        self.jobs = {}        # id -> job dict
        self.tasks = {}       # id -> task dict
        self.queue = []       # FIFO of task ids waiting for a board
        self.counters = {"config": 0, "job": 0, "task": 0}
        self.events = []      # recent activity log shown in the GUI

    # -- ids -----------------------------------------------------------------
    def next_id(self, kind):
        self.counters[kind] += 1
        return self.counters[kind]

    # -- activity log ----------------------------------------------------------
    def log(self, message, level="info"):
        self.events.append({"time": now(), "level": level, "message": message})
        del self.events[:-200]

    # -- persistence -------------------------------------------------------------
    def save(self):
        os.makedirs(settings.DATA_DIR, exist_ok=True)
        payload = {
            "configs": list(self.configs.values()),
            "jobs": list(self.jobs.values()),
            "tasks": list(self.tasks.values()),
            "queue": self.queue,
            "counters": self.counters,
            "events": self.events[-50:],
        }
        tmp = STATE_FILE + ".tmp"
        with open(tmp, "w") as f:
            json.dump(payload, f, indent=1)
        os.replace(tmp, STATE_FILE)

    def load(self):
        if not os.path.exists(STATE_FILE):
            return
        with open(STATE_FILE) as f:
            payload = json.load(f)
        self.configs = {c["id"]: c for c in payload.get("configs", [])}
        self.jobs = {j["id"]: j for j in payload.get("jobs", [])}
        self.tasks = {t["id"]: t for t in payload.get("tasks", [])}
        self.queue = [tid for tid in payload.get("queue", []) if tid in self.tasks]
        self.counters.update(payload.get("counters", {}))
        self.events = payload.get("events", [])

        # Tasks that were on a board when the API stopped cannot be trusted:
        # put them back in front of the queue.
        interrupted = [t for t in self.tasks.values() if t["status"] == "running"]
        for task in sorted(interrupted, key=lambda t: t["id"], reverse=True):
            task.update(status="queued", board_id=None, ip=None, started_at=None)
            self.queue.insert(0, task["id"])
        if interrupted:
            self.log("Re-queued %d task(s) interrupted by an API restart" % len(interrupted), "warning")
        for config in self.configs.values():
            if config.get("deploy_status") == "deploying":
                config["deploy_status"] = "failed"
                config["deploy_log"] = "Interrupted by an API restart"
            vivado = config.get("vivado") or {}
            if vivado.get("status") == "building":
                vivado["status"] = "failed"
                vivado["log"] = (vivado.get("log") or "") + "\nAQUILA: interrupted by an API restart"


STATE = State()
