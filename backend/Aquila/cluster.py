"""
Board registry and device polling.

Each Zedboard runs the lwIP UDP server from sample_project (udp_server.c):
a "PING" datagram on port 40001 is answered with "PONG" to the sender.
The poller pings every enabled board every POLL_INTERVAL seconds from a
single socket and records which boards are alive and their round-trip time.
"""
import json
import logging
import os
import random
import socket
import threading
import time

from . import settings
from .state import LOCK, STATE, now

log = logging.getLogger("aquila.cluster")

# Board number -> Digilent JTAG cable serial (from configure.tcl)
JTAG_CABLES = {
    1: "210248A49862", 2: "210248A4995D", 3: "210248A49B13", 4: "210248A49B10",
    5: "210248A49A79", 6: "210248707372", 7: "210248707367", 8: "210248707371",
    9: "210248690208", 10: "210248707374", 11: "210248A49841", 12: "210248A49886",
    13: "210248A49920", 14: "210248A4990A", 15: "210248A4991E", 16: "210248A49906",
    17: "210248A4991B", 18: "210248A49915", 19: "210248A4988D", 20: "210248A49C34",
    21: "210248AA59AC", 22: "210248AA5879", 23: "210248AA5A37", 24: "210248AA57B3",
    25: "210248AA5921", 26: "210248AA58C2", 27: "210248AA5A43", 28: "210248AA590E",
    29: "210248AA5924", 30: "210248AA59B0", 31: "210248AA58BF", 32: "210248AA5709",
    33: "210248AA5686", 34: "210248AA5913", 35: "210248AA591C", 36: "210248AA591F",
    37: "210248AA59A6", 38: "210248AA59B1", 39: "210248AA590D", 40: "210248AA5914",
}


# ---------------------------------------------------------------------------
# Pool / broken boards (shared cluster: Aquila only touches its pool)
# ---------------------------------------------------------------------------

CLUSTER_FILE = os.path.join(settings.DATA_DIR, "cluster.json")


class ClusterSettings(object):
    def __init__(self):
        self.pool = set()     # boards reserved for Aquila
        self.broken = set()   # boards that must never be used
        self.observe = True   # PING every board (read-only) to show the real cluster

    def load(self):
        if os.path.exists(CLUSTER_FILE):
            with open(CLUSTER_FILE) as f:
                data = json.load(f)
            self.pool = set(data.get("pool", []))
            self.broken = set(data.get("broken", []))
            self.observe = bool(data.get("observe", settings.INITIAL_OBSERVE))
        else:
            self.observe = settings.INITIAL_OBSERVE
            self.pool = set(parse_fpga_spec(settings.INITIAL_POOL)) if settings.INITIAL_POOL.strip() else set()
            self.broken = set(parse_fpga_spec(settings.INITIAL_BROKEN)) if settings.INITIAL_BROKEN.strip() else set()

    def save(self):
        os.makedirs(settings.DATA_DIR, exist_ok=True)
        with open(CLUSTER_FILE, "w") as f:
            json.dump({"pool": sorted(self.pool), "broken": sorted(self.broken), "observe": self.observe}, f, indent=1)

    def usable(self, board_id):
        return board_id in self.pool and board_id not in self.broken

    def polled(self, board_id):
        """Pinged by the poller: the pool, or every board when observing."""
        return self.usable(board_id) or self.observe

    def to_dict(self):
        return {
            "pool": sorted(self.pool),
            "pool_spec": format_fpga_spec(self.pool),
            "broken": sorted(self.broken),
            "broken_spec": format_fpga_spec(self.broken),
            "observe": self.observe,
        }


SETTINGS = ClusterSettings()


class Board(object):
    def __init__(self, board_id):
        self.id = board_id
        self.ip = "%s%d" % (settings.SUBNET, board_id)
        self.jtag = JTAG_CABLES.get(board_id)
        self.jtag_connected = None  # its USB-JTAG cable is plugged into the head node
        self.online = None          # None = not polled yet
        self.missed = 0             # consecutive polls without PONG
        self.last_seen = None
        self.rtt_ms = None
        self.current_task = None    # task id while the board is computing
        self.tasks_done = 0
        self.tasks_failed = 0
        self.timeouts = 0           # consecutive tasks without a result
        self.quarantined = False    # answers PING but loses tasks: excluded until reset

    @property
    def in_pool(self):
        return self.id in SETTINGS.pool

    @property
    def broken(self):
        return self.id in SETTINGS.broken

    @property
    def status(self):
        if self.broken:
            return "broken"
        if self.current_task is not None:
            return "busy"
        if not self.in_pool:
            return "external"   # used by other projects, never touched
        if self.quarantined:
            return "quarantined"
        # Not polled yet counts as offline: a board is free only once it answered PING.
        return "free" if self.online else "offline"

    @property
    def available(self):
        return self.status == "free"

    def to_dict(self):
        group = config_of_board(self.id)
        task = STATE.tasks.get(self.current_task) if self.current_task is not None else None
        job = STATE.jobs.get(task["job_id"]) if task else None
        return {
            "id": self.id,
            "ip": self.ip,
            "jtag": self.jtag,
            "jtag_connected": self.jtag_connected,
            "status": self.status,
            "in_pool": self.in_pool,
            "broken": self.broken,
            "online": self.online,
            "last_seen": self.last_seen,
            "rtt_ms": self.rtt_ms,
            "current_task": self.current_task,
            "current_task_file": task["params_file"] if task else None,
            "current_job": job["name"] if job else None,
            "task_started_at": task["started_at"] if task else None,
            "group_id": group["id"] if group else None,
            "group_name": group["name"] if group else None,
            "system_type": group["system_type"] if group else None,
            "tasks_done": self.tasks_done,
            "tasks_failed": self.tasks_failed,
            "timeouts": self.timeouts,
        }


