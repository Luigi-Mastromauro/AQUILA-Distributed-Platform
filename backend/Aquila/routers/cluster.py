"""Devices, cluster overview, pool settings and health."""
import os
from typing import Optional

from fastapi import APIRouter, Body, HTTPException

from .. import code, settings
from ..cluster import BOARDS, POLLER, SETTINGS, boards_snapshot, reset_board, set_observe, update_settings
from ..state import LOCK, STATE
from ..taskmanager import MANAGER

router = APIRouter(tags=["Cluster"])


@router.get("/health")
def health():
    return {
        "status": "ok",
        "mode": "simulated" if settings.SIMULATE else "hardware",
        "result_port": settings.RESULT_PORT,
        "result_listener": "open" if MANAGER.listener_open else "closed (opens while Aquila tasks run)",
        "listener_error": MANAGER.listener_error,
        "deploy_enabled": settings.ENABLE_DEPLOY,
        "poll_interval_s": settings.POLL_INTERVAL,
        "last_poll": POLLER.last_poll,
        "pool_size": len(SETTINGS.pool - SETTINGS.broken),
        "alive": POLLER.last_alive,
        "vivado_available": os.path.exists(settings.VIVADO),
        "vivado_template_available": code.template_available(),
        "vivado_display": settings.DISPLAY,
    }


@router.get("/devices")
def devices(pool_only: bool = False):
    boards = boards_snapshot()
    if pool_only:
        boards = [b for b in boards if b["in_pool"]]
    return boards


@router.post("/devices/{board_id}/reset")
def reset_device(board_id: int):
    if board_id not in BOARDS:
        raise HTTPException(status_code=404, detail="No such FPGA")
    return reset_board(board_id)


@router.get("/cluster")
def cluster():
    """Everything the Cluster dashboard needs in one call."""
    with LOCK:
        boards = boards_snapshot()
        counts = {}
        for b in boards:
            counts[b["status"]] = counts.get(b["status"], 0) + 1
        groups = []
        for config in sorted(STATE.configs.values(), key=lambda c: c["id"]):
            tasks = [t for t in STATE.tasks.values() if t["config_id"] == config["id"]]
            groups.append({
                "id": config["id"],
                "name": config["name"],
                "system_type": config["system_type"],
                "fpgas": config["fpgas"],
                "fpga_spec": config["fpga_spec"],
                "deploy_status": config.get("deploy_status"),
                "queued": sum(1 for t in tasks if t["status"] == "queued"),
                "running": sum(1 for t in tasks if t["status"] == "running"),
                "done": sum(1 for t in tasks if t["status"] == "done"),
                "failed": sum(1 for t in tasks if t["status"] == "failed"),
            })
        queue = []
        for position, tid in enumerate(STATE.queue[:50]):
            t = STATE.tasks[tid]
            queue.append({
                "position": position + 1,
                "id": tid,
                "params_file": t["params_file"],
                "job_id": t["job_id"],
                "job_name": STATE.jobs[t["job_id"]]["name"] if t["job_id"] in STATE.jobs else None,
                "config_id": t["config_id"],
            })
        return {
            "mode": "simulated" if settings.SIMULATE else "hardware",
            "settings": SETTINGS.to_dict(),
            "summary": {
                "total": len(boards),
                "pool": len(SETTINGS.pool - SETTINGS.broken),
                "free": counts.get("free", 0),
                "busy": counts.get("busy", 0),
                "offline": counts.get("offline", 0),
                "broken": counts.get("broken", 0),
                "quarantined": counts.get("quarantined", 0),
                "external": counts.get("external", 0),
                "queued_tasks": len(STATE.queue),
                # real state of the whole cluster (observation, read-only)
                "observe": SETTINGS.observe,
                "answering": sum(1 for b in boards if b["online"]),
                "silent": sum(1 for b in boards if b["online"] is False),
                "jtag_connected": sum(1 for b in boards if b["jtag_connected"]),
                "jtag_missing": sum(1 for b in boards if b["jtag_connected"] is False),
            },
            "boards": boards,
            "groups": groups,
            "queue": queue,
            "last_poll": POLLER.last_poll,
            "events": list(reversed(STATE.events[-30:])),
        }


@router.get("/cluster/settings")
def get_settings():
    with LOCK:
        return SETTINGS.to_dict()


@router.put("/cluster/settings")
def put_settings(pool: Optional[str] = Body(None, embed=True), broken: Optional[str] = Body(None, embed=True),
                 observe: Optional[bool] = Body(None, embed=True)):
    """pool / broken: selections like '1-12, 20'. Empty string clears; omitted keeps.
    observe: PING every board read-only to show the real cluster (tasks stay in the pool)."""
    try:
        if observe is not None:
            set_observe(observe)
        if pool is None and broken is None:
            with LOCK:
                return SETTINGS.to_dict()
        return update_settings(pool=pool, broken=broken)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.post("/cluster/poll")
def poll_now():
    POLLER.poll_now()
    return {"requested": True}


@router.get("/events")
def events(limit: int = 50):
    with LOCK:
        return list(reversed(STATE.events[-limit:]))
