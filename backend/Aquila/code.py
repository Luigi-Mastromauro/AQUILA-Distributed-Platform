"""
Code workspace of a configuration, edited from the GUI:

* firmware sources for the ARM CPU (compute.c, config_apps.h), for every
  computing domain; a new configuration starts from the standard templates;
* for Reconfigurable configurations, the FPGA logic: a private copy of the
  cluster's Vivado project (Verilog sources editable from the GUI), a batch
  bitstream build, "open in Vivado" on the head node's desktop, and the custom
  bitstream that Deploy loads instead of the standard one.

Nothing here touches the boards: they are programmed only by Deploy.
"""
import glob
import os
import re
import shutil
import signal
import subprocess
import threading
import time

from . import settings
from .state import LOCK, STATE, now

C_SOURCES = ("compute.c", "config_apps.h")
VERILOG_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,63}\.v$")
# Part of the base design: editable, never deleted.
BASE_VERILOG = ("template_top.v", "fifo_loopback.v")
BITSTREAM_NAME = "custom.bit"
# Every Xilinx .bit file starts with this header.
BIT_MAGIC = bytes([0x00, 0x09, 0x0F, 0xF0, 0x0F, 0xF0, 0x0F, 0xF0, 0x0F, 0xF0, 0x00, 0x00, 0x01, 0x61])
# Generated content that is not copied from the template project.
_GENERATED = (".runs", ".cache", ".sim", ".hw", ".ip_user_files", ".sdk", ".tmp", ".Xil")
LOG_TAIL = 6000

BUILD_LOCK = threading.Lock()      # one Vivado build at a time on the shared head node
_BUILDS = {}                       # config_id -> Popen of the running batch build
_GUIS = {}                         # config_id -> Popen of the Vivado GUI


class CodeError(Exception):
    """Invalid request (HTTP 400)."""


class Conflict(Exception):
    """Not possible in the current state (HTTP 409)."""


def config_dir(config_id):
    return os.path.join(settings.DATA_DIR, "configs", str(config_id))


# --- templates and C sources -------------------------------------------------

def template_text(name):
    if name not in C_SOURCES:
        raise CodeError("No template named %s" % name)
    with open(os.path.join(settings.TEMPLATES_DIR, name), "r") as f:
        return f.read()


def check_compute(text):
    warnings = []
    if not re.search(r"\bcompute\s*\(", text):
        warnings.append("compute.c must define compute(char *buffer, uint16_t buffer_len): the UDP server calls it on COMP")
    if "udp_send_message" not in text:
        warnings.append("compute.c never calls udp_send_message(): Aquila would wait for the result until the task times out")
    return warnings


def check_header(text):
    """Warn when config_apps.h would send results somewhere Aquila is not listening."""
    if isinstance(text, bytes):
        text = text.decode("utf-8", "replace")
    warnings = []
    match = re.search(r"#define\s+HEAD_UDP_SERVER_PORT\s+(\d+)", text)
    if match and int(match.group(1)) != settings.RESULT_PORT:
        warnings.append(
            "config file sends results to UDP %s but Aquila listens on %d; set "
            "HEAD_UDP_SERVER_PORT to %d (50001 is used by FLAVIUM telemetry)"
            % (match.group(1), settings.RESULT_PORT, settings.RESULT_PORT))
    match = re.search(r"#define\s+UDP_SERVER_PORT\s+(\d+)", text)
    if match and int(match.group(1)) != settings.BOARD_UDP_PORT:
        warnings.append("config file sets UDP_SERVER_PORT %s but Aquila sends PING/COMP to %d"
                        % (match.group(1), settings.BOARD_UDP_PORT))
    return warnings


def compute_warnings(config_id):
    folder = config_dir(config_id)
    warnings = []
    for name, check in (("compute.c", check_compute), ("config_apps.h", check_header)):
        path = os.path.join(folder, name)
        if os.path.exists(path):
            with open(path, "r", errors="replace") as f:
                warnings.extend(check(f.read()))
    return warnings


def init_sources(config_id, compute=None, header=None):
    """Write the uploaded sources, or the templates when nothing was uploaded."""
    folder = config_dir(config_id)
    os.makedirs(folder, exist_ok=True)
    sources = {}
    for name, content in (("compute.c", compute), ("config_apps.h", header)):
        with open(os.path.join(folder, name), "wb") as f:
            f.write(content if content is not None else template_text(name).encode("utf-8"))
        sources[name] = "uploaded" if content is not None else "template"
    return sources


# --- Vivado workspace ----------------------------------------------------------

def workspace_dir(config_id):
    return os.path.join(config_dir(config_id), "vivado")


