# demo-wifi.py  -  Final project (Group 7) · THE DEMO  ·  runs ON THE BOARD, like MVI.py
# =============================================================================
# WHAT IT DOES
#   Puts the board on WiFi and serves the live dashboard (demo-wifi.html) to
#   any phone or laptop browser while it keeps measuring. The page has
#   Ruler / Assay / Scan buttons, the live maps, the mouse comfort room, and a
#   "Download CSV" button (the file goes to analyze.py afterwards).
#
#   It runs the SAME board scripts unchanged (sonar-distance.py, MVI.py,
#   sonar-scan.py): every line they print still appears in the VS Code
#   terminal and is also kept for the page; between prints the board answers
#   the browser. A mode button stops the running script the same way Stop does
#   (servo parks, LEDs off) and starts the next one.
#
# HOW TO RUN (VS Code + MicroPico, same as MVI.py)
#   1. Once, and again whenever you edit one of them: upload these to the board
#      (Explorer: right-click the file > "Upload file to Pico"):
#          demo-wifi.html   sonar-distance.py   MVI.py   sonar-scan.py
#      The script checks at start and names any file that is missing.
#   2. Open demo-wifi.py and press Run. The terminal prints the address.
#   3. On the phone/laptop: join the network it names, open the address.
#   Stop works as usual.
#   Optional, no laptop at all: also upload demo-wifi.py as main.py, then it
#   starts on every power-up (on the 5 V battery + USB power bank, say).
#
# NETWORK
#   1. If SSID below is filled in, the board joins that network and the page is
#      at  http://group7.local/  or at the IP printed in the terminal.
#      It must be 2.4 GHz, and the network must let devices talk to each other
#      (many campus/venue networks don't - see 2).
#   2. If SSID is empty, or joining fails, the board makes ITS OWN network:
#      join "group7-sonar" (password below) and open  http://192.168.4.1/
#      This works at any venue. Recommended for the demo.
#   At start the green LED blinks 3x when it joined your network, the red LED
#   3x when it made its own.
#
# WIFI CONFIGURATION  ->  fill these in (or leave SSID empty for the board's own network)
SSID = ""
PASSWORD = ""
AP_SSID = "group7-sonar"
AP_PASSWORD = "sonar2026"   # at least 8 characters
HOSTNAME = "group7"         # -> http://group7.local/ when joined to SSID
# SETTINGS
DEFAULT_MODE = "assay"
CONNECT_TIMEOUT_S = 15
BUFFER_LINES = 300      # recent log lines kept for the page (≈30 s of assay, ≈7 sweeps)
STICKY_LINES = 200      # baseline / crossing / dwell / target lines kept longer
MAX_REPLY_LINES = 150
HTTP_PORT = 80
RED_PIN = 5
GREEN_PIN = 6
# =============================================================================

import gc
import network
import socket
import time
from machine import Pin

MODES = {"ruler": "sonar-distance.py", "assay": "MVI.py", "scan": "sonar-scan.py"}
PAGE = "demo-wifi.html"
MODE_FILE = "mode.txt"
STICKY = ("baseline_", "calib_offset_cm", "calib_spread_cm", "crossing", "dwell_ms",
          "target_angle", "target_cm")

_print = print


def blink(pin, n):
    led = Pin(pin, Pin.OUT)
    for _ in range(n):
        led.value(1)
        time.sleep_ms(150)
        led.value(0)
        time.sleep_ms(150)


def connect():
    """Join SSID, or make our own network. Returns (ip, description)."""
    try:
        network.hostname(HOSTNAME)
    except AttributeError:
        pass                                   # older firmware: no .local name
    sta = network.WLAN(network.STA_IF)
    if SSID:
        sta.active(True)
        _print("joining '{}' ...".format(SSID))
        sta.connect(SSID, PASSWORD)
        deadline = time.ticks_add(time.ticks_ms(), CONNECT_TIMEOUT_S * 1000)
        while not sta.isconnected() and time.ticks_diff(deadline, time.ticks_ms()) > 0:
            time.sleep_ms(250)
        if sta.isconnected():
            blink(GREEN_PIN, 3)
            return sta.ifconfig()[0], "wifi " + SSID
        _print("could not join '{}' - making our own network instead".format(SSID))
        sta.disconnect()
    sta.active(False)
    ap = network.WLAN(network.AP_IF)
    ap.active(True)
    ap.config(essid=AP_SSID, password=AP_PASSWORD, authmode=network.AUTH_WPA2_PSK)
    blink(RED_PIN, 3)
    return ap.ifconfig()[0], "own network " + AP_SSID