BOARDS = {i: Board(i) for i in range(1, settings.NUM_BOARDS + 1)}


def config_of_board(board_id):
    """The configuration (group) a board is assigned to, if any."""
    for config in STATE.configs.values():
        if board_id in config["fpgas"]:
            return config
    return None


def board_by_ip(ip):
    for board in BOARDS.values():
        if board.ip == ip:
            return board
    return None


def reset_board(board_id):
    """Bring a quarantined board back into service."""
    with LOCK:
        board = BOARDS[board_id]
        board.quarantined = False
        board.timeouts = 0
        STATE.log("FPGA %d released from quarantine" % board_id)
    POLLER.poll_now()
    return board.to_dict()


def set_observe(observe):
    with LOCK:
        SETTINGS.observe = bool(observe)
        SETTINGS.save()
        STATE.log("Observation of the whole cluster %s" % ("enabled (read-only PING)" if observe else
                                                            "disabled: only the Aquila pool is pinged"))
    POLLER.poll_now()
    return SETTINGS.to_dict()


def update_settings(pool=None, broken=None):
    """Change the Aquila pool / broken list. Raises ValueError if it would
    remove a board that is running an Aquila task or used by a configuration."""
    with LOCK:
        new_pool = set(parse_fpga_spec(pool)) if pool not in (None, "", []) else (set() if pool is not None else set(SETTINGS.pool))
        new_broken = set(parse_fpga_spec(broken)) if broken not in (None, "", []) else (set() if broken is not None else set(SETTINGS.broken))
        leaving = {i for i in SETTINGS.pool | set(BOARDS) if not (i in new_pool and i not in new_broken)}
        busy = sorted(i for i in leaving if BOARDS[i].current_task is not None)
        if busy:
            raise ValueError("FPGA(s) %s are running Aquila tasks; wait for them to finish" % format_fpga_spec(busy))
        used = {}
        for config in STATE.configs.values():
            clash = sorted(set(config["fpgas"]) & leaving)
            if clash:
                used[config["name"]] = format_fpga_spec(clash)
        if used:
            raise ValueError("Remove these FPGAs from their configurations first: " +
                             "; ".join("%s: %s" % kv for kv in used.items()))
        SETTINGS.pool, SETTINGS.broken = new_pool, new_broken
        SETTINGS.save()
        STATE.log("Aquila pool set to [%s], broken [%s]"
                  % (format_fpga_spec(new_pool) or "none", format_fpga_spec(new_broken) or "none"))
    POLLER.poll_now()
    return SETTINGS.to_dict()


def parse_fpga_spec(spec):
    """
    Parse a selection like "1-10, 15, 20-22" into a sorted list of board ids.
    Raises ValueError with a readable message on bad input.
    """
    if isinstance(spec, (list, tuple)):
        items = [str(x) for x in spec]
    else:
        items = str(spec).replace(";", ",").split(",")
    ids = set()
    for item in items:
        item = item.strip()
        if not item:
            continue
        if "-" in item:
            lo, _, hi = item.partition("-")
            try:
                lo, hi = int(lo), int(hi)
            except ValueError:
                raise ValueError("Invalid range '%s'" % item)
            if lo > hi:
                lo, hi = hi, lo
            ids.update(range(lo, hi + 1))
        else:
            try:
                ids.add(int(item))
            except ValueError:
                raise ValueError("Invalid FPGA id '%s'" % item)
    if not ids:
        raise ValueError("Select at least one FPGA")
    bad = sorted(i for i in ids if i not in BOARDS)
    if bad:
        raise ValueError("FPGA ids out of range 1-%d: %s" % (settings.NUM_BOARDS, bad))
    return sorted(ids)


