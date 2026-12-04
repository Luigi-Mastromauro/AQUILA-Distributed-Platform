#!/usr/bin/env python3
"""
End-to-end checks for the Aquila API. Never touches the real cluster:
  * part S runs the API with simulated boards;
  * part H runs it in hardware mode against fake Zedboards on 127.0.0.N that
    speak the real protocol (PING/PONG and COMP on UDP 40001, TFTP upload,
    result datagram to the head node), like udp_server.c / tftpserver.c / compute.c.

Usage:  env/bin/python tests/test_e2e.py      (from the API folder; Python 3.6+)
"""
import io
import json
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import uuid
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable

RESULTS = []


def check(name, condition, detail=""):
    RESULTS.append((name, bool(condition), detail))
    print("  [%s] %s%s" % ("PASS" if condition else "FAIL", name, ("  -- " + str(detail)) if (detail and not condition) else ""))


# ---------------------------------------------------------------------------
# HTTP helpers (stdlib only)
# ---------------------------------------------------------------------------

class Api(object):
    def __init__(self, port):
        self.base = "http://127.0.0.1:%d" % port

    def call(self, method, path, fields=None, files=None, json_body=None):
        headers = {}
        data = None
        if files is not None or fields is not None:
            boundary = uuid.uuid4().hex
            body = io.BytesIO()
            for k, v in (fields or {}).items():
                body.write(("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n" % (boundary, k, v)).encode())
            for k, (fname, content) in (files or []):
                body.write(("--%s\r\nContent-Disposition: form-data; name=\"%s\"; filename=\"%s\"\r\n"
                            "Content-Type: application/octet-stream\r\n\r\n" % (boundary, k, fname)).encode())
                body.write(content + b"\r\n")
            body.write(("--%s--\r\n" % boundary).encode())
            data = body.getvalue()
            headers["Content-Type"] = "multipart/form-data; boundary=%s" % boundary
        elif json_body is not None:
            data = json.dumps(json_body).encode()
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(self.base + path, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                raw = r.read()
                ctype = r.headers.get("content-type", "")
                return r.status, (json.loads(raw) if "json" in ctype else raw.decode())
        except urllib.error.HTTPError as e:
            raw = e.read()
            try:
                return e.code, json.loads(raw)
            except ValueError:
                return e.code, raw.decode()

    def get(self, path):
        return self.call("GET", path)

    def wait_job(self, job_id, timeout=30):
        end = time.time() + timeout
        while time.time() < end:
            _, job = self.get("/jobs/%d" % job_id)
            if job["counts"]["queued"] == 0 and job["counts"]["running"] == 0:
                return job
            time.sleep(0.3)
        return self.get("/jobs/%d" % job_id)[1]


def start_api(port, env_extra, data_dir):
    env = dict(os.environ)
    for k in list(env):
        if k.startswith("AQUILA_"):
            del env[k]
    env.update(env_extra)
    env["AQUILA_DATA_DIR"] = data_dir
    log = open(os.path.join(data_dir + ".log"), "a")
    proc = subprocess.Popen([PY, "-m", "uvicorn", "app:app", "--host", "127.0.0.1", "--port", str(port)],
                            cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
    api = Api(port)
    for _ in range(50):
        try:
            if api.get("/health")[0] == 200:
                return proc, api
        except Exception:
            pass
        time.sleep(0.2)
    proc.kill()
    raise RuntimeError("API did not start, see %s.log" % data_dir)


def stop_api(proc):
    proc.terminate()
    try:
        proc.wait(5)
    except subprocess.TimeoutExpired:
        proc.kill()


def params_zip(n, bad=True):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for i in range(1, n + 1):
            z.writestr("params%d.txt" % i, "%d %d" % (i, i * 7))
        if bad:
            z.writestr("params%d.txt" % (n + 1), "not numbers")
        z.writestr("__MACOSX/._junk", "x")
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Fake boards
# ---------------------------------------------------------------------------

class FakeBoards(object):
    def __init__(self, ids, tftp_port, result_port, silent=()):
        self.tftp_port, self.result_port, self.silent = tftp_port, result_port, set(silent)
        self.packets = {i: 0 for i in ids}   # every datagram received, per board
        self.kinds = {i: {"PING": 0, "COMP": 0, "TFTP": 0, "OTHER": 0} for i in ids}
        self.socks = []
        for i in ids:
            threading.Thread(target=self._board, args=(i,), daemon=True).start()
        time.sleep(0.3)

    def _board(self, i):
        ip = "127.0.0.%d" % i
        files = {}
        u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        u.bind((ip, 40001))
        t = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        t.bind((ip, self.tftp_port))
        self.socks += [u, t]

        def tftp():
            while True:
                try:
                    req, addr = t.recvfrom(1024)
                except OSError:
                    return
                self.packets[i] += 1
                self.kinds[i]["TFTP"] += 1
                name = req[2:].split(b"\0")[0].decode()
                x = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                x.bind((ip, 0))
                x.sendto(struct.pack("!HH", 4, 0), addr)
                buf = b""
                while True:
                    d, a = x.recvfrom(600)
                    buf += d[4:]
                    x.sendto(struct.pack("!HH", 4, struct.unpack("!H", d[2:4])[0]), a)
                    if len(d) - 4 < 512:
                        break
                files[name] = buf
                x.close()

        threading.Thread(target=tftp, daemon=True).start()
        while True:
            try:
                d, addr = u.recvfrom(1024)
            except OSError:
                return
            self.packets[i] += 1
            cmd = d[:4].upper()
            self.kinds[i][cmd.decode("ascii", "replace") if cmd in (b"PING", b"COMP") else "OTHER"] += 1
            if cmd == b"PING":
                u.sendto(b"PONG\n\r", addr)
            elif cmd == b"COMP":
                u.sendto(b"OK\n\r", addr)
                if i in self.silent:
                    continue
                p = files.get("params.txt")
                try:
                    a, b = map(int, p.split()[:2])
                    msg = "%d\n\r" % (a * b)
                except Exception:
                    msg = "The content of the file is not valid!\r\n"
                self.send_result(i, msg)
            else:
                u.sendto(b"BAD REQUEST\n\r", addr)

    def send_result(self, i, msg):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.bind(("127.0.0.%d" % i, 0))
        s.sendto(msg.encode(), ("127.0.0.1", self.result_port))
        s.close()

    def close(self):
        for s in self.socks:
            try:
                s.close()
            except OSError:
                pass


def port_bound_udp(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.bind(("0.0.0.0", port))
        return False
    except OSError:
        return True
    finally:
        s.close()


# ---------------------------------------------------------------------------
# S: simulated boards
# ---------------------------------------------------------------------------

def part_s(tmp):
    print("\nS. Simulated mode")
    data = os.path.join(tmp, "sim")
    env = {"AQUILA_SIMULATE": "1", "AQUILA_SIM_MIN_TASK_S": "0.05", "AQUILA_SIM_MAX_TASK_S": "0.2",
           "AQUILA_POLL_INTERVAL": "1"}
    proc, api = start_api(18431, env, data)
    try:
        time.sleep(1.2)
        _, h = api.get("/health")
        check("S1 health reports simulated mode", h["mode"] == "simulated")
        check("S1 simulated pool = 1-24 minus broken 4,5 (22 boards)", h["pool_size"] == 22, h)

        st, c = api.call("POST", "/configs", {"name": "Alpha", "system_type": "pure", "fpgas": "1-3, 6-8"},
                         [("config_file", ("c.h", b"#define HEAD_UDP_SERVER_PORT 50001\n"))])
        check("S2 create configuration with specific FPGAs", st == 200 and c["fpgas"] == [1, 2, 3, 6, 7, 8], c)
        check("S2 warning when config_apps.h uses FLAVIUM's port 50001", any("50001" in w for w in c.get("warnings", [])), c)
        st, r = api.call("POST", "/configs", {"name": "Beta", "system_type": "pure", "fpgas": "8-9"})
        check("S3 overlapping FPGA rejected (409)", st == 409, r)
        st, r = api.call("POST", "/configs", {"name": "Beta", "system_type": "pure", "fpgas": "4"})
        check("S3 broken FPGA rejected (400)", st == 400, r)
        st, r = api.call("POST", "/configs", {"name": "Beta", "system_type": "pure", "fpgas": "30"})
        check("S3 FPGA outside the Aquila pool rejected (400)", st == 400, r)
        st, r = api.call("POST", "/configs", {"name": "Beta", "system_type": "pure", "fpgas": "x-2"})
        check("S3 malformed selection rejected (400)", st == 400, r)
        st, r = api.call("POST", "/configs", {"name": "alpha", "system_type": "pure", "fpgas": "9"})
        check("S3 duplicate name rejected (409)", st == 409, r)
        st, r = api.call("POST", "/configs", {"name": "Gamma", "system_type": "quantum", "fpgas": "9"})
        check("S3 unknown computing domain rejected (400)", st == 400, r)

        st, job = api.call("POST", "/jobs", {"config_id": "1", "name": "mult"}, [("files", ("p.zip", params_zip(12)))])
        check("S4 job accepted, zip expanded (12 + 1 bad, junk skipped)", st == 200 and job["total"] == 13, job)
        job = api.wait_job(job["id"])
        expected = sum(i * i * 7 for i in range(1, 13))
        check("S4 12 tasks done, 1 failed (invalid params)", job["counts"]["done"] == 12 and job["counts"]["failed"] == 1, job["counts"])
        check("S4 results correct and aggregated (sum)", job["numeric"] and job["numeric"]["sum"] == expected, job["numeric"])
        check("S4 only FPGAs of the configuration used", set(job["boards_used"]) <= {1, 2, 3, 6, 7, 8}, job["boards_used"])
        check("S4 status 'partial', makespan computed", job["status"] == "partial" and job["makespan_ms"] is not None, job)
        st, csv = api.get("/jobs/%d/results.csv" % job["id"])
        check("S4 CSV export has header + 13 rows", st == 200 and len(csv.strip().splitlines()) == 14)

        st, big = api.call("POST", "/jobs", {"config_id": "1"}, [("files", ("p.zip", params_zip(60, bad=False)))])
        time.sleep(0.3)
        st, r = api.call("DELETE", "/configs/1")
        check("S5 configuration with active tasks cannot be deleted (409)", st == 409, r)
        st, r = api.call("POST", "/jobs/%d/cancel" % big["id"])
        check("S5 cancel drops queued tasks", st == 200 and r["counts"]["cancelled"] > 0 and r["counts"]["queued"] == 0, r["counts"])
        big = api.wait_job(big["id"])
        check("S5 cancelled job ends with no queued/running", big["counts"]["queued"] == 0 and big["counts"]["running"] == 0, big["counts"])

        st, r = api.call("PUT", "/cluster/settings", json_body={"pool": "10-12"})
        check("S6 pool change blocked while a configuration uses the boards", st == 409, r)

        stop_api(proc)
        proc, api = start_api(18431, env, data)
        _, jobs = api.get("/jobs")
        _, configs = api.get("/configs")
        check("S7 jobs and configurations persist across API restart", len(jobs) == 2 and len(configs) == 1)

        for j in jobs:
            api.call("DELETE", "/jobs/%d" % j["id"])
        st, _ = api.call("DELETE", "/configs/1")
        check("S8 configuration deleted once idle", st == 200)
        st, r = api.call("PUT", "/cluster/settings", json_body={"pool": "", "broken": "4,5"})
        _, cl = api.get("/cluster")
        check("S8 empty pool -> every board 'external' or 'broken'",
              st == 200 and all(b["status"] in ("external", "broken") for b in cl["boards"]), r)
    finally:
        stop_api(proc)
    check("S9 simulation state kept apart from real-mode data/",
          not os.path.exists(os.path.join(ROOT, "data", "cluster.json")) or
          json.load(open(os.path.join(ROOT, "data", "cluster.json")))["pool"] != list(range(1, 25)))


# ---------------------------------------------------------------------------
# H: hardware path against fake boards
# ---------------------------------------------------------------------------

def part_h(tmp):
    print("\nH. Hardware mode against fake boards on 127.0.0.N (real UDP/TFTP protocol)")
    tftp_port, result_port = 16969, 50121
    # boards 1-3 and 6 normal, 9 silent (answers PING, never returns a result),
    # 20 exists but is NOT in the Aquila pool (stands for a FLAVIUM board)
    boards = FakeBoards([1, 2, 3, 6, 9, 20], tftp_port, result_port, silent=[9])
    data = os.path.join(tmp, "hw")
    env = {"AQUILA_SUBNET": "127.0.0.", "AQUILA_TFTP_PORT": str(tftp_port), "AQUILA_RESULT_PORT": str(result_port),
           "AQUILA_POOL": "1-12", "AQUILA_BROKEN": "4,5", "AQUILA_POLL_INTERVAL": "1", "AQUILA_TASK_TIMEOUT": "2",
           "AQUILA_RESULT_IDLE_S": "2", "AQUILA_QUARANTINE_AFTER": "1",
           "AQUILA_OBSERVE": "0"}   # strict mode: not even PING outside the pool (observation: part O)
    proc, api = start_api(18432, env, data)
    try:
        time.sleep(2.5)
        _, devs = api.get("/devices")
        st = {d["id"]: d["status"] for d in devs}
        check("H1 alive pool boards are 'free'", all(st[i] == "free" for i in (1, 2, 3, 6, 9)), st)
        check("H1 missing pool boards are 'offline'", st[7] == "offline" and st[12] == "offline", st)
        check("H1 broken boards are 'broken'", st[4] == "broken" and st[5] == "broken", st)
        check("H1 boards outside the pool are 'external'", st[20] == "external" and st[30] == "external", st)
        check("H1 board outside the pool received ZERO packets", boards.packets[20] == 0, boards.packets)
        check("H1 result port not held while idle", not port_bound_udp(result_port))

        api.call("POST", "/configs", {"name": "HW", "system_type": "pure", "fpgas": "1-3,6,9"})
        _, job = api.call("POST", "/jobs", {"config_id": "1"}, [("files", ("p.zip", params_zip(12, bad=False)))])
        job = api.wait_job(job["id"], timeout=40)
        tasks = api.get("/jobs/%d" % job["id"])[1]["tasks"]
        ok = all(t["status"] == "done" and int(t["result"]) == (k + 1) * (k + 1) * 7 for k, t in enumerate(tasks))
        check("H2 all 12 tasks done with correct results over TFTP + COMP", ok,
              [(t["params_file"], t["status"], t["result"], t["error"]) for t in tasks if t["status"] != "done"])
        retried = [t for t in tasks if t["attempts"] > 1]
        check("H3 task lost by the silent board was retried", len(retried) >= 1, [(t["params_file"], t["attempts"]) for t in tasks])
        check("H3 retry went to a different board", all(t["board_id"] != 9 for t in retried), [(t["board_id"], t.get("failed_on")) for t in retried])
        _, devs = api.get("/devices")
        b9 = [d for d in devs if d["id"] == 9][0]
        check("H3 silent board quarantined", b9["status"] == "quarantined", b9["status"])
        _, r = api.call("POST", "/devices/9/reset")
        check("H3 quarantined board can be reset", r["status"] in ("free", "offline"), r["status"])
        api.call("PUT", "/configs/1", {"fpgas": "1-3,6"})  # keep the silent board out of the next runs

        time.sleep(4)
        check("H4 result port released after idle", not port_bound_udp(result_port))
        _, job2 = api.call("POST", "/jobs", {"config_id": "1"}, [("files", ("p.zip", params_zip(4, bad=False)))])
        job2 = api.wait_job(job2["id"])
        check("H4 new job after the port was released still gets every result", job2["counts"]["done"] == 4, job2["counts"])

        before = len(api.get("/events")[1])
        boards.send_result(20, "12345\n\r")  # a FLAVIUM-like board talking to the head node
        time.sleep(0.5)
        check("H5 datagram from a non-pool board ignored", len(api.get("/events")[1]) == before)

        # Another program owns the result port: Aquila must fail cleanly, not steal it.
        time.sleep(3)
        blocker = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        blocker.bind(("0.0.0.0", result_port))
        _, job3 = api.call("POST", "/jobs", {"config_id": "1"}, [("files", ("p.txt", b"2 3"))])
        job3 = api.wait_job(job3["id"])
        _, health = api.get("/health")
        check("H6 port owned by another program -> task fails, no stealing", job3["counts"]["failed"] == 1, job3["counts"])
        check("H6 clear error reported in /health", health["listener_error"] and "Another program" in health["listener_error"], health)
        blocker.close()

        st, r = api.call("POST", "/configs/1/deploy")
        check("H7 JTAG deploy disabled by default (403)", st == 403, r)
        n_configs = len(api.get("/configs")[1])
        st, r = api.call("POST", "/upload_scenario?nodes=2", files=[("compute_file", ("a.c", b"x")), ("config_file", ("a.h", b"x"))])
        check("H7 legacy /upload_scenario refused and creates nothing", st == 403 and len(api.get("/configs")[1]) == n_configs, r)
        check("H8 board outside the pool still received ZERO packets", boards.packets[20] == 0, boards.packets)
    finally:
        stop_api(proc)
        boards.close()


def part_o(tmp):
    print("\nO. Observation of the whole cluster (hardware mode, fake boards, fake USB sysfs)")
    tftp_port, result_port = 16979, 50131
    # 11-12 Aquila pool; 21 and 31 alive but used by other projects; 32 off
    # (ids not used by part H: its sockets may still be bound for a moment)
    boards = FakeBoards([11, 12, 21, 31], tftp_port, result_port)
    sysfs = os.path.join(tmp, "usb")
    from_cfg = {11: "210248A49841", 12: "210248A49886", 21: "210248AA59AC", 31: "210248AA58BF"}
    for n, serial in from_cfg.items():
        os.makedirs(os.path.join(sysfs, "1-%d" % n))
        open(os.path.join(sysfs, "1-%d" % n, "serial"), "w").write(serial + "\n")
    os.makedirs(os.path.join(sysfs, "usb1"))   # a hub without serial
    data = os.path.join(tmp, "obs")
    env = {"AQUILA_SUBNET": "127.0.0.", "AQUILA_TFTP_PORT": str(tftp_port), "AQUILA_RESULT_PORT": str(result_port),
           "AQUILA_POOL": "11-12", "AQUILA_BROKEN": "4,5", "AQUILA_POLL_INTERVAL": "1", "AQUILA_USB_SYSFS": sysfs}
    proc, api = start_api(18434, env, data)
    try:
        time.sleep(2.5)
        c = api.get("/cluster")[1]
        b = {x["id"]: x for x in c["boards"]}
        check("O1 observation on by default", c["settings"]["observe"] and c["summary"]["observe"], c["settings"])
        check("O1 other projects' boards shown as answering, still 'external'",
              b[21]["online"] is True and b[21]["status"] == "external" and b[31]["online"] is True, (b[21], b[31]))
        check("O1 a board that is off is shown as silent", b[32]["online"] is False, b[32])
        check("O2 JTAG cables detected from sysfs",
              b[11]["jtag_connected"] and b[21]["jtag_connected"] and b[4]["jtag_connected"] is False
              and c["summary"]["jtag_connected"] == 4 and c["summary"]["jtag_missing"] == 36, c["summary"])
        check("O2 summary counts boards answering PING", c["summary"]["answering"] == 4, c["summary"])

        api.call("POST", "/configs", {"name": "obs", "system_type": "pure", "fpgas": "11-12"})
        _, job = api.call("POST", "/jobs", {"config_id": "1"}, [("files", ("p.zip", params_zip(6, bad=False)))])
        job = api.wait_job(job["id"], timeout=30)
        check("O3 tasks still run only on the pool", job["counts"]["done"] == 6 and set(job["boards_used"]) <= {11, 12}, job)
        k = boards.kinds
        check("O3 boards of other projects received only PING: no TFTP, no COMP",
              k[21]["PING"] > 0 and k[21]["TFTP"] == k[21]["COMP"] == k[21]["OTHER"] == 0
              and k[31]["TFTP"] == k[31]["COMP"] == 0, k)

        st, r = api.call("PUT", "/cluster/settings", json_body={"observe": False})
        time.sleep(1.5)
        before = boards.packets[21]
        time.sleep(2.5)
        b = {x["id"]: x for x in api.get("/cluster")[1]["boards"]}
        check("O4 observation can be switched off from the GUI: no more PING outside the pool",
              st == 200 and r["observe"] is False and boards.packets[21] == before and b[21]["online"] is None, (r, boards.packets))
        stop_api(proc)
        proc, api = start_api(18434, env, data)
        check("O4 the choice persists across restarts", api.get("/cluster/settings")[1]["observe"] is False)
    finally:
        stop_api(proc)
        boards.close()


# ---------------------------------------------------------------------------
# Part C: code editor, Vivado workspace, bitstream, deploy (fake tools)
# ---------------------------------------------------------------------------

BIT_MAGIC = bytes([0x00, 0x09, 0x0F, 0xF0, 0x0F, 0xF0, 0x0F, 0xF0, 0x0F, 0xF0, 0x00, 0x00, 0x01, 0x61])

FAKE_VIVADO = r"""#!%(py)s
# Fake Vivado for the tests: batch build or GUI, never synthesises anything.
import glob, os, sys, time
args = sys.argv[1:]
xpr = glob.glob("*.xpr")[0]
proj = xpr[:-4]
impl = os.path.join(proj + ".runs", "impl_1")
if "-mode" in args:
    script = open(args[args.index("-source") + 1]).read()
    assert "launch_runs impl_1 -to_step write_bitstream" in script
    srcs = glob.glob(os.path.join(proj + ".srcs", "sources_1", "new", "*.v"))
    slow = any("SLOW_BUILD" in open(f).read() for f in srcs)
    print("Running synth_design"); sys.stdout.flush()
    time.sleep(8 if slow else 1.0)
    if any("SYNTAX_ERROR" in open(f).read() for f in srcs):
        print("ERROR: [Synth 8-2715] syntax error near SYNTAX_ERROR")
        print("AQUILA_BUILD_FAILED")
        sys.exit(1)
    print("Running route_design"); print("Running write_bitstream"); sys.stdout.flush()
    os.makedirs(impl, exist_ok=True)
    with open(os.path.join(impl, "template_top.bit"), "wb") as f:
        f.write(MAGIC + b"built-by-batch:" + str(len(srcs)).encode())
    print("AQUILA_BUILD_OK")
else:
    with open("gui_opened", "w") as f:
        f.write(os.environ.get("DISPLAY", "") + " " + args[0])
    time.sleep(2.0)
    os.makedirs(impl, exist_ok=True)
    with open(os.path.join(impl, "template_top.bit"), "wb") as f:
        f.write(MAGIC + b"built-in-gui")
"""


def make_fake_tools(tmp):
    tools = os.path.join(tmp, "tools")
    os.makedirs(tools)
    vivado = os.path.join(tools, "vivado")
    with open(vivado, "w") as f:
        f.write((FAKE_VIVADO % {"py": PY}).replace("MAGIC", repr(BIT_MAGIC)))
    xsdb = os.path.join(tools, "xsdb")
    with open(xsdb, "w") as f:
        f.write("#!%s\nimport sys, os\nopen(os.environ['FAKE_XSDB_LOG'], 'a').write(' '.join(sys.argv[1:]) + '\\n')\n"
                "hw = sys.argv[3]; bit = sys.argv[5]\nprint('bitstream', os.path.exists(os.path.join(hw, bit)))\n" % PY)
    for path in (vivado, xsdb):
        os.chmod(path, 0o755)
    # Vivado template project (generated dirs must not be copied)
    tpl = os.path.join(tmp, "cluster_template")
    new = os.path.join(tpl, "cluster_template.srcs", "sources_1", "new")
    os.makedirs(new)
    os.makedirs(os.path.join(tpl, "cluster_template.runs", "impl_1"))
    open(os.path.join(tpl, "cluster_template.runs", "impl_1", "old.bit"), "w").write("x")
    open(os.path.join(tpl, "cluster_template.xpr"), "w").write("<Project/>")
    open(os.path.join(tpl, "vivado.log"), "w").write("old log")
    open(os.path.join(new, "template_top.v"), "w").write("module template_top(); endmodule\n")
    open(os.path.join(new, "fifo_loopback.v"), "w").write("module fifo_loopback(); endmodule\n")
    # build dir for deploy: make all succeeds, hardware platform present
    build = os.path.join(tmp, "build")
    hw = os.path.join(build, "sample_project.sdk", "system_hw_platform_0")
    os.makedirs(hw)
    open(os.path.join(hw, "template_top.bit"), "wb").write(BIT_MAGIC + b"standard")
    open(os.path.join(hw, "ps7_init.tcl"), "w").write("# ps7")
    open(os.path.join(build, "makefile"), "w").write("all:\n\t@echo build ok\n")
    return {"vivado": vivado, "xsdb": xsdb, "template": tpl, "build": build}


def wait_vivado(api, cid, timeout=20):
    end = time.time() + timeout
    while time.time() < end:
        c = api.get("/configs/%d" % cid)[1]
        if c["vivado"]["status"] != "building":
            return c
        time.sleep(0.3)
    return api.get("/configs/%d" % cid)[1]


def wait_deploy(api, cid, timeout=20):
    end = time.time() + timeout
    while time.time() < end:
        c = api.get("/configs/%d" % cid)[1]
        if c["deploy_status"] != "deploying":
            return c
        time.sleep(0.3)
    return api.get("/configs/%d" % cid)[1]


def part_c(tmp):
    print("\nPart C - code editor, Vivado workspace, bitstream and deploy (fake Vivado/xsdb)")
    data = os.path.join(tmp, "data-c")
    tools = make_fake_tools(tmp)
    xsdb_log = os.path.join(tmp, "xsdb.log")
    env = {"AQUILA_SIMULATE": "1", "AQUILA_VIVADO": tools["vivado"], "AQUILA_VIVADO_TEMPLATE": tools["template"],
           "AQUILA_ENABLE_DEPLOY": "1", "AQUILA_XSDB": tools["xsdb"], "AQUILA_BUILD_DIR": tools["build"],
           "AQUILA_DISPLAY": ":77", "FAKE_XSDB_LOG": xsdb_log, "AQUILA_HW_SERVER": ""}
    proc, api = start_api(18433, env, data)
    try:
        h = api.get("/health")[1]
        check("C1 health reports Vivado and its template project", h["vivado_available"] and h["vivado_template_available"], h)

        st, pure = api.call("POST", "/configs", fields={"name": "cpu", "system_type": "pure", "fpgas": "1-3"})
        check("C2 configuration without files starts from the templates",
              st == 200 and pure["sources"] == {"compute.c": "template", "config_apps.h": "template"} and pure["warnings"] == [], pure)
        hdr = api.get("/configs/%d/files/config_apps.h" % pure["id"])[1]["content"]
        check("C2 template config_apps.h sends results to Aquila's port 50101",
              "#define HEAD_UDP_SERVER_PORT 50101" in hdr)
        tpl = api.get("/templates/compute.c")[1]["content"]
        check("C2 compute.c template served", "udp_send_message" in tpl and "compute(" in tpl)
        names = [f["name"] for f in api.get("/configs/%d/files" % pure["id"])[1]]
        check("C2 General configuration lists only the CPU sources", names == ["compute.c", "config_apps.h"], names)

        edited = tpl.replace("result = num1 * num2;", "result = num1 + num2;")
        st, r = api.call("PUT", "/configs/%d/files/compute.c" % pure["id"], json_body={"content": edited})
        back = api.get("/configs/%d/files/compute.c" % pure["id"])[1]["content"]
        check("C3 compute.c saved from the editor", st == 200 and back == edited and r["config"]["sources"]["compute.c"] == "edited", r)
        st, r = api.call("PUT", "/configs/%d/files/compute.c" % pure["id"], json_body={"content": "int main(){}"})
        check("C3 compute.c without compute()/udp_send_message gets warnings", len(r["config"]["warnings"]) == 2, r)
        api.call("PUT", "/configs/%d/files/compute.c" % pure["id"], json_body={"content": edited})
        st, r = api.call("PUT", "/configs/%d/files/config_apps.h" % pure["id"], json_body={"content": hdr.replace("50101", "50001")})
        check("C4 config_apps.h with FLAVIUM's port 50001 gets a warning", any("50001" in w for w in r["config"]["warnings"]), r)
        st, r = api.call("PUT", "/configs/%d/files/config_apps.h" % pure["id"], json_body={"content": hdr})
        check("C4 warning cleared when fixed", r["config"]["warnings"] == [], r)

        st1, _ = api.call("PUT", "/configs/%d/files/logic.v" % pure["id"], json_body={"content": "x"})
        st2, _ = api.call("PUT", "/configs/%d/files/evil.sh" % pure["id"], json_body={"content": "x"})
        st3, _ = api.call("GET", "/configs/%d/files/..%%2F..%%2Fstate.json" % pure["id"])
        check("C5 Verilog refused on General, bad names refused", st1 == 400 and st2 == 400 and st3 in (400, 404), (st1, st2, st3))

        st, hy = api.call("POST", "/configs", fields={"name": "fpga-logic", "system_type": "hybrid", "fpgas": "6-8"})
        hid = hy["id"]
        files = api.get("/configs/%d/files" % hid)[1]
        vnames = [f["name"] for f in files if f["kind"] == "verilog"]
        ws = os.path.join(data, "configs", str(hid), "vivado")
        check("C6 Reconfigurable gets its own Vivado project with the Verilog sources",
              st == 200 and hy["vivado"]["workspace"] and vnames == ["fifo_loopback.v", "template_top.v"], (hy, vnames))
        check("C6 generated folders and logs not copied from the template",
              not os.path.exists(os.path.join(ws, "cluster_template.runs")) and not os.path.exists(os.path.join(ws, "vivado.log")))

        st_a, _ = api.call("PUT", "/configs/%d/files/fifo_loopback.v" % hid, json_body={"content": "module fifo_loopback(); /* mine */ endmodule\n"})
        st_b, _ = api.call("PUT", "/configs/%d/files/my_logic.v" % hid, json_body={"content": "module my_logic(); endmodule\n"})
        st_c, _ = api.call("DELETE", "/configs/%d/files/template_top.v" % hid)
        st_d, _ = api.call("DELETE", "/configs/%d/files/my_logic.v" % hid)
        check("C7 edit base Verilog, add and delete own files, base files protected",
              (st_a, st_b, st_c, st_d) == (200, 200, 400, 200), (st_a, st_b, st_c, st_d))

        st, r = api.call("POST", "/configs/%d/deploy" % hid)
        check("C8 Reconfigurable without bitstream cannot be deployed (409)", st == 409 and "bitstream" in r["detail"], r)

        st, r = api.call("POST", "/configs/%d/bitstream" % hid, files=[("file", ("bad.bit", b"hello"))])
        check("C9 a file that is not a Xilinx bitstream is refused", st == 400, r)
        st, r = api.call("POST", "/configs/%d/bitstream" % pure["id"], files=[("file", ("x.bit", BIT_MAGIC + b"x"))])
        check("C9 bitstream refused on a General configuration", st == 400, r)
        st, r = api.call("POST", "/configs/%d/bitstream" % hid, files=[("file", ("mine.bit", BIT_MAGIC + b"uploaded"))])
        check("C9 valid .bit uploaded", st == 200 and r["bitstream"]["source"] == "upload", r)

        st, r = api.call("POST", "/configs/%d/vivado/build" % hid)
        st2, r2 = api.call("POST", "/configs/%d/vivado/build" % hid)
        st3, _ = api.call("PUT", "/configs/%d/files/fifo_loopback.v" % hid, json_body={"content": "x"})
        check("C10 build starts; second build and Verilog edits refused while it runs",
              st == 200 and r["vivado"]["status"] == "building" and st2 == 409 and st3 == 409, (r, r2, st3))
        c = wait_vivado(api, hid)
        check("C10 build succeeds and its bitstream becomes the configuration's",
              c["vivado"]["status"] == "built" and c["bitstream"]["source"] == "build", c["vivado"])
        check("C10 build log and phase reported", "write_bitstream" in c["vivado"]["log"] and c["vivado"]["phase"] == "done", c["vivado"])

        api.call("PUT", "/configs/%d/files/fifo_loopback.v" % hid, json_body={"content": "SYNTAX_ERROR\n"})
        api.call("POST", "/configs/%d/vivado/build" % hid)
        c = wait_vivado(api, hid)
        check("C11 failed build reported with Vivado's error, previous bitstream kept",
              c["vivado"]["status"] == "failed" and "syntax error" in c["vivado"]["log"] and c["bitstream"]["source"] == "build", c["vivado"])

        api.call("PUT", "/configs/%d/files/fifo_loopback.v" % hid, json_body={"content": "// SLOW_BUILD\nmodule fifo_loopback(); endmodule\n"})
        api.call("POST", "/configs/%d/vivado/build" % hid)
        time.sleep(0.8)
        st, _ = api.call("POST", "/configs/%d/vivado/cancel" % hid)
        c = wait_vivado(api, hid, timeout=10)
        check("C12 running build can be cancelled", st == 200 and c["vivado"]["status"] == "cancelled", c["vivado"])
        api.call("PUT", "/configs/%d/files/fifo_loopback.v" % hid, json_body={"content": "module fifo_loopback(); endmodule\n"})

        st, r = api.call("POST", "/configs/%d/vivado/open" % hid)
        time.sleep(0.5)
        marker = os.path.join(ws, "gui_opened")
        opened = open(marker).read() if os.path.exists(marker) else ""
        check("C13 'Open in Vivado' launches Vivado on the project, on the configured display",
              st == 200 and r["vivado"]["gui_open"] and opened.startswith(":77 ") and opened.endswith(".xpr"), (r.get("vivado"), opened))
        st1, _ = api.call("POST", "/configs/%d/vivado/open" % hid)
        st2, _ = api.call("POST", "/configs/%d/vivado/build" % hid)
        st3, _ = api.call("DELETE", "/configs/%d" % hid)
        st4, _ = api.call("POST", "/configs/%d/deploy" % hid)
        check("C13 while Vivado is open: no second window, no batch build, no delete, no deploy",
              (st1, st2, st3, st4) == (409, 409, 409, 409), (st1, st2, st3, st4))
        time.sleep(2.5)
        check("C13 GUI state clears when Vivado is closed", not api.get("/configs/%d" % hid)[1]["vivado"]["gui_open"])

        st, r = api.call("POST", "/configs/%d/vivado/import" % hid)
        check("C14 bitstream generated in the Vivado GUI imported",
              st == 200 and r["bitstream"]["source"] == "vivado", r)
        with open(os.path.join(data, "configs", str(hid), "custom.bit"), "rb") as f:
            imported = f.read()
        check("C14 imported file is the one Vivado wrote", imported.endswith(b"built-in-gui"))

        open(xsdb_log, "w").close()
        api.call("POST", "/configs/%d/deploy" % pure["id"])
        cp = wait_deploy(api, pure["id"])
        api.call("POST", "/configs/%d/deploy" % hid)
        ch = wait_deploy(api, hid)
        calls = open(xsdb_log).read().splitlines()
        pure_calls = [c for c in calls if c.split()[1] in ("1", "2", "3")]
        hy_calls = [c for c in calls if c.split()[1] in ("6", "7", "8")]
        check("C15 deploy of General uses the standard bitstream on its FPGAs only",
              cp["deploy_status"] == "deployed" and len(pure_calls) == 3 and all(" sample_project.sdk/system_hw_platform_0 " in c and "template_top.bit" in c for c in pure_calls),
              (cp["deploy_status"], cp["deploy_log"][-300:], pure_calls))
        hw = os.path.join(data, "configs", str(hid), "hw")
        same = os.path.exists(os.path.join(hw, "custom.bit")) and open(os.path.join(hw, "custom.bit"), "rb").read() == imported
        check("C15 deploy of Reconfigurable loads its own bitstream (with the PS platform files)",
              ch["deploy_status"] == "deployed" and len(hy_calls) == 3 and all(hw in c and "custom.bit" in c for c in hy_calls)
              and same and os.path.exists(os.path.join(hw, "ps7_init.tcl")), (ch["deploy_status"], ch["deploy_log"][-300:], hy_calls))
        check("C15 xsdb was never called for boards outside the configurations",
              len(calls) == 6, calls)

        stop_api(proc)
        proc, api = start_api(18433, env, data)
        c = api.get("/configs/%d" % hid)[1]
        check("C16 code state persists across API restart", c["bitstream"]["source"] == "vivado" and c["sources"]["compute.c"] == "template", c)
        st, _ = api.call("DELETE", "/configs/%d" % hid)
        check("C17 deleting the configuration removes its code and Vivado project",
              st == 200 and not os.path.exists(os.path.join(data, "configs", str(hid))))
        os.remove(os.path.join(data, "configs", str(pure["id"]), "config_apps.h"))
        st, r = api.call("GET", "/configs/%d/files/config_apps.h" % pure["id"])
        check("C18 configuration created before the editor: missing source offered as the template, unsaved",
              st == 200 and r["exists"] is False and "50101" in r["content"], r)
    finally:
        stop_api(proc)


def main():
    tmp = tempfile.mkdtemp(prefix="aquila-test-")
    try:
        part_s(tmp)
        part_h(tmp)
        part_o(tmp)
        part_c(tmp)
    finally:
        failed = [r for r in RESULTS if not r[1]]
        print("\n%d/%d checks passed" % (len(RESULTS) - len(failed), len(RESULTS)))
        if failed:
            print("API logs kept in %s" % tmp)
        else:
            shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