class Web:
    def __init__(self, where):
        self.where = where.replace(",", " ")
        self.server = socket.socket()
        self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server.bind(("0.0.0.0", HTTP_PORT))
        self.server.listen(4)
        self.server.setblocking(False)
        self.seq = 0
        self.run = 0
        self.mode = None
        self.next_mode = None
        self.stopping = False
        self.lines = []                        # (seq, line)
        self.sticky = []

    def start(self, mode):
        self.mode = mode
        self.run = time.ticks_ms()             # unique per run, also across re-Runs
        self.lines = []
        self.sticky = []
        self.next_mode = None
        self.stopping = False

    def log(self, line):
        entry = (self.seq, line)
        self.seq += 1
        self.lines.append(entry)
        if len(self.lines) > BUFFER_LINES + 50:
            del self.lines[:-BUFFER_LINES]
        parts = line.split(",")
        if len(parts) == 3 and parts[1].startswith(STICKY):
            self.sticky.append(entry)
            if len(self.sticky) > STICKY_LINES + 50:
                del self.sticky[:-STICKY_LINES]

    def poll(self):
        """Answer whatever browser requests are waiting. Never blocks for long."""
        for _ in range(3):
            try:
                client, _ = self.server.accept()
            except OSError:
                return
            try:
                client.setblocking(True)
                client.settimeout(0.5)
                self.handle(client)
            except OSError:
                pass
            finally:
                client.close()

    def handle(self, client):
        request = client.recv(1536).decode()
        parts = request.split(" ")
        target = parts[1] if len(parts) > 1 else "/"
        path, _, query = target.partition("?")
        args = {}
        for pair in query.split("&"):
            k, _, v = pair.partition("=")
            args[k] = v

        if path == "/":
            client.sendall(b"HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\n"
                           b"Cache-Control: no-store\r\nConnection: close\r\n\r\n")
            with open(PAGE, "rb") as f:
                while True:
                    chunk = f.read(1024)
                    if not chunk:
                        break
                    client.sendall(chunk)
        elif path == "/data":
            self.reply(client, self.data(int(args.get("since", "0") or 0)))
        elif path == "/mode" and args.get("m") in MODES:
            self.next_mode = args["m"]
            self.reply(client, "ok")
        else:
            client.sendall(b"HTTP/1.1 404 Not Found\r\nConnection: close\r\n\r\n")

    def reply(self, client, body):
        client.sendall(b"HTTP/1.1 200 OK\r\nContent-Type: text/plain; charset=utf-8\r\n"
                       b"Cache-Control: no-store\r\nConnection: close\r\n\r\n")
        client.sendall(body.encode())

    def data(self, since):
        """Header line 'next_seq,mode,run,where', then every log line from since on."""
        first = self.lines[0][0] if self.lines else self.seq
        out = [line for s, line in self.sticky if since <= s < first]
        out += [line for s, line in self.lines if s >= since]
        nxt = self.seq
        if len(out) > MAX_REPLY_LINES:
            out = out[:MAX_REPLY_LINES]
            nxt = self.next_after(since, MAX_REPLY_LINES)
        return "{},{},{},{}\n".format(nxt, self.mode, self.run, self.where) + "\n".join(out)

    def next_after(self, since, n):
        """The seq to ask for next after sending n lines starting at since."""
        first = self.lines[0][0] if self.lines else self.seq
        seqs = [s for s, _ in self.sticky if since <= s < first] + [s for s, _ in self.lines if s >= since]
        return seqs[n - 1] + 1


web = None


def board_print(*args, **kwargs):
    """print() for the measurement scripts: USB as usual, plus the web log."""
    _print(*args, **kwargs)
    web.log(" ".join(str(a) for a in args))
    web.poll()
    if web.next_mode and not web.stopping:
        web.stopping = True
        raise KeyboardInterrupt                # the script cleans up as on Ctrl-C


def run(mode):
    web.start(mode)
    _print("# running {} ({})".format(mode, MODES[mode]))
    with open(MODES[mode]) as f:
        source = f.read()
    try:
        exec(source, {"__name__": "__main__", "print": board_print})
    except KeyboardInterrupt:
        if not web.next_mode:
            raise                              # real Ctrl-C from USB
    finally:
        Pin(RED_PIN, Pin.OUT).value(0)
        Pin(GREEN_PIN, Pin.OUT).value(0)
        source = None
        gc.collect()


def saved_mode():
    try:
        with open(MODE_FILE) as f:
            mode = f.read().strip()
    except OSError:
        return DEFAULT_MODE
    return mode if mode in MODES else DEFAULT_MODE


def missing_files():
    import os
    have = os.listdir()
    return [f for f in [PAGE] + list(MODES.values()) if f not in have]


def main():
    global web
    missing = missing_files()
    if missing:
        _print("missing on the board: {}".format(", ".join(missing)))
        _print("upload them first (right-click > Upload file to Pico), then Run again")
        return
    ip, where = connect()
    web = Web(where)
    _print("")
    _print("dashboard on {}:  http://{}/".format(where, ip))
    if SSID and where.startswith("wifi"):
        _print("            or:  http://{}.local/".format(HOSTNAME))
    _print("")
    mode = saved_mode()
    try:
        while True:
            run(mode)
            if not web.next_mode:
                break                          # Stop pressed in VS Code
            mode = web.next_mode
            with open(MODE_FILE, "w") as f:
                f.write(mode)
    finally:
        web.server.close()                     # so the next Run can use port 80 again


main()
