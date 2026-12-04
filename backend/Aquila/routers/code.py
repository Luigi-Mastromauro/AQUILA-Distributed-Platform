"""Code editor, bitstream and Vivado endpoints of a configuration. They never touch the boards."""
from fastapi import APIRouter, File, HTTPException, UploadFile
from pydantic import BaseModel

from .. import code, settings
from ..state import LOCK, STATE
from .configs import get_config

router = APIRouter(tags=["Code"])


class FileContent(BaseModel):
    content: str


def _config(config_id):
    config = STATE.configs.get(config_id)
    if config is None:
        raise HTTPException(status_code=404, detail="Configuration not found")
    return config


def _reconfigurable(config):
    if config["system_type"] != "hybrid":
        raise HTTPException(status_code=400, detail="Only Reconfigurable configurations have FPGA logic "
                                                    "(General and Edge run compute.c on the ARM CPU)")


def _call(fn, *args):
    try:
        return fn(*args)
    except code.CodeError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except code.Conflict as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="File %s not found" % exc)


@router.get("/templates/{name}")
def get_template(name: str):
    return {"name": name, "content": _call(code.template_text, name)}


@router.get("/configs/{config_id}/files")
def list_files(config_id: int):
    with LOCK:
        config = _config(config_id)
        return _call(code.list_files, config)


@router.get("/configs/{config_id}/files/{name}")
def read_file(config_id: int, name: str):
    with LOCK:
        _config(config_id)
        content, exists = _call(code.read_file, config_id, name)
        return {"name": name, "content": content, "exists": exists}


@router.put("/configs/{config_id}/files/{name}")
def write_file(config_id: int, name: str, body: FileContent):
    with LOCK:
        config = _config(config_id)
        if name.endswith(".v"):
            _reconfigurable(config)
        if config.get("deploy_status") == "deploying":
            raise HTTPException(status_code=409, detail="The configuration is being deployed")
        _call(code.write_file, config, name, body.content)
        STATE.save()
    return {"saved": name, "config": get_config(config_id)}


@router.delete("/configs/{config_id}/files/{name}")
def delete_file(config_id: int, name: str):
    with LOCK:
        _config(config_id)
        _call(code.delete_file, config_id, name)
    return {"deleted": name}


@router.post("/configs/{config_id}/bitstream")
async def upload_bitstream(config_id: int, file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".bit"):
        raise HTTPException(status_code=400, detail="Upload a Vivado bitstream (*.bit)")
    data = await file.read()
    if len(data) > settings.MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="%s is too large" % file.filename)
    with LOCK:
        config = _config(config_id)
        _reconfigurable(config)
        _call(code.upload_bitstream, config, file.filename, data)
        STATE.log("Bitstream %s uploaded for '%s'" % (file.filename, config["name"]))
        STATE.save()
    return get_config(config_id)


@router.delete("/configs/{config_id}/bitstream")
def remove_bitstream(config_id: int):
    with LOCK:
        config = _config(config_id)
        code.remove_bitstream(config)
        STATE.save()
    return get_config(config_id)


@router.post("/configs/{config_id}/vivado/workspace")
def create_workspace(config_id: int):
    with LOCK:
        _reconfigurable(_config(config_id))
    _call(code.create_workspace, config_id)
    return get_config(config_id)


@router.post("/configs/{config_id}/vivado/build")
def build_bitstream(config_id: int):
    with LOCK:
        _reconfigurable(_config(config_id))
    _call(code.start_build, config_id)
    return get_config(config_id)


@router.post("/configs/{config_id}/vivado/cancel")
def cancel_build(config_id: int):
    with LOCK:
        _config(config_id)
    _call(code.cancel_build, config_id)
    return get_config(config_id)


@router.post("/configs/{config_id}/vivado/open")
def open_vivado(config_id: int):
    with LOCK:
        config = _config(config_id)
        _reconfigurable(config)
    _call(code.open_gui, config_id)
    with LOCK:
        STATE.log("Vivado opened on the project of '%s' (display %s)" % (config["name"], settings.DISPLAY))
    return get_config(config_id)


@router.post("/configs/{config_id}/vivado/import")
def import_bitstream(config_id: int):
    with LOCK:
        config = _config(config_id)
        _reconfigurable(config)
        _call(code.import_bitstream, config)
        STATE.log("Bitstream imported from the Vivado project of '%s'" % config["name"])
        STATE.save()
    return get_config(config_id)
