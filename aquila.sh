#!/usr/bin/env bash
# Start / stop the Aquila platform (API + GUI) on the head node, on the REAL cluster.
#
#   ./aquila.sh start     API on :8432 and GUI on http://127.0.0.1:3000
#   ./aquila.sh stop
#   ./aquila.sh status
#   ./aquila.sh restart
#   AQUILA_SIMULATE=1 ./aquila.sh start   simulated boards: never touches the real cluster
#
# What it touches on the shared cluster:
#   * every board: read-only PING + USB-JTAG cable presence (switch off in the GUI: Cluster > Aquila pool)
#   * only the boards in the Aquila pool: tasks (TFTP + COMP) and Deploy (JTAG programming, after your confirmation)
# Firmware is built in ./firmware (Xilinx SDK 2018.3 toolchain on PATH).
# Both servers listen on 127.0.0.1 only (no login): set AQUILA_HOST=0.0.0.0 to open them to the network.

HERE="$(cd "$(dirname "$0")" && pwd)"
API_DIR="$HERE/backend"
GUI_DIR="$HERE/frontend"
BUILD_DIR="$HERE/firmware"
LOGS="$HERE/logs"
HOST="${AQUILA_HOST:-127.0.0.1}"
# Python with backend/requirements.txt installed: $AQUILA_PYTHON, else backend/env, else python3
if [ -n "$AQUILA_PYTHON" ]; then PY="$AQUILA_PYTHON"
elif [ -x "$API_DIR/env/bin/python" ]; then PY="$API_DIR/env/bin/python"
else PY=python3; fi
API_PORT=8432
GUI_PORT=3000
mkdir -p "$LOGS"

# pid of the Aquila server listening on a port (only if it is really ours)
server_pid() {  # $1 port, $2 pattern in its command line
  local pid
  pid="$(ss -ltnpH "sport = :$1" 2>/dev/null | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2)"
  [ -n "$pid" ] && tr '\0' ' ' < "/proc/$pid/cmdline" 2>/dev/null | grep -q "$2" && echo "$pid"
}
api_pid() { server_pid $API_PORT "uvicorn app:app"; }
gui_pid() { server_pid $GUI_PORT "serve_gui.py"; }
port_busy() { ss -ltnH "sport = :$1" 2>/dev/null | grep -q .; }

wait_port() {  # $1 port: wait until something listens (max 15 s)
  for _ in $(seq 1 30); do port_busy "$1" && return 0; sleep 0.5; done
  return 1
}

start() {
  if [ -n "$(api_pid)" ]; then echo "API already running (pid $(api_pid))"
  elif port_busy $API_PORT; then echo "Port $API_PORT is used by another program: not starting the API"; exit 1
  else
    ( cd "$API_DIR" && AQUILA_ENABLE_DEPLOY=1 AQUILA_BUILD_DIR="$BUILD_DIR" AQUILA_VIVADO_TEMPLATE="${AQUILA_VIVADO_TEMPLATE:-$HERE/hardware/cluster_template}" AQUILA_API_HOST="$HOST" \
      AQUILA_PYTHON="$PY" nohup ./start_api.sh >> "$LOGS/api.log" 2>&1 & )
    if wait_port $API_PORT; then echo "API started (pid $(api_pid)), log: $LOGS/api.log"
    else echo "API did not start, see $LOGS/api.log"; exit 1; fi
  fi
  if [ -n "$(gui_pid)" ]; then echo "GUI already running (pid $(gui_pid))"
  elif port_busy $GUI_PORT; then echo "Port $GUI_PORT is used by another program: not starting the GUI"; exit 1
  else
    ( cd "$GUI_DIR" && nohup python3 serve_gui.py --host "$HOST" --port $GUI_PORT >> "$LOGS/gui.log" 2>&1 & )
    if wait_port $GUI_PORT; then echo "GUI started (pid $(gui_pid)): http://$HOST:$GUI_PORT"
    else echo "GUI did not start, see $LOGS/gui.log"; exit 1; fi
  fi
}

stop_one() {  # $1 name, $2 pid
  if [ -z "$2" ]; then echo "$1 not running"; return; fi
  kill "$2"
  for _ in $(seq 1 30); do kill -0 "$2" 2>/dev/null || break; sleep 0.5; done
  kill -0 "$2" 2>/dev/null && kill -9 "$2"
  echo "$1 stopped"
}

stop() {
  stop_one gui "$(gui_pid)"
  stop_one api "$(api_pid)"
}

status() {
  local a g
  a="$(api_pid)"; g="$(gui_pid)"
  if [ -n "$a" ]; then echo "api: running (pid $a)"; else echo "api: stopped"; fi
  if [ -n "$g" ]; then echo "gui: running (pid $g) http://$HOST:$GUI_PORT"; else echo "gui: stopped"; fi
  [ -n "$a" ] && curl -s "http://127.0.0.1:$API_PORT/health" && echo
}

case "$1" in
  start) start ;;
  stop) stop ;;
  restart) stop; start ;;
  status) status ;;
  *) echo "usage: $0 start|stop|restart|status"; exit 1 ;;
esac
