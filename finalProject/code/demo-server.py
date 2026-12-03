# demo-server.py  -  Final project (Group 7) · THE DEMO, laptop side  ·  runs on the LAPTOP
# =============================================================================
# WHAT IT DOES
#   Opens the live pages for the demo in the browser:
#     m4  sonar dashboard  (m4-dashboard.html)  http://127.0.0.1:8765/m4   board: m4-sonar.py
#     m5  hedgehog house   (m5-house.html)      http://127.0.0.1:8765/m5   board: m5-house.py
#   The board script sends every line it prints out of its
#   SECOND USB-C port (COM5 here). This helper reads that port and hands the
#   lines to the pages (a browser page served this way can't open the port).
#
#   Every run is also saved next to this file as scan-<date>-<time>.csv
#   (analyze.py reads it). A new file starts each time the board runs again.
#
#   The helper runs hidden in the background and quits by itself 30 s after
#   the last page is closed, which frees the data port again.
#
# HOW TO RUN
#   VS Code:
#     Ctrl+Alt+S   M4 sonar dashboard + MicroPico Run   (m4-sonar.py open)
#     Ctrl+Alt+D   M5 hedgehog house + MicroPico Run    (m5-house.py open)
#   Or Terminal > Run Task... > "Demo M4: sonar map" / "Demo M5: dashboard".
#   Or in a terminal (then press MicroPico Run on the board script):
#     python demo-server.py m4
#     python demo-server.py m5        (no argument = m5)
#   M3 (m3-mvi.py) has no laptop page: just MicroPico Run, output in its terminal.
#   What the helper did is written to demo-server.log next to this file.
#
# NEEDS
#   python3 with pyserial:  pip install pyserial
# =============================================================================
# SETTINGS
HTTP_PORT = 8765
BAUD = 115200           # must match DATA_BAUD in m4-sonar.py
IDLE_EXIT_S = 30        # quit this long after the last page stopped asking for lines
START_GRACE_S = 60      # ... but give VS Code this long to open the page first
# =============================================================================

import datetime
import http.server
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from urllib.parse import parse_qs, urlparse

import serial
from serial.tools import list_ports

HERE = os.path.dirname(os.path.abspath(__file__))
PAGES = {"m4": "m4-dashboard.html", "m5": "m5-house.html"}
LOG = os.path.join(HERE, "demo-server.log")
URL = "http://127.0.0.1:{}/".format(HTTP_PORT)
NATIVE_USB_VID = 0x303A                     # the board's own USB = MicroPico's port
BRIDGE_VIDS = {0x10C4, 0x1A86, 0x0403}      # CP210x, CH34x, FTDI = the second port


def log(text):
    line = "{}  {}".format(datetime.datetime.now().strftime("%H:%M:%S"), text)
    print(line, flush=True)
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        pass


class Hub:
    """Everything the board sent since the helper started, plus the CSV being written."""

    def __init__(self):
        self.lock = threading.Lock()
        self.lines = []
        self.session = int(time.time() * 1000)   # changes if the helper restarts
        self.status = "looking for the board's data port"
        self.connected = False
        self.csv = None
        self.csv_name = ""
        self.seen_sweep = False
        self.ser = None
        self.last_poll = time.time() + START_GRACE_S - IDLE_EXIT_S

    def set_status(self, text, connected):
        if text != self.status:
            log(text)
        self.status, self.connected = text, connected

    def new_csv(self):
        if self.csv:
            self.csv.close()
        self.csv_name = datetime.datetime.now().strftime("scan-%Y%m%d-%H%M%S.csv")
        self.csv = open(os.path.join(HERE, self.csv_name), "w", encoding="utf-8", newline="\n")
        self.seen_sweep = False
        log("saving to " + self.csv_name)

    def add(self, line):
        parts = line.split(",")
        key = parts[1] if len(parts) == 3 else ""
        # the board sends its config_ lines first on every Run: after a sweep, that's a new run
        if self.csv is None or (key.startswith("config_") and self.seen_sweep):
            self.new_csv()
        if key == "sweep":
            self.seen_sweep = True
        self.csv.write(line + "\n")
        self.csv.flush()
        with self.lock:
            self.lines.append(line)


def find_data_port():
    for p in list_ports.comports():
        if p.vid in BRIDGE_VIDS:
            return p.device
    return None


