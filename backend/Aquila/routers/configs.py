"""Configurations: a named group of FPGAs of the Aquila pool + its firmware files."""
import os
import shutil
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from .. import code, deploy, settings
from ..cluster import BOARDS, SETTINGS, format_fpga_spec, parse_fpga_spec
from ..state import LOCK, STATE, now

router = APIRouter(tags=["Configurations"])

SYSTEM_TYPES = ("pure", "hybrid", "edge")


def _public(config):
    with LOCK:
        fpgas = config["fpgas"]
        tasks = [t for t in STATE.tasks.values() if t["config_id"] == config["id"]]
        return dict(
            config,
            devices=len(fpgas),
            online=sum(1 for i in fpgas if BOARDS[i].status in ("free", "busy")),
            busy=sum(1 for i in fpgas if BOARDS[i].status == "busy"),
            queued=sum(1 for t in tasks if t["status"] == "queued"),
            running=sum(1 for t in tasks if t["status"] == "running"),
            sources=config.get("sources") or {},
            bitstream=config.get("bitstream"),
            vivado=code.vivado_info(config) if config["system_type"] == "hybrid" else None,
        )


def _validate_fpgas(spec, config_id=None):
    try:
        fpgas = parse_fpga_spec(spec)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    broken = [i for i in fpgas if i in SETTINGS.broken]
    if broken:
        raise HTTPException(status_code=400, detail="FPGA(s) %s are marked as broken" % format_fpga_spec(broken))
    outside = [i for i in fpgas if i not in SETTINGS.pool]
    if outside:
        raise HTTPException(status_code=400, detail=(
            "FPGA(s) %s are not in the Aquila pool (they may be in use by other projects). "
            "Add them to the pool from the Cluster page first." % format_fpga_spec(outside)))
    for other in STATE.configs.values():
        if other["id"] == config_id:
            continue
        clash = sorted(set(fpgas) & set(other["fpgas"]))
        if clash:
            raise HTTPException(status_code=409, detail="FPGA(s) %s already belong to configuration '%s'"
                                % (format_fpga_spec(clash), other["name"]))
    return fpgas


async def _read_upload(upload, suffix):
    if upload is None or not upload.filename:
        return None
    if not upload.filename.lower().endswith(suffix):
        raise HTTPException(status_code=400, detail="%s must be a *%s file" % (upload.filename, suffix))
    content = await upload.read()
    if len(content) > settings.MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="%s is too large" % upload.filename)
    return content


@router.get("/configs")
def list_configs():
    with LOCK:
        return [_public(c) for c in sorted(STATE.configs.values(), key=lambda c: c["id"])]


@router.get("/configs/{config_id}")
def get_config(config_id: int):
    with LOCK:
        if config_id not in STATE.configs:
            raise HTTPException(status_code=404, detail="Configuration not found")
        return _public(STATE.configs[config_id])


@router.post("/configs")
async def create_config(
    name: str = Form(...),
    system_type: str = Form(...),
    fpgas: str = Form(..., description="Selection such as '1-10, 15, 20-22'"),
    compute_file: Optional[UploadFile] = File(None),
    config_file: Optional[UploadFile] = File(None),
):
    name = name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="Name is required")
    if system_type not in SYSTEM_TYPES:
        raise HTTPException(status_code=400, detail="system_type must be one of %s" % ", ".join(SYSTEM_TYPES))
    compute = await _read_upload(compute_file, ".c")
    header = await _read_upload(config_file, ".h")

    with LOCK:
        if any(c["name"].lower() == name.lower() for c in STATE.configs.values()):
            raise HTTPException(status_code=409, detail="A configuration named '%s' already exists" % name)
        ids = _validate_fpgas(fpgas)
        config_id = STATE.next_id("config")
        # Uploaded files, or the standard templates to edit from the GUI.
        sources = code.init_sources(config_id, compute, header)
        config = {
            "id": config_id,
            "name": name,
            "system_type": system_type,
            "fpgas": ids,
            "fpga_spec": format_fpga_spec(ids),
            "compute_file": compute_file.filename if compute is not None else "compute.c",
            "config_file": config_file.filename if header is not None else "config_apps.h",
            "sources": sources,
            "bitstream": None,
            "created_at": now(),
            "deploy_status": "not_deployed",
            "deployed_at": None,
            "deploy_log": "",
            "warnings": code.compute_warnings(config_id),
        }
        STATE.configs[config_id] = config
        STATE.log("Configuration '%s' created on FPGA(s) %s" % (name, config["fpga_spec"]))
        STATE.save()
    if system_type == "hybrid":
        # Private copy of the Vivado project for the FPGA logic (~100 MB, outside the lock).
        try:
            code.create_workspace(config_id)
        except Exception as exc:
            with LOCK:
                config["warnings"] = config["warnings"] + ["Vivado project not created: %s" % exc]
                STATE.save()
    with LOCK:
        return _public(config)


@router.put("/configs/{config_id}")
def update_config(config_id: int, name: Optional[str] = Form(None), fpgas: Optional[str] = Form(None)):
    with LOCK:
        config = STATE.configs.get(config_id)
        if config is None:
            raise HTTPException(status_code=404, detail="Configuration not found")
        if fpgas is not None:
            ids = _validate_fpgas(fpgas, config_id)
            removed = set(config["fpgas"]) - set(ids)
            busy = sorted(i for i in removed if BOARDS[i].current_task is not None)
            if busy:
                raise HTTPException(status_code=409, detail="FPGA(s) %s are running tasks" % format_fpga_spec(busy))
            config["fpgas"] = ids
            config["fpga_spec"] = format_fpga_spec(ids)
        if name is not None and name.strip():
            config["name"] = name.strip()
        STATE.save()
        return _public(config)


@router.delete("/configs/{config_id}")
def delete_config(config_id: int):
    with LOCK:
        config = STATE.configs.get(config_id)
        if config is None:
            raise HTTPException(status_code=404, detail="Configuration not found")
        active = [t for t in STATE.tasks.values()
                  if t["config_id"] == config_id and t["status"] in ("queued", "running")]
        if active:
            raise HTTPException(status_code=409, detail="Configuration has %d queued/running task(s)" % len(active))
        if config.get("deploy_status") == "deploying":
            raise HTTPException(status_code=409, detail="Configuration is being deployed")
        reason = code.busy_reason(config_id)
        if reason:
            raise HTTPException(status_code=409, detail="Cannot delete '%s' now: %s" % (config["name"], reason))
        del STATE.configs[config_id]
        shutil.rmtree(code.config_dir(config_id), ignore_errors=True)
        STATE.log("Configuration '%s' deleted; FPGA(s) %s released" % (config["name"], config["fpga_spec"]))
        STATE.save()
        return {"deleted": config_id}


@router.post("/configs/{config_id}/deploy")
def deploy_config(config_id: int):
    if not settings.ENABLE_DEPLOY:
        raise HTTPException(status_code=403, detail="Deployment is disabled on this server (set AQUILA_ENABLE_DEPLOY=1). "
                                                    "It reprograms the FPGAs over JTAG.")
    with LOCK:
        config = STATE.configs.get(config_id)
        if config is None:
            raise HTTPException(status_code=404, detail="Configuration not found")
        folder = code.config_dir(config_id)
        if not (os.path.exists(os.path.join(folder, "compute.c")) and os.path.exists(os.path.join(folder, "config_apps.h"))):
            raise HTTPException(status_code=400, detail="Upload both the compute (*.c) and configuration (*.h) files first")
    try:
        deploy.start_deploy(config_id)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    return get_config(config_id)
