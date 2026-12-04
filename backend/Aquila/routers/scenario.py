"""
Legacy endpoint kept for old clients: /upload_scenario?nodes=N.

It used to rewrite run_app.sh and reprogram boards 1..N unconditionally, which
on a cluster shared with other projects would overwrite their firmware. It now
creates a configuration on the first N free boards of the Aquila pool and goes
through the same guarded deployment as POST /configs/{id}/deploy.
"""
import time

from fastapi import APIRouter, File, HTTPException, UploadFile

from .. import settings
from ..cluster import SETTINGS, format_fpga_spec
from ..state import LOCK, STATE
from .configs import create_config, deploy_config

router = APIRouter(tags=["Scenario (legacy)"])


@router.post("/upload_scenario")
async def upload_scenario(
    nodes: int,
    compute_file: UploadFile = File(...),
    config_file: UploadFile = File(...),
):
    if not settings.ENABLE_DEPLOY:
        raise HTTPException(status_code=403, detail="Deployment is disabled on this server (AQUILA_ENABLE_DEPLOY=1). "
                                                    "Use POST /configs and POST /jobs instead.")
    with LOCK:
        taken = {i for c in STATE.configs.values() for i in c["fpgas"]}
        candidates = [i for i in sorted(SETTINGS.pool - SETTINGS.broken) if i not in taken]
    if nodes < 1 or nodes > len(candidates):
        raise HTTPException(status_code=400, detail="Only %d unassigned FPGA(s) in the Aquila pool" % len(candidates))
    config = await create_config(
        name="scenario-%d" % int(time.time()),
        system_type="pure",
        fpgas=format_fpga_spec(candidates[:nodes]),
        compute_file=compute_file,
        config_file=config_file,
    )
    return deploy_config(config["id"])
