"""
Task manager: queues tasks, assigns them to free FPGAs of the job's
configuration, and collects results.

Life of a task (same protocol as task_manager_par_new.py, made concurrent and
persistent):
  queued  -> a free+online board of the job's configuration is picked
  running -> params file uploaded to the board via TFTP as params.txt,
             "COMP" sent on UDP 40001 (the board acks with "OK")
  done    -> the board sends the result to HEAD_IP:50001; one listener thread
             receives all results and matches them to the board's task
  failed  -> TFTP error, error message from compute.c, or no result within
             TASK_TIMEOUT; retried up to MAX_ATTEMPTS times before failing
"""
import io
import logging
import os
import random
import re
import shutil
import socket
import threading
import time
import zipfile

from . import settings, tftp
from .cluster import BOARDS, POLLER, board_by_ip
from .state import LOCK, STATE, now

log = logging.getLogger("aquila.tasks")

TERMINAL = ("done", "failed", "cancelled")

# Messages compute.c sends instead of a result when something is wrong.
BOARD_ERROR_PATTERNS = ("unable to open", "problem while reading", "not valid", "bad request")


# ---------------------------------------------------------------------------
# Jobs
# ---------------------------------------------------------------------------

def _safe_name(name):
    name = os.path.basename(name.replace("\\", "/"))
    name = re.sub(r"[^A-Za-z0-9._-]", "_", name)
    return name or "params.txt"


def expand_param_uploads(files):
    """
    files: list of (filename, bytes). A .zip is expanded into its files.
    Returns a list of (filename, bytes) sorted naturally (params2 < params10).
    """
    out = []
    for filename, content in files:
        if filename.lower().endswith(".zip"):
            try:
                archive = zipfile.ZipFile(io.BytesIO(content))
            except zipfile.BadZipFile:
                raise ValueError("%s is not a valid zip archive" % filename)
            for info in archive.infolist():
                base = os.path.basename(info.filename)
                if info.is_dir() or not base or base.startswith(".") or "__MACOSX" in info.filename:
                    continue
                if info.file_size > settings.MAX_UPLOAD_BYTES:
                    raise ValueError("%s inside the zip is too large" % base)
                out.append((_safe_name(base), archive.read(info)))
        else:
            out.append((_safe_name(filename), content))
    if not out:
        raise ValueError("No parameter files found in the upload")

    def natural(item):
        return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", item[0])]

    return sorted(out, key=natural)


def create_job(name, config_id, files):
    """Create a job with one task per params file and queue every task."""
    with LOCK:
        config = STATE.configs.get(config_id)
        if config is None:
            raise KeyError("Configuration %s does not exist" % config_id)
        params = expand_param_uploads(files)
        job_id = STATE.next_id("job")
        job_dir = os.path.join(settings.DATA_DIR, "jobs", str(job_id))
        os.makedirs(job_dir, exist_ok=True)

        task_ids = []
        used = set()
        for filename, content in params:
            # keep names unique inside the job directory
            stored = filename
            n = 1
            while stored in used:
                root, ext = os.path.splitext(filename)
                stored = "%s_%d%s" % (root, n, ext)
                n += 1
            used.add(stored)
            path = os.path.join(job_dir, stored)
            with open(path, "wb") as f:
                f.write(content)

            task_id = STATE.next_id("task")
            STATE.tasks[task_id] = {
                "id": task_id,
                "job_id": job_id,
                "config_id": config_id,
                "params_file": stored,
                "params_path": path,
                "params_preview": content[:80].decode("utf-8", "replace").strip(),
                "status": "queued",
                "board_id": None,
                "ip": None,
                "result": None,
                "error": None,
                "attempts": 0,
                "submitted_at": now(),
                "started_at": None,
                "finished_at": None,
                "duration_ms": None,
            }
            STATE.queue.append(task_id)
            task_ids.append(task_id)

        STATE.jobs[job_id] = {
            "id": job_id,
            "name": name or "Job %d" % job_id,
            "config_id": config_id,
            "config_name": config["name"],
            "task_ids": task_ids,
            "created_at": now(),
        }
        STATE.log("Job '%s' submitted with %d task(s) on '%s'"
                  % (STATE.jobs[job_id]["name"], len(task_ids), config["name"]))
        STATE.save()
    MANAGER.wake()
    return job_summary(STATE.jobs[job_id])


