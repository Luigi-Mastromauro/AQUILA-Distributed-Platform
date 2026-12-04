"""Jobs, tasks and results."""
from typing import List, Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import Response

from .. import settings, taskmanager
from ..state import LOCK, STATE

router = APIRouter(tags=["Jobs"])


@router.get("/jobs")
def list_jobs():
    with LOCK:
        jobs = sorted(STATE.jobs.values(), key=lambda j: j["id"], reverse=True)
        return [taskmanager.job_summary(j) for j in jobs]


@router.post("/jobs")
async def create_job(
    config_id: int = Form(...),
    name: Optional[str] = Form(None),
    files: List[UploadFile] = File(..., description="params *.txt files or a *.zip of them"),
):
    uploads = []
    total = 0
    for upload in files:
        content = await upload.read()
        total += len(content)
        if total > settings.MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="Upload too large")
        uploads.append((upload.filename or "params.txt", content))
    try:
        return taskmanager.create_job((name or "").strip(), config_id, uploads)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc).strip("'\""))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


def _job(job_id):
    if job_id not in STATE.jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    return STATE.jobs[job_id]


@router.get("/jobs/{job_id}")
def get_job(job_id: int):
    with LOCK:
        return taskmanager.job_summary(_job(job_id), include_tasks=True)


@router.post("/jobs/{job_id}/cancel")
def cancel_job(job_id: int):
    with LOCK:
        _job(job_id)
        return taskmanager.cancel_job(job_id)


@router.delete("/jobs/{job_id}")
def delete_job(job_id: int):
    with LOCK:
        _job(job_id)
        try:
            taskmanager.delete_job(job_id)
        except RuntimeError as exc:
            raise HTTPException(status_code=409, detail=str(exc))
        return {"deleted": job_id}


@router.get("/jobs/{job_id}/results.csv")
def job_results(job_id: int):
    with LOCK:
        job = _job(job_id)
        csv = taskmanager.results_csv(job_id)
        filename = "aquila_job_%d_results.csv" % job["id"]
    return Response(content=csv, media_type="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="%s"' % filename})


@router.get("/tasks")
def list_tasks(status: Optional[str] = None, job_id: Optional[int] = None, limit: int = 500):
    """Tasks filtered by status (comma separated). Queued tasks come in queue order."""
    wanted = set(status.split(",")) if status else None
    with LOCK:
        order = {tid: i for i, tid in enumerate(STATE.queue)}
        tasks = [t for t in STATE.tasks.values()
                 if (wanted is None or t["status"] in wanted) and (job_id is None or t["job_id"] == job_id)]
        tasks.sort(key=lambda t: (t["status"] != "running", order.get(t["id"], 10 ** 9), t["id"]))
        out = []
        for t in tasks[:limit]:
            item = taskmanager.public_task(t)
            item["job_name"] = STATE.jobs[t["job_id"]]["name"] if t["job_id"] in STATE.jobs else None
            item["queue_position"] = order[t["id"]] + 1 if t["id"] in order else None
            out.append(item)
        return out


@router.get("/results")
def list_results(limit: int = 100):
    """Most recent finished tasks."""
    with LOCK:
        done = [t for t in STATE.tasks.values() if t["status"] in ("done", "failed")]
        done.sort(key=lambda t: t["finished_at"] or 0, reverse=True)
        out = []
        for t in done[:limit]:
            item = taskmanager.public_task(t)
            item["job_name"] = STATE.jobs[t["job_id"]]["name"] if t["job_id"] in STATE.jobs else None
            out.append(item)
        return out