def _project_file(folder):
    found = sorted(glob.glob(os.path.join(folder, "*.xpr")))
    return found[0] if found else None


def verilog_dir(config_id):
    xpr = _project_file(workspace_dir(config_id))
    if xpr is None:
        return None
    name = os.path.splitext(os.path.basename(xpr))[0]
    return os.path.join(workspace_dir(config_id), name + ".srcs", "sources_1", "new")


def has_workspace(config_id):
    return verilog_dir(config_id) is not None


def template_available():
    return _project_file(settings.VIVADO_TEMPLATE) is not None


def _ignore_generated(_folder, names):
    return [n for n in names
            if n.endswith(_GENERATED) or n.endswith((".jou", ".log")) or n.startswith(".")]


def create_workspace(config_id):
    """Private copy of the base Vivado project (sources only, ~100 MB)."""
    if has_workspace(config_id):
        return
    if not template_available():
        raise Conflict("Vivado template project not found in %s (AQUILA_VIVADO_TEMPLATE)" % settings.VIVADO_TEMPLATE)
    target = workspace_dir(config_id)
    partial = target + ".partial"
    shutil.rmtree(partial, ignore_errors=True)
    shutil.copytree(settings.VIVADO_TEMPLATE, partial, ignore=_ignore_generated)
    shutil.rmtree(target, ignore_errors=True)
    os.rename(partial, target)


# --- files shown in the editor ----------------------------------------------------

def _file_path(config_id, name):
    if name in C_SOURCES:
        return os.path.join(config_dir(config_id), name)
    if VERILOG_NAME.match(name):
        folder = verilog_dir(config_id)
        if folder is None:
            raise Conflict("This configuration has no Vivado project")
        return os.path.join(folder, name)
    raise CodeError("Invalid file name %r: use compute.c, config_apps.h or a Verilog file such as my_logic.v" % name)


def list_files(config):
    config_id = config["id"]
    sources = config.get("sources") or {}
    files = []
    for name in C_SOURCES:
        path = os.path.join(config_dir(config_id), name)
        files.append({
            "name": name,
            "kind": "c" if name.endswith(".c") else "h",
            "group": "cpu",
            "exists": os.path.exists(path),
            "size": os.path.getsize(path) if os.path.exists(path) else 0,
            "modified_at": os.path.getmtime(path) if os.path.exists(path) else None,
            "source": sources.get(name, "uploaded" if os.path.exists(path) else None),
            "deletable": False,
            "has_template": True,
        })
    folder = verilog_dir(config_id)
    if folder is not None:
        for path in sorted(glob.glob(os.path.join(folder, "*.v"))):
            name = os.path.basename(path)
            files.append({
                "name": name,
                "kind": "verilog",
                "group": "fpga",
                "exists": True,
                "size": os.path.getsize(path),
                "modified_at": os.path.getmtime(path),
                "source": None,
                "deletable": name not in BASE_VERILOG,
                "has_template": False,
                "top": name == "template_top.v",
            })
    return files


def read_file(config_id, name):
    """(content, exists). A CPU source never written (configurations created
    before the editor existed) is offered as the template, still unsaved."""
    path = _file_path(config_id, name)
    if not os.path.exists(path):
        if name in C_SOURCES:
            return template_text(name), False
        raise KeyError(name)
    with open(path, "r", errors="replace") as f:
        return f.read(), True


def write_file(config, name, content):
    """Save a source from the editor. A new *.v file is added to the Vivado project at the next build."""
    if len(content.encode("utf-8")) > settings.MAX_SOURCE_BYTES:
        raise CodeError("%s is too large" % name)
    config_id = config["id"]
    if _BUILDS.get(config_id) is not None and name not in C_SOURCES:
        raise Conflict("A bitstream build is running; wait for it to finish before changing the Verilog sources")
    path = _file_path(config_id, name)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        f.write(content)
    os.replace(tmp, path)
    if name in C_SOURCES:
        config.setdefault("sources", {})[name] = "edited"
        if name == "compute.c":
            config["compute_file"] = "compute.c"
        else:
            config["config_file"] = "config_apps.h"
    config["warnings"] = compute_warnings(config_id)
    config["code_updated_at"] = now()


def delete_file(config_id, name):
    if name in C_SOURCES or name in BASE_VERILOG:
        raise CodeError("%s is part of the base design and cannot be deleted" % name)
    if _BUILDS.get(config_id) is not None:
        raise Conflict("A bitstream build is running")
    path = _file_path(config_id, name)
    if not os.path.exists(path):
        raise KeyError(name)
    os.remove(path)


# --- bitstream --------------------------------------------------------------------

