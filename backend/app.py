import logging

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from Aquila import settings
from Aquila.cluster import POLLER, SETTINGS
from Aquila.routers import cluster, code, configs, jobs, scenario
from Aquila.state import LOCK, STATE
from Aquila.taskmanager import MANAGER

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")

app = FastAPI(title="Aquila API", description="Task submission, assignment and monitoring for the Aquila FPGA cluster")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(cluster.router)
app.include_router(configs.router)
app.include_router(code.router)
app.include_router(jobs.router)
app.include_router(scenario.router)


@app.on_event("startup")
def startup():
    with LOCK:
        STATE.load()
        SETTINGS.load()
        STATE.log("Aquila API started (%s mode, results on UDP %d)"
                  % ("simulated" if settings.SIMULATE else "hardware", settings.RESULT_PORT))
    POLLER.start()
    MANAGER.start()


@app.on_event("shutdown")
def shutdown():
    MANAGER.stop()
    POLLER.stop()
    with LOCK:
        STATE.save()


@app.get("/")
def root():
    return {"name": "Aquila API", "docs": "/docs", "health": "/health"}


if __name__ == "__main__":
    # no reload: the poller and task manager are background threads
    uvicorn.run("app:app", host="0.0.0.0", port=8432)