def cancel_job(job_id):
    """Drop the job's queued tasks; tasks already on a board finish normally."""
    with LOCK:
        job = STATE.jobs[job_id]
        cancelled = 0
        for tid in job["task_ids"]:
            task = STATE.tasks[tid]
            if task["status"] == "queued":
                task.update(status="cancelled", finished_at=now())
                if tid in STATE.queue:
                    STATE.queue.remove(tid)
                cancelled += 1
        STATE.log("Job '%s' cancelled (%d queued task(s) dropped)" % (job["name"], cancelled))
        STATE.save()
        return job_summary(job)


def delete_job(job_id):
    with LOCK:
        job = STATE.jobs[job_id]
        if any(STATE.tasks[t]["status"] == "running" for t in job["task_ids"]):
            raise RuntimeError("Job has tasks running on FPGAs; cancel it and wait for them to finish")
        for tid in job["task_ids"]:
            if tid in STATE.queue:
                STATE.queue.remove(tid)
            STATE.tasks.pop(tid, None)
        del STATE.jobs[job_id]
        shutil.rmtree(os.path.join(settings.DATA_DIR, "jobs", str(job_id)), ignore_errors=True)
        STATE.save()


def _as_number(text):
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def job_summary(job, include_tasks=False):
    """Aggregate the results of a job's tasks."""
    tasks = [STATE.tasks[t] for t in job["task_ids"] if t in STATE.tasks]
    counts = {s: 0 for s in ("queued", "running", "done", "failed", "cancelled")}
    for t in tasks:
        counts[t["status"]] = counts.get(t["status"], 0) + 1
    total = len(tasks)
    finished = counts["done"] + counts["failed"] + counts["cancelled"]

    if total and finished == total:
        if counts["done"] == total:
            status = "completed"
        elif counts["done"] == 0 and counts["failed"] == 0:
            status = "cancelled"
        elif counts["done"] == 0:
            status = "failed"
        else:
            status = "partial"
    elif counts["running"] or finished:
        status = "running"
    else:
        status = "queued"

    started = [t["started_at"] for t in tasks if t["started_at"]]
    ended = [t["finished_at"] for t in tasks if t["finished_at"] and t["status"] != "cancelled"]
    durations = [t["duration_ms"] for t in tasks if t["status"] == "done" and t["duration_ms"] is not None]
    numbers = [_as_number(t["result"]) for t in tasks if t["status"] == "done"]
    numbers = [n for n in numbers if n is not None]

    summary = {
        "id": job["id"],
        "name": job["name"],
        "config_id": job["config_id"],
        "config_name": job.get("config_name"),
        "created_at": job["created_at"],
        "status": status,
        "total": total,
        "counts": counts,
        "progress": round(100.0 * finished / total, 1) if total else 0.0,
        "started_at": min(started) if started else None,
        "finished_at": max(ended) if (ended and finished == total) else None,
        # wall-clock time from first dispatch to last result
        "makespan_ms": round((max(ended) - min(started)) * 1000, 2) if (started and ended and finished == total) else None,
        "avg_task_ms": round(sum(durations) / len(durations), 2) if durations else None,
        "boards_used": sorted({t["board_id"] for t in tasks if t["board_id"]}),
        "numeric": {
            "count": len(numbers),
            "sum": sum(numbers),
            "min": min(numbers),
            "max": max(numbers),
            "mean": sum(numbers) / len(numbers),
        } if numbers else None,
    }
    if include_tasks:
        summary["tasks"] = [public_task(t) for t in tasks]
    return summary