def serial_loop(hub):
    while True:
        name = find_data_port()
        if not name:
            hub.set_status("board's second USB-C port not found - plug it in", False)
            time.sleep(2)
            continue
        ser = serial.Serial()
        ser.port, ser.baudrate, ser.timeout = name, BAUD, 0.2
        # DTR/RTS are wired to the board's reset and boot pins on this port: keep both
        # off from the very start (set before open, so they never change)
        ser.dtr = False
        ser.rts = False
        try:
            ser.open()
        except serial.SerialException:
            hub.set_status("{} is busy - close the map in Chrome (or any other program "
                           "using it)".format(name), False)
            time.sleep(2)
            continue
        hub.set_status("connected to the board's data port " + name, True)
        hub.ser = ser
        ser.write(b"?\n")            # ask for the settings, the baseline and the recent lines
        buf = b""
        try:
            while True:
                data = ser.read(4096)
                if not data:
                    continue
                buf += data
                *done, buf = buf.split(b"\n")
                for raw in done:
                    line = raw.decode(errors="replace").strip()
                    if line:
                        hub.add(line)
        except (serial.SerialException, OSError):
            hub.set_status("lost {} (cable unplugged?)".format(name), False)
        finally:
            hub.ser = None
            try:
                ser.close()
            except Exception:
                pass
        time.sleep(1)


def make_handler(hub):
    class Handler(http.server.BaseHTTPRequestHandler):
        def send(self, code, body, ctype):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            url = urlparse(self.path)
            name = url.path.strip("/") or "m5"
            page = PAGES.get(name) or (name if name in PAGES.values() else None)
            if page:
                with open(os.path.join(HERE, page), "rb") as f:
                    self.send(200, f.read(), "text/html; charset=utf-8")
            elif url.path == "/lines":
                hub.last_poll = time.time()
                try:
                    since = int(parse_qs(url.query).get("since", ["0"])[0])
                except ValueError:
                    since = 0
                with hub.lock:
                    new = hub.lines[since:since + 3000]
                reply = {"session": hub.session, "next": since + len(new), "lines": new,
                         "status": hub.status, "connected": hub.connected, "csv": hub.csv_name}
                self.send(200, json.dumps(reply).encode(), "application/json")
            elif url.path == "/send":
                # m5-house.html's "New game": one command character to the board
                c = parse_qs(url.query).get("c", [""])[0][:1]
                ser = hub.ser
                if c and ser:
                    try:
                        ser.write(c.encode() + b"\n")
                    except (serial.SerialException, OSError):
                        pass
                self.send(200, b"ok", "text/plain")
            elif url.path == "/ping":
                self.send(200, b"sonar-server", "text/plain")
            else:
                self.send(404, b"not found", "text/plain")

        def log_message(self, *args):
            pass                     # no line per request

    return Handler


def idle_watch(hub):
    while True:
        time.sleep(2)
        if time.time() - hub.last_poll > IDLE_EXIT_S:
            log("map closed - stopping, the data port is free again")
            if hub.csv:
                hub.csv.close()
            os._exit(0)


def running():
    try:
        with urllib.request.urlopen(URL + "ping", timeout=1) as r:
            return r.read() == b"sonar-server"
    except OSError:
        return False


def start_in_background():
    """Start the helper hidden (if it isn't running yet) and wait until it answers.
    It keeps running after this script (and VS Code's task) ends."""
    if running():
        return
    flags = 0
    if os.name == "nt":
        flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    args = [sys.executable, os.path.abspath(__file__), "--serve"]
    out = open(LOG, "a", encoding="utf-8")
    try:   # leave VS Code's task (so closing it doesn't stop the helper), if allowed
        subprocess.Popen(args, cwd=HERE, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=out,
                         creationflags=flags | getattr(subprocess, "CREATE_BREAKAWAY_FROM_JOB", 0))
    except OSError:
        subprocess.Popen(args, cwd=HERE, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=out,
                         creationflags=flags)
    for _ in range(40):
        time.sleep(0.25)
        if running():
            return
    sys.exit("the demo helper did not start - see " + LOG)


def serve():
    hub = Hub()
    try:
        server = http.server.ThreadingHTTPServer(("127.0.0.1", HTTP_PORT), make_handler(hub))
    except OSError:
        log("port {} already in use - is the helper already running?".format(HTTP_PORT))
        return
    log("demo helper running at " + URL)
    threading.Thread(target=serial_loop, args=(hub,), daemon=True).start()
    threading.Thread(target=idle_watch, args=(hub,), daemon=True).start()
    server.serve_forever()


def main():
    if "--serve" in sys.argv:          # the hidden background helper itself
        serve()
        return
    page = next((a.lower() for a in sys.argv[1:] if a.lower() in PAGES), "m5")
    start_in_background()
    if "--no-browser" not in sys.argv:
        webbrowser.open(URL + page)
    print("{} open at {}{}  (helper stops 30 s after the page is closed)".format(
        page.upper(), URL, page))


if __name__ == "__main__":
    main()
