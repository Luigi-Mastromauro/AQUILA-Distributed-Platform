"""
Runtime settings for the Aquila API.

Every value can be overridden with an environment variable so the same code
runs on the head node (real Zedboards) and on a laptop (simulated cluster).
Written for Python 3.6 (the head node runs Ubuntu 18.04).
"""
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _bool(name, default=False):
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


def _int_list(name, default):
    raw = os.getenv(name, default)
    return sorted({int(x) for x in raw.replace(" ", "").split(",") if x})


# --- Cluster layout -------------------------------------------------------
NUM_BOARDS = int(os.getenv("AQUILA_NUM_BOARDS", "40"))
SUBNET = os.getenv("AQUILA_SUBNET", "10.0.0.")          # board N -> SUBNET + N
HEAD_IP = os.getenv("AQUILA_HEAD_IP", "10.0.0.254")
# The cluster is shared with other projects (FLAVIUM, ...). Aquila only ever
# talks to the boards in its POOL; everything else is invisible to it.
# These are the initial values: the live values are kept in
# DATA_DIR/cluster.json and edited from the GUI (Cluster page).
#   AQUILA_POOL     boards reserved for Aquila (default: none on real hardware)
#   AQUILA_BROKEN   boards that are broken and must never be used
# (4 and 5 have always been skipped in run_app.sh).
INITIAL_POOL = os.getenv("AQUILA_POOL", "")
INITIAL_BROKEN = os.getenv("AQUILA_BROKEN", "4,5")
# Observe every board read-only (PING, answered PONG by both Aquila and FLAVIUM
# firmware; JTAG cable presence from sysfs) so the GUI shows the real cluster.
# Tasks and programming stay limited to the pool. Editable from the GUI.
INITIAL_OBSERVE = _bool("AQUILA_OBSERVE", True)
USB_SYSFS = os.getenv("AQUILA_USB_SYSFS", "/sys/bus/usb/devices")

# --- Protocol (must match config_apps.h on the boards) ----------------------
BOARD_UDP_PORT = int(os.getenv("AQUILA_BOARD_UDP_PORT", "40001"))
# Port on the head node where Aquila boards send results. NOT 50001: that one
# is used by FLAVIUM's telemetry listener. Aquila firmware must be built with
# HEAD_UDP_SERVER_PORT set to this value in config_apps.h.
RESULT_PORT = int(os.getenv("AQUILA_RESULT_PORT", "50101"))
# Close the result socket after this many idle seconds so the port is held
# only while Aquila tasks are running.
RESULT_SOCKET_IDLE_S = float(os.getenv("AQUILA_RESULT_IDLE_S", "15"))
TFTP_PORT = int(os.getenv("AQUILA_TFTP_PORT", "69"))
REMOTE_PARAMS_NAME = os.getenv("AQUILA_REMOTE_PARAMS", "params.txt")

# --- Device polling ---------------------------------------------------------
POLL_INTERVAL = float(os.getenv("AQUILA_POLL_INTERVAL", "5"))      # seconds
PING_TIMEOUT = float(os.getenv("AQUILA_PING_TIMEOUT", "1.0"))      # seconds
OFFLINE_AFTER = int(os.getenv("AQUILA_OFFLINE_AFTER", "2"))        # missed polls

# --- Task manager -----------------------------------------------------------
TASK_TIMEOUT = float(os.getenv("AQUILA_TASK_TIMEOUT", "30"))       # seconds
MAX_ATTEMPTS = int(os.getenv("AQUILA_MAX_ATTEMPTS", "2"))
# A board that times out this many tasks in a row is quarantined.
QUARANTINE_AFTER = int(os.getenv("AQUILA_QUARANTINE_AFTER", "3"))
DISPATCH_INTERVAL = float(os.getenv("AQUILA_DISPATCH_INTERVAL", "0.2"))

# --- Simulation -------------------------------------------------------------
SIMULATE = _bool("AQUILA_SIMULATE")
if SIMULATE and not INITIAL_POOL:
    INITIAL_POOL = "1-24"
SIM_OFFLINE_BOARDS = _int_list("AQUILA_SIM_OFFLINE", "13")
SIM_MIN_TASK_S = float(os.getenv("AQUILA_SIM_MIN_TASK_S", "0.5"))
SIM_MAX_TASK_S = float(os.getenv("AQUILA_SIM_MAX_TASK_S", "3.0"))

# --- Bitstream / firmware deployment (make all + xsdb) -----------------------
# Off by default: deploying reprograms the boards over JTAG.
ENABLE_DEPLOY = _bool("AQUILA_ENABLE_DEPLOY")
BUILD_DIR = os.getenv("AQUILA_BUILD_DIR", BASE_DIR)
XSDB = os.getenv("AQUILA_XSDB", "/opt/Xilinx/Vivado/2018.3/bin/xsdb")
# configure.tcl connects to hw_server on 127.0.0.1:3121; Deploy starts it if it
# is not running (empty AQUILA_HW_SERVER = never start it).
HW_SERVER = os.getenv("AQUILA_HW_SERVER", "/opt/Xilinx/Vivado/2018.3/bin/hw_server")
HW_SERVER_PORT = int(os.getenv("AQUILA_HW_SERVER_PORT", "3121"))
HW_SERVER_SETTLE_S = float(os.getenv("AQUILA_HW_SERVER_SETTLE_S", "15"))

# Hardware platform (ps7_init.tcl, system.hdf, template_top.bit) used by
# configure.tcl, relative to BUILD_DIR.
HW_PLATFORM = os.getenv("AQUILA_HW_PLATFORM", "sample_project.sdk/system_hw_platform_0")
DEFAULT_BITSTREAM = os.getenv("AQUILA_DEFAULT_BITSTREAM", "template_top.bit")

# --- Code workspace (GUI editor, Vivado) --------------------------------------
# None of this touches the boards; they are programmed only by Deploy.
TEMPLATES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates")
VIVADO = os.getenv("AQUILA_VIVADO", "/opt/Xilinx/Vivado/2018.3/bin/vivado")
# Base Vivado project copied for every Reconfigurable configuration: the
# cluster's Zynq design (PS with Ethernet + fifo_loopback.v user logic).
VIVADO_TEMPLATE = os.getenv("AQUILA_VIVADO_TEMPLATE",
                            "/home/cluster/Documents/cluster_examples/cluster_template")
VIVADO_JOBS = int(os.getenv("AQUILA_VIVADO_JOBS", "2"))           # the head node is shared
VIVADO_BUILD_TIMEOUT = float(os.getenv("AQUILA_VIVADO_TIMEOUT", str(3 * 3600)))
# Desktop where "Open in Vivado" shows the Vivado window (the head node's screen).
DISPLAY = os.getenv("AQUILA_DISPLAY", os.getenv("DISPLAY", ":0"))
XAUTHORITY = os.getenv("AQUILA_XAUTHORITY", os.getenv("XAUTHORITY", "/run/user/%d/gdm/Xauthority" % os.getuid()))
MAX_SOURCE_BYTES = int(os.getenv("AQUILA_MAX_SOURCE_BYTES", str(1024 * 1024)))

# --- Storage ----------------------------------------------------------------
# Simulation keeps its own state so its pool (1-24) can never leak into a
# real-hardware run.
DATA_DIR = os.getenv("AQUILA_DATA_DIR", os.path.join(BASE_DIR, "data-sim" if SIMULATE else "data"))
MAX_UPLOAD_BYTES = int(os.getenv("AQUILA_MAX_UPLOAD_BYTES", str(20 * 1024 * 1024)))