def public_task(task):
    return {k: v for k, v in task.items() if k != "params_path"}


def results_csv(job_id):
    with LOCK:
        job = STATE.jobs[job_id]
        rows = ["task_id,params_file,fpga,ip,status,result,error,attempts,duration_ms"]
        for tid in job["task_ids"]:
            t = STATE.tasks[tid]

            def cell(v):
                v = "" if v is None else str(v)
                return '"%s"' % v.replace('"', '""') if ("," in v or '"' in v or "\n" in v) else v

            rows.append(",".join(cell(x) for x in (
                t["id"], t["params_file"], t["board_id"], t["ip"], t["status"],
                t["result"], t["error"], t["attempts"], t["duration_ms"])))
        return "\n".join(rows) + "\n"


# ---------------------------------------------------------------------------
# Dispatcher / executor / result listener
# ---------------------------------------------------------------------------

class TaskManager(object):
    def __init__(self):
        self.stop_event = threading.Event()
        self.wake_event = threading.Event()
        self.threads = []
        self.listener_error = None
        self.listener_sock = None
        self.listener_open = False
        self.listener_ready = threading.Event()   # set while the socket is bound
        self.listener_wanted = threading.Event()  # executor asks the listener to bind

    # -- lifecycle ---------------------------------------------------------------
    def start(self):
        self.stop_event.clear()
        self.threads = [threading.Thread(target=self._dispatch_loop, name="aquila-dispatcher", daemon=True)]
        if not settings.SIMULATE:
            self.threads.append(threading.Thread(target=self._listen_loop, name="aquila-results", daemon=True))
        for t in self.threads:
            t.start()

    def stop(self):
        self.stop_event.set()
        self.wake_event.set()
        if self.listener_sock:
            try:
                self.listener_sock.close()
            except OSError:
                pass

    def wake(self):
        self.wake_event.set()

    # -- dispatch ----------------------------------------------------------------
    def _dispatch_loop(self):
        while not self.stop_event.is_set():
            try:
                self._check_timeouts()
                self._dispatch()
            except Exception:
                log.exception("Dispatcher error")
            self.wake_event.wait(settings.DISPATCH_INTERVAL)
            self.wake_event.clear()

    def _dispatch(self):
        started = []
        with LOCK:
            for tid in list(STATE.queue):
                task = STATE.tasks[tid]
                config = STATE.configs.get(task["config_id"])
                if config is None:
                    STATE.queue.remove(tid)
                    task.update(status="failed", error="Configuration was deleted", finished_at=now())
                    continue
                free = [BOARDS[i] for i in config["fpgas"] if i in BOARDS and BOARDS[i].available]
                if not free:
                    continue
                # A retried task goes to another board when possible: results carry
                # no task id, so a late answer from the failed attempt must not be
                # mistaken for the result of the new one.
                failed_on = set(task.get("failed_on", []))
                fresh = [b for b in free if b.id not in failed_on]
                if failed_on and not fresh and any(BOARDS[i].status == "busy" for i in config["fpgas"] if i not in failed_on):
                    continue  # wait for another board instead of reusing the failed one
                # spread work: least-used free board first
                board = min(fresh or free, key=lambda b: (b.tasks_done + b.tasks_failed, b.id))
                STATE.queue.remove(tid)
                board.current_task = tid
                task.update(status="running", board_id=board.id, ip=board.ip,
                            started_at=now(), attempts=task["attempts"] + 1,
                            error=None, result=None)
                started.append((tid, board.ip))
            if started:
                STATE.save()
        for tid, ip in started:
            threading.Thread(target=self._execute, args=(tid, ip),
                             name="aquila-task-%d" % tid, daemon=True).start()

    def _execute(self, tid, ip):
        with LOCK:
            path = STATE.tasks[tid]["params_path"]
        try:
            with open(path, "rb") as f:
                params = f.read()
        except OSError as exc:
            self._fail(tid, "Cannot read params file: %s" % exc, retry=False)
            return

        if settings.SIMULATE:
            self._simulate(tid, ip, params)
            return

        try:
            tftp.upload(ip, settings.REMOTE_PARAMS_NAME, params, port=settings.TFTP_PORT)
        except Exception as exc:
            self._fail(tid, "TFTP upload failed: %s" % exc)
            return

        # The result can come back within microseconds of COMP: make sure the
        # result socket is bound before triggering the computation.
        self.listener_wanted.set()
        if not self.listener_ready.wait(3.0):
            self._fail(tid, self.listener_error or "Result listener not ready", retry=False)
            return
        self.listener_wanted.clear()

        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.settimeout(1.0)
            sock.sendto(b"COMP", (ip, settings.BOARD_UDP_PORT))
            try:
                ack, _ = sock.recvfrom(64)  # udp_server.c answers "OK"
                log.debug("Task %d: %s acknowledged COMP with %r", tid, ip, ack)
            except socket.timeout:
                log.debug("Task %d: no COMP ack from %s (result may still arrive)", tid, ip)
        except OSError as exc:
            self._fail(tid, "Could not send COMP: %s" % exc)
        finally:
            sock.close()
        # the result arrives on the listener socket

    def _simulate(self, tid, ip, params):
        """Fake board: same computation as compute.c (product of two ints)."""
        time.sleep(random.uniform(settings.SIM_MIN_TASK_S, settings.SIM_MAX_TASK_S))
        numbers = re.findall(r"-?\d+", params.decode("utf-8", "replace"))
        if len(numbers) >= 2:
            message = "%d" % (int(numbers[0]) * int(numbers[1]))
        else:
            message = "The content of the file is not valid!"
        self.handle_result(ip, message)

    def _has_running(self):
        with LOCK:
            return any(b.current_task is not None for b in BOARDS.values())

    def _listen_loop(self):
        """
        Receive results on RESULT_PORT. The socket is opened only while Aquila
        has tasks on the boards and closed after RESULT_SOCKET_IDLE_S idle
        seconds, so the port is never held when Aquila is not using the
        cluster. No SO_REUSEADDR: if another program owns the port we fail
        loudly instead of silently stealing its datagrams.
        """
        while not self.stop_event.is_set():
            if not (self._has_running() or self.listener_wanted.is_set()):
                self.listener_wanted.wait(0.5)
                continue
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                sock.bind(("0.0.0.0", settings.RESULT_PORT))
            except OSError as exc:
                self.listener_error = ("Cannot listen on UDP %d: %s. Another program is using it; "
                                       "set AQUILA_RESULT_PORT to a free port (and HEAD_UDP_SERVER_PORT "
                                       "in the boards' config_apps.h)." % (settings.RESULT_PORT, exc))
                log.error(self.listener_error)
                sock.close()
                self.stop_event.wait(5)
                continue
            self.listener_error = None
            self.listener_sock = sock
            self.listener_open = True
            self.listener_ready.set()
            sock.settimeout(1.0)
            log.info("Listening for Aquila results on UDP %d", settings.RESULT_PORT)
            idle_since = None
            while not self.stop_event.is_set():
                try:
                    data, addr = sock.recvfrom(4096)
                except socket.timeout:
                    if self._has_running():
                        idle_since = None
                    elif idle_since is None:
                        idle_since = time.time()
                    elif time.time() - idle_since > settings.RESULT_SOCKET_IDLE_S:
                        # Decide and mark "not ready" atomically with the dispatcher
                        # (which assigns boards under LOCK): a task dispatched after
                        # this point waits for the socket to be bound again.
                        with LOCK:
                            if not any(b.current_task is not None for b in BOARDS.values()) \
                                    and not self.listener_wanted.is_set():
                                self.listener_ready.clear()
                                break
                        idle_since = None
                    continue
                except OSError:
                    break
                self.handle_result(addr[0], data.decode("utf-8", "replace"))
            self.listener_ready.clear()
            sock.close()
            self.listener_sock = None
            self.listener_open = False
            log.info("Released UDP %d", settings.RESULT_PORT)

    # -- completion ----------------------------------------------------------------
    def handle_result(self, ip, message):
        message = message.strip()
        with LOCK:
            board = board_by_ip(ip)
            if board is None or not board.in_pool:
                return  # not an Aquila board: not our business
            if board.current_task is None:
                STATE.log("Unexpected message from FPGA %d (%s): %s" % (board.id, ip, message[:120]), "warning")
                return
            tid = board.current_task
            task = STATE.tasks.get(tid)
            board.online = True
            board.missed = 0
            board.last_seen = now()
            if task is None or task["status"] != "running":
                board.current_task = None
                return
        if any(p in message.lower() for p in BOARD_ERROR_PATTERNS):
            self._fail(tid, message, retry=False)
            return
        with LOCK:
            t = now()
            task.update(status="done", result=message, finished_at=t,
                        duration_ms=round((t - task["started_at"]) * 1000, 2))
            board.current_task = None
            board.tasks_done += 1
            board.timeouts = 0
            self._after_task(task)
        self.wake()

    def _fail(self, tid, error, retry=True):
        with LOCK:
            task = STATE.tasks.get(tid)
            if task is None or task["status"] != "running":
                return
            board = BOARDS.get(task["board_id"])
            if board is not None and board.current_task == tid:
                board.current_task = None
                board.tasks_failed += 1
            if task["board_id"] is not None:
                task.setdefault("failed_on", [])
                if task["board_id"] not in task["failed_on"]:
                    task["failed_on"].append(task["board_id"])
            if retry and task["attempts"] < settings.MAX_ATTEMPTS:
                STATE.log("Task %d (%s) failed on FPGA %s: %s - retrying"
                          % (tid, task["params_file"], task["board_id"], error), "warning")
                task.update(status="queued", error=error, board_id=None, ip=None, started_at=None)
                STATE.queue.insert(0, tid)
                STATE.save()
            else:
                t = now()
                task.update(status="failed", error=error, finished_at=t,
                            duration_ms=round((t - task["started_at"]) * 1000, 2) if task["started_at"] else None)
                self._after_task(task)
        self.wake()

    def _check_timeouts(self):
        expired = []
        with LOCK:
            limit = now() - settings.TASK_TIMEOUT
            for board in BOARDS.values():
                tid = board.current_task
                if tid is None:
                    continue
                task = STATE.tasks.get(tid)
                if task and task["started_at"] and task["started_at"] < limit:
                    expired.append((tid, board))
            for tid, board in expired:
                # don't hand the next task to a board that just went silent;
                # the poller will bring it back if it answers PING again
                board.online = False
                board.timeouts += 1
                if board.timeouts >= settings.QUARANTINE_AFTER and not board.quarantined:
                    board.quarantined = True
                    STATE.log("FPGA %d quarantined: %d tasks in a row without a result"
                              % (board.id, board.timeouts), "error")
        for tid, board in expired:
            self._fail(tid, "No result from %s within %ss" % (board.ip, settings.TASK_TIMEOUT))
        if expired:
            POLLER.poll_now()

    def _after_task(self, task):
        job = STATE.jobs.get(task["job_id"])
        if job:
            summary = job_summary(job)
            if summary["status"] in ("completed", "failed", "partial"):
                STATE.log("Job '%s' finished: %d done, %d failed"
                          % (job["name"], summary["counts"]["done"], summary["counts"]["failed"]),
                          "info" if summary["status"] == "completed" else "warning")
        STATE.save()


MANAGER = TaskManager()
