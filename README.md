<h1 align="center">AQUILA Distributed Platform</h1>

<p align="center">
  <b>A flexible architecture guideline and reference implementation for building custom distributed-systems testbeds</b><br>
  Secure, Trusted, and Assured Microelectronics (STAM) Center · Arizona State University
</p>

<p align="center">
  <img src="docs/figures/12-real-cluster-dashboard.png" width="900" alt="AQUILA cluster dashboard on the real 40-board cluster">
</p>

AQUILA lets researchers and developers turn a set of heterogeneous boards into their own
distributed-systems testbed. It runs small-to-medium experiments on real hardware: a
real-hardware alternative to software-only simulators (NS-3, OMNeT++, CloudSim) that costs far
less than large shared testbeds (CloudLab, Chameleon).

The reference implementation runs on a cluster of **40 Digilent Zedboards** (Xilinx Zynq-7000:
dual-core ARM Cortex-A9 + FPGA fabric) coordinated by a head node. It supports three computing domains:

| Domain | Where the user code runs | What the user provides |
|---|---|---|
| **General computing** | ARM CPU of each board | `compute.c` |
| **Edge computing** | ARM CPU of each board, close to the data | `compute.c` |
| **Reconfigurable computing** | ARM CPU + FPGA fabric (custom bitstream) | `compute.c` + Verilog, built with Vivado (or a `.bit`) |

This repository contains **everything** used for the paper and for the platform: back-end API and
task manager, web GUI, board firmware, Vivado project, the use cases with their inputs and expected
results, the original scripts, the paper and its figures.

---

## Contents

