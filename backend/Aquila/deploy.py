"""
Build the node firmware for a configuration and program its FPGAs over JTAG
(the old /upload_scenario flow: make all + configure.tcl per board).

Disabled unless AQUILA_ENABLE_DEPLOY=1, because it reprograms boards; and it
only ever programs boards that are in the Aquila pool, never the boards other
projects (FLAVIUM, ...) are using.
"""
import os
import shutil
import socket
import subprocess
import threading
import time

from . import settings
from .cluster import BOARDS, SETTINGS, format_fpga_spec
from .code import bitstream_path, busy_reason, check_header, config_dir  # noqa: F401 (re-exported)
from .state import LOCK, STATE, now

DEPLOY_LOCK = threading.Lock()   # one JTAG deployment at a time
LOG_TAIL = 4000


def _run(cmd, cwd, out):
    proc = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    text = proc.stdout.decode("utf-8", "replace")
    out.append("$ %s\n%s" % (" ".join(cmd), text))
    return proc.returncode, text


def _hw_server_up():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(1.0)
    try:
        return sock.connect_ex(("127.0.0.1", settings.HW_SERVER_PORT)) == 0
    finally:
        sock.close()


def _ensure_hw_server(out):
    """configure.tcl needs hw_server on 127.0.0.1:3121: start it (as a daemon) if it is not running."""
    if not settings.HW_SERVER or _hw_server_up():
        return
    out.append("$ %s -d   (hw_server was not running)" % settings.HW_SERVER)
    subprocess.Popen([settings.HW_SERVER, "-d", "-s", "tcp::%d" % settings.HW_SERVER_PORT],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
                     start_new_session=True)
    for _ in range(30):
        time.sleep(0.5)
        if _hw_server_up():
            # a fresh hw_server needs a few seconds to enumerate ~40 JTAG cables
            out.append("hw_server started; waiting %d s for it to find the boards" % settings.HW_SERVER_SETTLE_S)
            time.sleep(settings.HW_SERVER_SETTLE_S)
            return
    raise RuntimeError("hw_server did not start on port %d" % settings.HW_SERVER_PORT)


def start_deploy(config_id):
    if not settings.ENABLE_DEPLOY:
        raise PermissionError("Deployment is disabled on this server (set AQUILA_ENABLE_DEPLOY=1). "
                              "It reprograms the FPGAs over JTAG.")
    with LOCK:
        config = STATE.configs[config_id]
        outside = [i for i in config["fpgas"] if not SETTINGS.usable(i)]
        if outside:
            raise ValueError("FPGA(s) %s are not in the Aquila pool" % format_fpga_spec(outside))
        busy = [i for i in config["fpgas"] if BOARDS[i].current_task is not None]
        if busy:
            raise ValueError("FPGA(s) %s are running tasks" % format_fpga_spec(busy))
        if config.get("deploy_status") == "deploying":
            raise ValueError("A deployment of this configuration is already running")
        if config["system_type"] == "hybrid" and not os.path.exists(bitstream_path(config_id)):
            raise ValueError("Reconfigurable configuration without a bitstream: generate it from the "
                             "Code page (Vivado) or upload a .bit first")
        if busy_reason(config_id):
            raise ValueError("Cannot deploy now: %s" % busy_reason(config_id))
        if not DEPLOY_LOCK.acquire(False):
            raise ValueError("Another deployment is running; try again when it finishes")
        config["deploy_status"] = "deploying"
        config["deploy_log"] = ""
        STATE.log("Deploying '%s' to FPGA(s) %s" % (config["name"], config["fpga_spec"]))
        STATE.save()
    threading.Thread(target=_deploy, args=(config_id,), name="aquila-deploy", daemon=True).start()


def _deploy(config_id):
    out = []
    ok = False
    try:
        with LOCK:
            config = dict(STATE.configs[config_id])
        build = settings.BUILD_DIR
        src = os.path.join(build, "src")
        os.makedirs(src, exist_ok=True)
        shutil.copyfile(os.path.join(config_dir(config_id), "compute.c"), os.path.join(src, "compute.c"))
        shutil.copyfile(os.path.join(config_dir(config_id), "config_apps.h"), os.path.join(src, "config_apps.h"))

        code, _ = _run(["make", "all"], build, out)
        if code != 0:
            raise RuntimeError("make all failed (exit %d)" % code)

        # The FPGA logic: the standard bitstream, or for a Reconfigurable
        # configuration its own (same Zynq PS design, user logic in the PL).
        hw_platform = settings.HW_PLATFORM
        bitstream = settings.DEFAULT_BITSTREAM
        if config["system_type"] == "hybrid":
            hw_platform = os.path.join(config_dir(config_id), "hw")
            shutil.rmtree(hw_platform, ignore_errors=True)
            shutil.copytree(os.path.join(build, settings.HW_PLATFORM), hw_platform)
            shutil.copyfile(bitstream_path(config_id), os.path.join(hw_platform, "custom.bit"))
            bitstream = "custom.bit"
            out.append("Using the configuration's bitstream (%s)" % (config.get("bitstream") or {}).get("filename"))

        _ensure_hw_server(out)
        for board_id in config["fpgas"]:
            cmd = [settings.XSDB, "configure.tcl", str(board_id), hw_platform,
                   "sample_project.sdk/sample_project/Debug/sample_project.elf", bitstream, "image.mfs"]
            code, text = _run(cmd, build, out)
            if (code != 0 or "Error" in text) and "no targets found" in text:
                # hw_server may still be enumerating the cables: retry once
                out.append("FPGA %d not found by hw_server yet, retrying in 5 s" % board_id)
                time.sleep(5)
                code, text = _run(cmd, build, out)
            if code != 0 or "Error" in text:
                raise RuntimeError("xsdb failed on FPGA %d" % board_id)
            out.append("FPGA %d programmed" % board_id)
        ok = True
    except Exception as exc:
        out.append("ERROR: %s" % exc)
    finally:
        with LOCK:
            config = STATE.configs.get(config_id)
            if config is not None:
                config["deploy_status"] = "deployed" if ok else "failed"
                config["deployed_at"] = now() if ok else config.get("deployed_at")
                config["deploy_log"] = "\n".join(out)[-LOG_TAIL:]
                STATE.log("Deployment of '%s' %s" % (config["name"], "succeeded" if ok else "failed"),
                          "info" if ok else "error")
                STATE.save()
        DEPLOY_LOCK.release()