def bitstream_path(config_id):
    return os.path.join(config_dir(config_id), BITSTREAM_NAME)


def _set_bitstream(config, data_path, source, filename):
    with open(data_path, "rb") as f:
        head = f.read(len(BIT_MAGIC))
    if head != BIT_MAGIC:
        raise CodeError("%s is not a Xilinx bitstream (.bit)" % filename)
    target = bitstream_path(config["id"])
    if os.path.abspath(data_path) != os.path.abspath(target):
        shutil.copyfile(data_path, target + ".tmp")
        os.replace(target + ".tmp", target)
    config["bitstream"] = {
        "source": source,
        "filename": filename,
        "size": os.path.getsize(target),
        "at": now(),
    }


def upload_bitstream(config, filename, data):
    tmp = bitstream_path(config["id"]) + ".upload"
    os.makedirs(config_dir(config["id"]), exist_ok=True)
    with open(tmp, "wb") as f:
        f.write(data)
    try:
        _set_bitstream(config, tmp, "upload", filename)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def remove_bitstream(config):
    path = bitstream_path(config["id"])
    if os.path.exists(path):
        os.remove(path)
    config["bitstream"] = None


def _newest_project_bitstream(config_id):
    found = glob.glob(os.path.join(workspace_dir(config_id), "*.runs", "impl_1", "*.bit"))
    return max(found, key=os.path.getmtime) if found else None


def import_bitstream(config):
    """Take the bitstream generated in the Vivado GUI (Generate Bitstream) for this project."""
    path = _newest_project_bitstream(config["id"])
    if path is None:
        raise Conflict("No bitstream in this Vivado project yet: run Generate Bitstream in Vivado first")
    _set_bitstream(config, path, "vivado", os.path.basename(path))
    config["bitstream"]["built_at"] = os.path.getmtime(path)


# --- Vivado GUI --------------------------------------------------------------------

def gui_open(config_id):
    proc = _GUIS.get(config_id)
    if proc is not None and proc.poll() is None:
        return True
    _GUIS.pop(config_id, None)
    return False