1. [Architecture (paper)](#architecture)
2. [The platform: GUI](#the-platform-gui)
3. [Repository layout](#repository-layout)
4. [Requirements](#requirements)
5. [Install](#install)
6. [Run](#run)
7. [Use AQUILA: from code to results](#use-aquila-from-code-to-results)
8. [Use cases and results on the real cluster](#use-cases-and-results-on-the-real-cluster)
9. [Communication protocol](#communication-protocol)
10. [Tests](#tests)
11. [Sharing the cluster with other projects](#sharing-the-cluster-with-other-projects)
12. [Paper and citation](#paper-and-citation)
13. [Rights](#rights)

---

## Architecture

The full description is in the paper: [`docs/paper/AQUILA_IEEE_EUC.pdf`](docs/paper/AQUILA_IEEE_EUC.pdf).

<p align="center"><img src="docs/paper/figures/fig1-system-architecture.png" width="900"><br>
<i>Fig. 1 – System architecture of AQUILA.</i></p>

AQUILA has four main components:

* **Submission service** – the user picks the computing domain (general, reconfigurable, edge) and
  submits the tasks.
* **Assignment service** – monitors the Worker Nodes in real time, keeps the job queue and assigns
  each task to a free node (Fig. 4).
* **Task manager** – heart of the assignment service: reads node status, pops tasks from the queue,
  uploads the parameters (TFTP), triggers execution (UDP `COMP`), collects results, frees the node (Fig. 2).
* **Execution service** – the Worker Nodes (and optional anchor nodes) that run the task and send
  back the result (Fig. 3).

<table>
<tr>
<td width="50%" align="center"><img src="docs/paper/figures/fig2-task-manager-stages.png"><br><i>Fig. 2 – Stages of the work of the Task Manager.</i></td>
<td width="50%" align="center"><img src="docs/paper/figures/fig3-execution-service.png"><br><i>Fig. 3 – Execution Service.</i></td>
</tr>
</table>

<p align="center"><img src="docs/paper/figures/fig4-assignment-service.png" width="900"><br>
<i>Fig. 4 – Assignment Service: monitoring resources and job queue during assignment; upload, result
collection and queue update during execution.</i></p>

<table>
<tr>
<td width="50%" align="center"><img src="docs/paper/figures/fig5-physical-cluster.png" width="320"><br><i>Fig. 5 – Physical cluster of 40 Xilinx Zynq FPGAs (Zedboards) used for AQUILA.</i></td>
<td width="50%" align="center"><img src="docs/paper/figures/fig6-gui-configuration.png" width="320"><br><i>Fig. 6 – Configuration of a computing domain in the first AQUILA GUI (paper version).</i></td>
</tr>
</table>

Use case of the paper (general computing): distributed asynchronous polynomial regression with SGD,
scaled from 1 to 32 clients.

<table>
<tr>
<td width="40%" align="center"><img src="docs/paper/figures/fig7-distributed-polynomial-regression.png"><br><i>Fig. 7 – Stages of distributed polynomial regression.</i></td>
<td width="30%" align="center"><img src="docs/paper/figures/fig8-polynomial-regression-results.png"><br><i>Fig. 8 – Data points and learned polynomial.</i></td>
<td width="30%" align="center"><img src="docs/paper/figures/fig9-regression-scalability.png"><br><i>Fig. 9 – Execution time vs. number of clients.</i></td>
</tr>
</table>

---

## The platform: GUI

The GUI has three pages: **Configurations**, **Jobs** and **Cluster** (dark and light theme).

| | |
|---|---|
| <img src="docs/figures/10-real-cluster-configurations-deployed.png"> | <img src="docs/figures/11-real-cluster-jobs-results.png"> |
| **Configurations** (real cluster) – one configuration per domain, each on its own FPGAs, deployed from the GUI. | **Jobs** (real cluster) – jobs with progress and aggregates (Σ, mean), Device Status, Results, Pending Tasks queue. |
| <img src="docs/figures/01-new-configuration-fpga-picker.png"> | <img src="docs/figures/03-code-editor-compute-c.png"> |
| **New configuration** – choose the domain and pick exactly which FPGAs to use (by number/range or by clicking; busy, offline and broken boards are shown). | **Code editor** – write `compute.c` and `config_apps.h` from the GUI, starting from a template, for every domain. |
| <img src="docs/figures/04-verilog-editor-vivado-build-running.png"> | <img src="docs/figures/05-verilog-editor-bitstream-ready.png"> |
| **Reconfigurable domain** – edit the Verilog of the configuration's own Vivado project and generate the bitstream (Vivado batch build with live log), or open the project in the Vivado GUI. | **Bitstream ready** – the generated (or uploaded) `.bit` is loaded on the chosen FPGAs at deploy. |
| <img src="docs/figures/07-cluster-dashboard-simulation.png"> | <img src="docs/figures/09-light-theme-cluster.png"> |
| **Cluster** (simulation mode) – status of all 40 boards: Free / Busy / Offline / Broken / Other project, PING and JTAG state, groups, queue, activity. | **Light theme**. |

More screenshots are in [`docs/figures/`](docs/figures).

---

## Repository layout

```
AQUILA-Distributed-Platform/
├── aquila.sh                 start | stop | restart | status of API + GUI
├── backend/                  FastAPI back end (Python 3.6+): REST API, device poller, task manager,
│   │                         TFTP client, deploy (JTAG), code workspace, Vivado build
│   ├── app.py
│   ├── Aquila/               settings, cluster state, task manager, deploy, code, routers/, templates/
│   ├── tests/test_e2e.py     end-to-end tests (simulated cluster + fake boards, fake Vivado)
│   ├── README.md             API reference, endpoints and environment variables
│   └── src/ memfs/ makefile configure.tcl run_app.sh    original firmware tree and script
├── frontend/                 React 18 + Tailwind web GUI (Configurations, Jobs, Cluster)
│   └── serve_gui.py          static server for the production build (Python 3.6+)
├── firmware/                 Zedboard firmware build tree used by the platform (Xilinx SDK 2018.3)
│   ├── src/                  compute.c, config_apps.h, UDP/TFTP servers (lwIP), main
│   ├── sample_project.sdk/   SDK workspace: application, BSP, hardware platform (template_top.bit)
│   ├── memfs/                files of the on-board memory file system
│   ├── makefile              make all → image.mfs + sample_project.elf
│   └── configure.tcl         xsdb script: program FPGA N (bitstream + ELF + MFS) over JTAG
├── hardware/cluster_template Vivado 2018.3 project (Zynq-7020): template_top.v, fifo_loopback.v, block design
├── use_cases/                the three use cases run on the real cluster (code, inputs, expected results)
├── legacy_scripts/           original AQUILA scripts of the paper (task_manager*.py, run_app.sh, …)
└── docs/
    ├── paper/                AQUILA_IEEE_EUC.pdf and its figures
    └── figures/              GUI screenshots (simulation and real cluster)
```

---

## Requirements

**Head node** (tested on Ubuntu 18.04):

* Python ≥ 3.6 (back end and GUI server).
* Node.js 16 + npm (only to build the GUI).
* Xilinx **Vivado 2018.3** and **Xilinx SDK 2018.3** (`xsdb`, `hw_server`, ARM `arm-none-eabi` toolchain)
  for building the firmware, generating bitstreams and programming the boards.
* One Ethernet interface on the cluster network (`10.0.0.254/24`) and the USB-JTAG cables of the boards.

**Worker nodes**: Digilent Zedboards (Zynq XC7Z020-CLG484). Board *N* has IP `10.0.0.N` (DIP switches).

> No hardware? Run everything in **simulation mode** (below): the back end simulates the 40 boards.

---

## Install

```bash
git clone https://github.com/Luigi-Mastromauro/AQUILA-Distributed-Platform.git
cd AQUILA-Distributed-Platform

# back end
python3 -m venv backend/env
backend/env/bin/pip install -r backend/requirements.txt

# GUI (Node 16)
cd frontend
npm ci
npm run build          # REACT_APP_API_URL=http://host:8432 if the API is on another host
cd ..

# Xilinx tools on PATH (for the real cluster)
source /opt/Xilinx/SDK/2018.3/settings64.sh
```

---

## Run

### Simulation (no hardware)

```bash
AQUILA_SIMULATE=1 ./aquila.sh start
```

Open **http://127.0.0.1:3000**. The simulated cluster has 40 boards; state is kept in
`backend/data-sim/`, never mixed with the real one.

### Real cluster

```bash
./aquila.sh start      # API :8432 + GUI :3000 (uses backend/env if present)
./aquila.sh status
./aquila.sh stop
```

* Both servers listen on `127.0.0.1` only (there is no login): `AQUILA_HOST=0.0.0.0 ./aquila.sh start`
  to open them to the network.
* Logs: `logs/api.log`, `logs/gui.log`. State: `backend/data/`.
* The firmware is built in `firmware/`; each Reconfigurable configuration gets a private copy of
  `hardware/cluster_template`.
* All settings are environment variables (`AQUILA_*`), listed in [`backend/README.md`](backend/README.md).

Development mode for the GUI: `cd frontend && npm start` (port 3000, API on :8432).

---

## Use AQUILA: from code to results

1. **Cluster → Aquila pool**: choose which boards AQUILA may use (e.g. `1-3, 6-12`) and mark
   broken ones (e.g. `4-5`). Boards outside the pool are only observed (PING) and never receive tasks.
2. **Configurations → Add Configuration**: name, domain, the FPGAs (pick them one by one, by range,
   or *Select all free*), and optionally `compute.c` / `config_apps.h` (otherwise the template is used).
3. **Code** (`</>`): write or edit `compute.c`. For **Reconfigurable**: edit the Verilog, then
   **Generate bitstream** (Vivado batch), or **Open in Vivado** and **Import from Vivado**, or **Upload .bit**.
4. **Deploy** (upload icon): AQUILA builds the firmware and programs every chosen FPGA over JTAG
   (bitstream + ELF + parameter file system), about 30–40 s per board. The boards then turn **Free**.
5. **Jobs → New Job**: choose the configuration and upload the parameter files (`.txt`, or a `.zip`).
   Every file is one task. The task manager sends each task to a free FPGA of the configuration
   (TFTP `params.txt` + UDP `COMP`), marks it **Busy**, collects the UDP result and frees it.
6. Results: per task (FPGA, result, duration) and per job (Σ, min, max, mean, makespan), with CSV download.

### What `compute.c` must do

The board firmware calls `void compute(char *buffer, uint16_t buffer_len)` when it receives `COMP`.
It reads `params.txt` from the on-board file system, computes, and sends the result to the head node:

```c
udp_send_message(result, HEAD_UDP_SERVER_IP, HEAD_UDP_SERVER_PORT);   // 10.0.0.254 : 50101
```

Templates: [`backend/Aquila/templates/`](backend/Aquila/templates).

---

## Use cases and results on the real cluster

Run on the real Zedboard cluster with AQUILA pool `1-3, 6-12` (FPGAs 4 and 5 are broken), one
configuration per domain. Code, inputs and expected results are in [`use_cases/`](use_cases).

| Configuration | Domain | FPGAs | Task | Tasks | Result | Expected |
|---|---|---|---|---|---|---|
| Matrix-General | General | 1–3 | product of two integers | 30 | 30/30 done, Σ = **8,941,046** | 8,941,046 ✔ |
| Sensor-Edge | Edge | 6–8 | mean of 60 sensor readings, aggregated on the board | 24 | 24/24 done, all equal to the expected means | ✔ |
| Primes-Reconfigurable | Reconfigurable | 9–12 | number of primes in a range (custom bitstream built with Vivado by AQUILA) | 20 | 20/20 done, Σ = **148,933** = π(2,000,000) | ✔ |

The Reconfigurable job (20 ranges of 100,000 numbers) took 2.98 s over 4 FPGAs (≈0.54 s per task).

---

## Communication protocol

| Channel | Port | Purpose |
|---|---|---|
| UDP server on each board | 40001 | `PING` → `PONG`; `COMP` → `OK`, then run `compute()` |
| TFTP server on each board | 69 | upload of `params.txt` |
| UDP on the head node | 50101 | results from the boards (AQUILA) |
| TCP / HTTP on each board | 40000 / 80 | optional servers described in the paper |

---

## Tests

```bash
cd backend && env/bin/python tests/test_e2e.py     # 85 checks: simulated cluster, fake boards over
                                                    # real UDP/TFTP, observation, code editor, fake Vivado/xsdb
cd frontend && CI=true npm test                     # GUI unit tests
```

The tests never touch the real cluster.

---

## Sharing the cluster with other projects

The cluster can be shared with other projects. AQUILA only sends tasks to, and only programs, the
boards of its **pool**; the other boards are shown as *Other project* and are only pinged (read-only;
this can be switched off). AQUILA receives results on its own UDP port (50101) and builds its firmware
in its own directory.

---

## Paper and citation

**AQUILA: A Flexible Architecture Guideline for Building Custom Distributed Systems Testbeds**
Luigi Mastromauro, Edwin Kayang, Mishel Jyothis Paul, Eric Jahns, Muslum Ozgur Ozmen, Michel Kinsy
Secure, Trusted, and Assured Microelectronics (STAM) Center, Arizona State University
IEEE International Conference on Embedded and Ubiquitous Computing (EUC)

PDF: [`docs/paper/AQUILA_IEEE_EUC.pdf`](docs/paper/AQUILA_IEEE_EUC.pdf)

```bibtex
@inproceedings{mastromauro_aquila,
  title     = {{AQUILA}: A Flexible Architecture Guideline for Building Custom Distributed Systems Testbeds},
  author    = {Mastromauro, Luigi and Kayang, Edwin and Paul, Mishel Jyothis and Jahns, Eric and
               Ozmen, Muslum Ozgur and Kinsy, Michel},
  booktitle = {IEEE International Conference on Embedded and Ubiquitous Computing (EUC)}
}
```

---

## Rights

© Secure, Trusted, and Assured Microelectronics (**STAM**) **Center**, School of Computing and
Augmented Intelligence, **Arizona State University**,
699 S Mill Ave (BYENG), Suite 395, Tempe, AZ 85281, USA. **All rights reserved.**

AQUILA was developed at the STAM Center, which made the project possible. See [`LICENSE`](LICENSE);
third-party components (Xilinx/AMD IP and libraries, npm and Python packages) keep their own licenses.