def format_fpga_spec(ids):
    """[1,2,3,5,7,8] -> '1-3, 5, 7-8'"""
    ids = sorted(ids)
    parts, start, prev = [], None, None
    for i in ids:
        if start is None:
            start = prev = i
        elif i == prev + 1:
            prev = i
        else:
            parts.append(str(start) if start == prev else "%d-%d" % (start, prev))
            start = prev = i
    if start is not None:
        parts.append(str(start) if start == prev else "%d-%d" % (start, prev))
    return ", ".join(parts)


# ---------------------------------------------------------------------------
# Polling
# ---------------------------------------------------------------------------

def _ping_real(boards):
    """Send PING to every board from one socket, collect PONGs. -> {ip: rtt_ms}"""
    replies = {}
    sent_at = {}
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.bind(("0.0.0.0", 0))
        sock.settimeout(0.1)
        for board in boards:
            try:
                sent_at[board.ip] = time.time()
                sock.sendto(b"PING", (board.ip, settings.BOARD_UDP_PORT))
            except OSError as exc:
                log.debug("PING to %s failed: %s", board.ip, exc)
        deadline = time.time() + settings.PING_TIMEOUT
        while time.time() < deadline and len(replies) < len(sent_at):
            try:
                data, addr = sock.recvfrom(1024)
            except socket.timeout:
                continue
            except OSError:
                break
            if addr[0] in sent_at and data.strip().upper().startswith(b"PONG"):
                replies[addr[0]] = round((time.time() - sent_at[addr[0]]) * 1000, 2)
    finally:
        sock.close()
    return replies


def _ping_simulated(boards):
    return {
        b.ip: round(random.uniform(0.3, 2.5), 2)
        for b in boards
        if b.id not in settings.SIM_OFFLINE_BOARDS
    }


def jtag_cables_present():
    """Serials of the Digilent USB-JTAG cables plugged into the head node (read from sysfs, no JTAG access)."""
    if settings.SIMULATE:
        return {JTAG_CABLES[i] for i in JTAG_CABLES if i not in SETTINGS.broken}
    serials = set()
    try:
        entries = os.listdir(settings.USB_SYSFS)
    except OSError:
        return None
    for entry in entries:
        folder = os.path.join(settings.USB_SYSFS, entry)
        try:
            with open(os.path.join(folder, "serial")) as f:
                serials.add(f.read().strip())
        except (OSError, IOError):
            continue
    return serials


def _cable_connected(board, serials):
    if serials is None or not board.jtag:
        return None
    return any(s.startswith(board.jtag) for s in serials)


def poll_once():
    serials = jtag_cables_present()
    with LOCK:
        targets = [b for b in BOARDS.values() if SETTINGS.polled(b.id)]
        for b in BOARDS.values():
            b.jtag_connected = _cable_connected(b, serials)
            # forget liveness of boards no longer polled
            if not SETTINGS.polled(b.id) and b.current_task is None:
                b.online, b.missed, b.rtt_ms = None, 0, None
    if not targets:
        replies = {}
    else:
        replies = _ping_simulated(targets) if settings.SIMULATE else _ping_real(targets)
    t = now()
    with LOCK:
        for board in targets:
            in_pool = SETTINGS.usable(board.id)
            if board.ip in replies:
                if board.online is False and in_pool:
                    STATE.log("FPGA %d (%s) is back online" % (board.id, board.ip))
                board.online = True
                board.missed = 0
                board.last_seen = t
                board.rtt_ms = replies[board.ip]
            elif board.current_task is not None:
                # A board busy computing may not answer PING (the lwIP loop is
                # single-threaded); the task timeout handles a dead busy board.
                continue
            else:
                board.missed += 1
                if board.missed >= settings.OFFLINE_AFTER or board.online is None:
                    if board.online and in_pool:
                        STATE.log("FPGA %d (%s) stopped answering PING" % (board.id, board.ip), "warning")
                    board.online = False
                    board.rtt_ms = None
        POLLER.last_poll = t
        POLLER.last_alive = len(replies)


class Poller(object):
    def __init__(self):
        self.thread = None
        self.stop_event = threading.Event()
        self.wake_event = threading.Event()
        self.last_poll = None
        self.last_alive = 0

    def start(self):
        if self.thread and self.thread.is_alive():
            return
        self.stop_event.clear()
        self.thread = threading.Thread(target=self._run, name="aquila-poller", daemon=True)
        self.thread.start()

    def stop(self):
        self.stop_event.set()
        self.wake_event.set()

    def poll_now(self):
        self.wake_event.set()

    def _run(self):
        while not self.stop_event.is_set():
            try:
                poll_once()
            except Exception:  # never let the poller die
                log.exception("Device poll failed")
            self.wake_event.wait(settings.POLL_INTERVAL)
            self.wake_event.clear()


POLLER = Poller()


def boards_snapshot():
    with LOCK:
        return [b.to_dict() for b in BOARDS.values()]