def open_gui(config_id):
    if gui_open(config_id):
        raise Conflict("Vivado is already open on this project")
    if _BUILDS.get(config_id) is not None:
        raise Conflict("A bitstream build is running on this project; open Vivado when it finishes")
    if not os.path.exists(settings.VIVADO):
        raise Conflict("Vivado not found at %s" % settings.VIVADO)
    create_workspace(config_id)
    folder = workspace_dir(config_id)
    env = dict(os.environ, DISPLAY=settings.DISPLAY)
    if os.path.exists(settings.XAUTHORITY):
        env["XAUTHORITY"] = settings.XAUTHORITY
    log = open(os.path.join(folder, "aquila_gui.out"), "wb")
    try:
        _GUIS[config_id] = subprocess.Popen(
            [settings.VIVADO, _project_file(folder)], cwd=folder, env=env,
            stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
    finally:
        log.close()


# --- batch bitstream build ------------------------------------------------------

BUILD_TCL = r"""# Generated by Aquila: synthesis, implementation and bitstream of this project.
open_project {%(xpr)s}
foreach f [glob -nocomplain -directory {%(srcdir)s} *.v] {
  if {[llength [get_files -quiet $f]] == 0} {
    puts "AQUILA: adding $f"
    add_files -norecurse $f
  }
}
update_compile_order -fileset sources_1
reset_run synth_1
launch_runs impl_1 -to_step write_bitstream -jobs %(jobs)d
wait_on_run impl_1
set progress [get_property PROGRESS [get_runs impl_1]]
puts "AQUILA_RUN_STATUS: [get_property STATUS [get_runs impl_1]] $progress"
close_project
if {$progress != "100%%"} {
  puts "AQUILA_BUILD_FAILED"
  exit 1
}
puts "AQUILA_BUILD_OK"
exit 0
"""

_PHASES = (
    ("synth_design", "synthesis"),
    ("Starting synth", "synthesis"),
    ("opt_design", "implementation"),
    ("place_design", "implementation"),
    ("route_design", "implementation"),
    ("write_bitstream", "bitstream"),
)


def vivado_info(config):
    info = dict(config.get("vivado") or {})
    info.setdefault("status", "idle")
    info["workspace"] = has_workspace(config["id"])
    info["gui_open"] = gui_open(config["id"])
    return info


def start_build(config_id):
    with LOCK:
        config = STATE.configs[config_id]
        if config["system_type"] != "hybrid":
            raise Conflict("Only Reconfigurable configurations have FPGA logic to build")
        if _BUILDS.get(config_id) is not None:
            raise Conflict("A build of this configuration is already running")
        if gui_open(config_id):
            raise Conflict("Vivado is open on this project: generate the bitstream there and click "
                           "'Import from Vivado', or close Vivado first")
        if config.get("deploy_status") == "deploying":
            raise Conflict("The configuration is being deployed")
    if not os.path.exists(settings.VIVADO):
        raise Conflict("Vivado not found at %s" % settings.VIVADO)
    if not BUILD_LOCK.acquire(False):
        raise Conflict("Another bitstream build is running on the head node; try again when it finishes")
    try:
        create_workspace(config_id)
    except Exception:
        BUILD_LOCK.release()
        raise
    with LOCK:
        config = STATE.configs[config_id]
        config["vivado"] = {"status": "building", "phase": "starting", "log": "",
                            "started_at": now(), "finished_at": None}
        _BUILDS[config_id] = "starting"
        STATE.log("Bitstream build started for '%s'" % config["name"])
        STATE.save()
    threading.Thread(target=_build, args=(config_id,), name="aquila-vivado", daemon=True).start()


def cancel_build(config_id):
    proc = _BUILDS.get(config_id)
    if proc is None:
        raise Conflict("No build is running for this configuration")
    if proc != "starting":
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except OSError:
            pass
    with LOCK:
        STATE.configs[config_id].setdefault("vivado", {})["cancelled"] = True


def _build(config_id):
    folder = workspace_dir(config_id)
    lines = []
    ok = False
    message = ""
    try:
        script = os.path.join(folder, "aquila_build.tcl")
        with open(script, "w") as f:
            f.write(BUILD_TCL % {"xpr": _project_file(folder), "srcdir": verilog_dir(config_id),
                                 "jobs": settings.VIVADO_JOBS})
        proc = subprocess.Popen(
            [settings.VIVADO, "-mode", "batch", "-nojournal", "-log", "aquila_build.log",
             "-source", "aquila_build.tcl"],
            cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
            start_new_session=True)
        _BUILDS[config_id] = proc
        timed_out = []

        def _kill():
            timed_out.append(True)
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except OSError:
                pass

        watchdog = threading.Timer(settings.VIVADO_BUILD_TIMEOUT, _kill)
        watchdog.daemon = True
        watchdog.start()
        last_flush = 0.0
        for raw in iter(proc.stdout.readline, b""):
            line = raw.decode("utf-8", "replace").rstrip()
            lines.append(line)
            if len(lines) > 400:
                del lines[:100]
            phase = None
            for marker, name in _PHASES:
                if marker in line:
                    phase = name
            if phase or time.time() - last_flush > 1.0:
                last_flush = time.time()
                with LOCK:
                    info = STATE.configs.get(config_id, {}).get("vivado")
                    if info is not None:
                        if phase:
                            info["phase"] = phase
                        info["log"] = "\n".join(lines)[-LOG_TAIL:]
        code = proc.wait()
        watchdog.cancel()
        if timed_out:
            message = "timed out after %d s" % settings.VIVADO_BUILD_TIMEOUT
        if code == 0 and "AQUILA_BUILD_OK" in lines:
            built = _newest_project_bitstream(config_id)
            if built is None:
                message = "Vivado finished but produced no .bit file"
            else:
                with LOCK:
                    config = STATE.configs.get(config_id)
                    if config is not None:
                        _set_bitstream(config, built, "build", os.path.basename(built))
                        config["bitstream"]["built_at"] = os.path.getmtime(built)
                ok = True
        elif not message:
            message = "Vivado exited with code %d" % code
    except Exception as exc:
        message = str(exc)
    finally:
        with LOCK:
            config = STATE.configs.get(config_id)
            if config is not None:
                info = config.setdefault("vivado", {})
                cancelled = info.pop("cancelled", False)
                if not ok and message:
                    lines.append("AQUILA: %s" % ("cancelled" if cancelled else message))
                info.update(status="built" if ok else ("cancelled" if cancelled else "failed"),
                            phase="done" if ok else info.get("phase"),
                            finished_at=now(), log="\n".join(lines)[-LOG_TAIL:])
                STATE.log("Bitstream build for '%s' %s" % (
                    config["name"], "succeeded" if ok else ("cancelled" if cancelled else "failed")),
                    "info" if ok else "error")
                STATE.save()
        _BUILDS.pop(config_id, None)
        BUILD_LOCK.release()


def busy_reason(config_id):
    """Why the configuration's files cannot be deleted right now, or None."""
    if _BUILDS.get(config_id) is not None:
        return "a bitstream build is running"
    if gui_open(config_id):
        return "Vivado is open on its project; close Vivado first"
    return None
