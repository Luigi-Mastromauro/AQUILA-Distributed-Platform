# Aquila API

Submission & Assignment Hub of the AQUILA testbed: device polling, configurations
(groups of FPGAs), job/task queue, dispatch to the Zedboards and result
aggregation. The web GUI (`distributed_platform`) talks to this API.

## Run

```bash
./start_api.sh              # real boards (head node, 10.0.0.254)
./start_api.sh --simulate   # simulated boards: never touches the cluster
```

The API listens on port 8432; interactive docs at `http://<head-node>:8432/docs`.

## Shared cluster: what Aquila touches

The 40-board cluster is also used by other projects (FLAVIUM, …), with their own
firmware and protocols. Aquila is isolated from them:

| Resource | Aquila behaviour |
|---|---|
| Boards | Only the boards in the **Aquila pool** (Cluster page → *Aquila pool*, stored in `data/cluster.json`). The pool starts **empty** on real hardware, so a fresh install touches nothing. Boards outside the pool are never pinged, uploaded to or programmed. |
| Broken boards | Listed separately and never used (default `4,5`). |
| Head-node UDP port | Results arrive on **50101** (`AQUILA_RESULT_PORT`), not 50001 (FLAVIUM telemetry). The socket is opened only while Aquila tasks are running and closed when idle, without `SO_REUSEADDR`, so it can never take another program's datagrams. |
| JTAG / xsdb | Deployment (make + `configure.tcl`) is **disabled** unless `AQUILA_ENABLE_DEPLOY=1`, and even then limited to pool boards. |
| Files | Everything lives in `data/` (or `AQUILA_DATA_DIR`). No shared `monitor.txt`/`queue.txt`. |

Stop the API, or empty the pool, before using those boards for another project.

**Firmware note:** Aquila nodes must send results to the head node on the Aquila
port: in the configuration's `config_apps.h` set
`#define HEAD_UDP_SERVER_PORT 50101`. The API warns when an uploaded header uses
another port.

## Writing the code from the GUI

Every configuration has a **Code** page (`</>` on its card), so a user who has
not written anything yet can start from the platform:

| Domain | What runs where | What you edit |
|---|---|---|
| General / Edge | `compute.c` on the ARM CPU of each Zynq; standard FPGA logic (`template_top.bit`) | `compute.c`, `config_apps.h` (start from the templates, already set to result port 50101) |
| Reconfigurable | your FPGA logic (bitstream) **and** `compute.c`, which passes each task to it | the same C files plus the Verilog of a private copy of the cluster's Vivado project (`cluster_template`) |

For Reconfigurable configurations the bitstream can come from:

* **Generate bitstream**: Vivado in batch mode (synthesis → implementation → bitstream) with a live log; one build at a time on the head node;
* **Open in Vivado**: opens the configuration's project in the Vivado GUI on the head node's desktop (`AQUILA_DISPLAY`); run *Generate Bitstream* there, then **Import from Vivado**;
* **Upload .bit**: a bitstream built elsewhere (it must come from the same Zynq design, otherwise the board loses its network firmware).

Deploy then loads, on the configuration's FPGAs only, its bitstream on the FPGA fabric and
`compute.c` on the CPU. Editing code never touches the boards.

## How a job runs

1. `POST /configs` – name, computing domain, specific FPGAs (`"1-10, 15"`), optional `compute.c` / `config_apps.h`.
2. `POST /jobs` – params `*.txt` files or a `.zip`; one task per file, queued FIFO.
3. The dispatcher assigns each task to a free, online FPGA of the configuration (least-used first, in parallel):
   TFTP upload of `params.txt` → `COMP` on UDP 40001 → result received on UDP 50101.
4. No result within `AQUILA_TASK_TIMEOUT` → task retried on another board (up to `AQUILA_MAX_ATTEMPTS`);
   a board that loses `AQUILA_QUARANTINE_AFTER` tasks in a row is quarantined until reset.
5. Results are aggregated per job (counts, makespan, average task time, sum/min/max/mean of numeric results)
   and downloadable as CSV.

The device poller sends `PING` (answered `PONG` by `udp_server.c`) to every pool board every
`AQUILA_POLL_INTERVAL` seconds.

## Endpoints

| Method | Path | |
|---|---|---|
| GET | `/health` | mode, result listener state, last poll |
| GET | `/devices` | all boards with live status (`?pool_only=true`) |
| POST | `/devices/{id}/reset` | release a quarantined board |
| GET | `/cluster` | dashboard data: summary, boards, groups, queue, activity |
| GET/PUT | `/cluster/settings` | Aquila pool and broken boards |
| POST | `/cluster/poll` | poll now |
| GET/POST | `/configs` | list / create configurations |
| GET/PUT/DELETE | `/configs/{id}` | |
| POST | `/configs/{id}/deploy` | build + program over JTAG (if enabled) |
| GET/POST | `/jobs` | list / submit jobs |
| GET/DELETE | `/jobs/{id}` | job with per-task detail |
| POST | `/jobs/{id}/cancel` | drop queued tasks |
| GET | `/jobs/{id}/results.csv` | results download |
| GET | `/tasks?status=queued,running` | pending tasks in queue order |
| GET | `/results` | latest finished tasks |
| GET | `/templates/{compute.c,config_apps.h}` | standard sources |
| GET | `/configs/{id}/files` | sources of a configuration (CPU and, for Reconfigurable, Verilog) |
| GET/PUT/DELETE | `/configs/{id}/files/{name}` | read / save (`{"content": ...}`) / delete an own `.v` file |
| POST/DELETE | `/configs/{id}/bitstream` | upload / remove the configuration's `.bit` |
| POST | `/configs/{id}/vivado/build` · `/cancel` | batch bitstream build |
| POST | `/configs/{id}/vivado/open` · `/import` | open the project in Vivado / import its bitstream |
| POST | `/upload_scenario` | legacy endpoint, now goes through the pool and guarded deploy |

## Settings (environment variables)

| Variable | Default | |
|---|---|---|
| `AQUILA_SIMULATE` | off | simulated boards |
| `AQUILA_POOL` | empty (`1-24` when simulated) | initial pool, then edited from the GUI |
| `AQUILA_BROKEN` | `4,5` | initial broken boards |
| `AQUILA_RESULT_PORT` | `50101` | head-node port for results |
| `AQUILA_POLL_INTERVAL` | `5` s | |
| `AQUILA_TASK_TIMEOUT` | `30` s | |
| `AQUILA_MAX_ATTEMPTS` | `2` | |
| `AQUILA_QUARANTINE_AFTER` | `3` | |
| `AQUILA_ENABLE_DEPLOY` | off | allow JTAG programming |
| `AQUILA_BUILD_DIR` | this folder | where `make all` and `configure.tcl` run |
| `AQUILA_DATA_DIR` | `./data` | state, uploaded files |
| `AQUILA_SUBNET` | `10.0.0.` | board N is `SUBNET + N` |
| `AQUILA_VIVADO` | `/opt/Xilinx/Vivado/2018.3/bin/vivado` | |
| `AQUILA_VIVADO_TEMPLATE` | `/home/cluster/Documents/cluster_examples/cluster_template` | base project copied for each Reconfigurable configuration |
| `AQUILA_VIVADO_JOBS` | `2` | parallel jobs of a batch build (the head node is shared) |
| `AQUILA_DISPLAY` | `$DISPLAY` or `:0` | desktop where *Open in Vivado* shows Vivado |
| `AQUILA_HW_PLATFORM` | `sample_project.sdk/system_hw_platform_0` | inside `AQUILA_BUILD_DIR`; must exist to deploy |
