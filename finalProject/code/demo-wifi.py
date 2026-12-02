# demo-wifi.py  -  Final project (Group 7) · THE DEMO  ·  runs ON THE BOARD, like MVI.py
# =============================================================================
# WHAT IT DOES
#   Puts the board on WiFi and serves the live dashboard to any phone or
#   laptop browser while it keeps measuring. The page has Ruler / Assay / Scan
#   buttons, the live maps, the mouse comfort room, and a "Download CSV"
#   button (the file goes to analyze.py on the laptop afterwards).
#
#   Everything is in this one file: the page and the three modes are at the
#   bottom (RULER_SRC = sonar-distance.py, ASSAY_SRC = MVI.py, SCAN_SRC =
#   sonar-scan.py, without their comments). Every line a mode prints still
#   appears in the VS Code terminal and is also kept for the page; between
#   prints the board answers the browser. A mode button stops the running mode
#   the same way Stop does (servo parks, LEDs off) and starts the next one.
#
#   These are COPIES: changing MVI.py does not change the demo. To change a
#   setting (NEAR_CM, STEP_DEG, ...) edit it in the mode's block below.
#
# HOW TO RUN (VS Code + MicroPico, same as MVI.py)
#   Open this file, press Run. The terminal prints the network and address.
#   On the phone/laptop: join that network, open the address. Stop as usual.
#   Optional, no laptop at all: upload this file as main.py, then it starts on
#   every power-up.
#
# NETWORK
#   The board joins SSID below; the page is at the IP printed in the terminal.
#   The phone/laptop must be on the same network. The network must be 2.4 GHz
#   and must let devices talk to each other.
#   Green LED blinks 3x when joined. If joining fails, the red LED blinks 3x,
#   the terminal says why (wrong password, network not found, ...) and stops.
#
# WIFI CONFIGURATION
SSID = "ESP32-workshop"
PASSWORD = "GondaWorkshops2026"
# SETTINGS
DEFAULT_MODE = "assay"
CONNECT_TIMEOUT_S = 15
BUFFER_LINES = 300      # recent log lines kept for the page (≈30 s of assay, ≈7 sweeps)
STICKY_LINES = 200      # baseline / crossing / dwell / target lines kept longer
MAX_REPLY_LINES = 150
SEND_TIMEOUT_MS = 5000  # a slow phone gets this long to receive the page
HTTP_PORT = 80
RED_PIN = 5
GREEN_PIN = 6
# =============================================================================

import gc
import network
import socket
import time
from machine import Pin

MODES = ("ruler", "assay", "scan")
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


def wifi_status_name(code):
    for name in ("STAT_WRONG_PASSWORD", "STAT_NO_AP_FOUND", "STAT_CONNECT_FAIL",
                 "STAT_HANDSHAKE_TIMEOUT", "STAT_BEACON_TIMEOUT", "STAT_ASSOC_FAIL",
                 "STAT_CONNECTING", "STAT_IDLE", "STAT_GOT_IP"):
        if getattr(network, name, None) == code:
            return name[5:].lower()
    return "code {}".format(code)


def connect():
    """Join SSID. Returns (ip, description); raises with the reason if it can't."""
    network.WLAN(network.AP_IF).active(False)  # an access point left on from an
                                               # older run can block joining
    sta = network.WLAN(network.STA_IF)
    sta.active(False)                          # start clean: the board is not reset
    time.sleep_ms(200)                         # between Runs, an old attempt may hang
    sta.active(True)

    found = [n for n in sta.scan() if n[0] == SSID.encode()]
    if found:
        _print("'{}' found: channel {}, signal {} dBm".format(SSID, found[0][2], found[0][3]))
    else:
        _print("'{}' NOT found in a scan - only 2.4 GHz networks are visible; "
               "check the name (case matters)".format(SSID))

    _print("joining '{}' ...".format(SSID))
    sta.connect(SSID, PASSWORD)
    deadline = time.ticks_add(time.ticks_ms(), CONNECT_TIMEOUT_S * 1000)
    while not sta.isconnected() and time.ticks_diff(deadline, time.ticks_ms()) > 0:
        time.sleep_ms(250)
    if sta.isconnected():
        blink(GREEN_PIN, 3)
        return sta.ifconfig()[0], "wifi " + SSID
    reason = wifi_status_name(sta.status())
    sta.active(False)
    blink(RED_PIN, 3)
    raise OSError("could not join '{}': {}".format(SSID, reason))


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
        self.lines = Ring(BUFFER_LINES)        # allocated once: no big blocks later
        self.sticky = Ring(STICKY_LINES)
        self.buf = bytearray(512)              # every request is read into this
        try:
            self.page = memoryview(PAGE_HTML)  # type: ignore  # MicroPython: the page's own bytes, no copy
        except TypeError:
            self.page = PAGE_HTML.encode()     # other firmware: one copy, made now

    def start(self, mode):
        self.mode = mode
        self.run = time.ticks_ms()             # unique per run, also across re-Runs
        self.lines.clear()
        self.sticky.clear()
        self.next_mode = None
        self.stopping = False

    def log(self, line):
        seq = self.seq
        self.seq += 1
        self.lines.add(seq, line)
        parts = line.split(",")
        if len(parts) == 3 and any(parts[1].startswith(p) for p in STICKY):   # MicroPython: no tuple arg
            self.sticky.add(seq, line)

    def poll(self):
        """Answer whatever browser requests are waiting. Never blocks for long."""
        for _ in range(3):
            try:
                client, _ = self.server.accept()
            except OSError:
                return
            try:
                client.setblocking(True)
                client.settimeout(3)           # the 22 KB page needs time on a slow phone
                gc.collect()                   # tidy the heap before answering
                self.handle(client)
            except OSError:
                pass
            finally:
                client.close()

    def handle(self, client):
        # Read into the buffer made once at start: a new 1.5 KB block per
        # request failed once the heap was fragmented (MemoryError).
        n = client.readinto(self.buf)
        if not n:
            return
        raw = bytes(memoryview(self.buf)[:n])  # only what arrived (≤ 512 bytes)
        end = raw.find(b"\r\n")
        request = raw[:end if end >= 0 else n].decode()   # request line only
        parts = request.split(" ")
        target = parts[1] if len(parts) > 1 else "/"
        path, _, query = target.partition("?")
        args = {}
        for pair in query.split("&"):
            k, _, v = pair.partition("=")
            args[k] = v

        if path == "/":
            send(client, b"HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\n"
                         b"Cache-Control: no-store\r\nConnection: close\r\n\r\n")
            if not send(client, self.page):
                _print("# page not fully sent - reload the browser")
        elif path == "/data":
            self.send_data(client, int(args.get("since", "0") or 0))
        elif path == "/mode" and args.get("m") in MODES:
            self.next_mode = args["m"]
            self.reply(client, "ok")
        else:
            client.sendall(b"HTTP/1.1 404 Not Found\r\nConnection: close\r\n\r\n")

    def reply(self, client, body):
        send(client, b"HTTP/1.1 200 OK\r\nContent-Type: text/plain; charset=utf-8\r\n"
                     b"Cache-Control: no-store\r\nConnection: close\r\n\r\n")
        send(client, body.encode())

    def send_data(self, client, since):
        """Header line 'next_seq,mode,run,where', then every log line from since on.
        Sent in small pieces so no single big string has to be allocated."""
        out = []
        first = self.lines.first_seq(self.seq)
        last = self.sticky.collect(since, first, out, MAX_REPLY_LINES)
        last2 = self.lines.collect(since, self.seq, out, MAX_REPLY_LINES)
        if last2 is not None:
            last = last2
        nxt = last + 1 if last is not None and len(out) >= MAX_REPLY_LINES else self.seq
        send(client, b"HTTP/1.1 200 OK\r\nContent-Type: text/plain; charset=utf-8\r\n"
                     b"Cache-Control: no-store\r\nConnection: close\r\n\r\n")
        send(client, "{},{},{},{}\n".format(nxt, self.mode, self.run, self.where).encode())
        for i in range(0, len(out), 20):
            if not send(client, (("\n" if i else "") + "\n".join(out[i:i + 20])).encode()):
                return


def send(client, data):
    """Send all of data. On the ESP32 one send() can take only part of it, or fail
    with EAGAIN while the WiFi buffer is full - sendall() then silently cut the
    page short. Returns False if the browser stopped taking data."""
    mv = memoryview(data)
    deadline = time.ticks_add(time.ticks_ms(), SEND_TIMEOUT_MS)
    while mv:
        try:
            n = client.send(mv[:1024])
        except OSError as e:
            if e.args[0] not in (11, 110, 116):    # EAGAIN, ETIMEDOUT (both numberings)
                return False
            n = 0
        if n:
            mv = mv[n:]
        elif time.ticks_diff(deadline, time.ticks_ms()) <= 0:
            return False
        else:
            time.sleep_ms(5)
    return True


class Ring:
    """Fixed-size log buffer. Its lists are made once at start, so logging never
    needs a new big block of memory (a growing list did -> MemoryError)."""

    def __init__(self, size):
        self.size = size
        self.seqs = [0] * size
        self.text = [""] * size
        self.count = 0                         # lines ever added since clear()

    def clear(self):
        for i in range(self.size):
            self.text[i] = ""                  # let the old strings be freed
        self.count = 0

    def add(self, seq, line):
        i = self.count % self.size
        self.seqs[i] = seq
        self.text[i] = line
        self.count += 1

    def first_seq(self, default):
        """Seq of the oldest line still kept (default if empty)."""
        if not self.count:
            return default
        return self.seqs[self.count % self.size] if self.count > self.size else self.seqs[0]

    def collect(self, lo, hi, out, limit):
        """Append, oldest first, lines with lo <= seq < hi until out holds limit lines.
        Returns the seq of the last line appended, or None."""
        last = None
        for k in range(max(0, self.count - self.size), self.count):
            if len(out) >= limit:
                break
            i = k % self.size
            s = self.seqs[i]
            if lo <= s < hi:
                out.append(self.text[i])
                last = s
        return last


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
    _print("# running {}".format(mode))
    source = {"ruler": RULER_SRC, "assay": ASSAY_SRC, "scan": SCAN_SRC}[mode]
    gc.collect()                               # free the last mode before compiling the next
    try:
        exec(source, {"__name__": "__main__", "print": board_print})
    except KeyboardInterrupt:
        if not web.next_mode:
            raise                              # real Ctrl-C from USB
    finally:
        Pin(RED_PIN, Pin.OUT).value(0)
        Pin(GREEN_PIN, Pin.OUT).value(0)
        gc.collect()


def saved_mode():
    try:
        with open(MODE_FILE) as f:
            mode = f.read().strip()
    except OSError:
        return DEFAULT_MODE
    return mode if mode in MODES else DEFAULT_MODE


def main():
    global web
    ip, where = connect()
    web = Web(where)
    _print("")
    _print("dashboard on {}:  http://{}/".format(where, ip))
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


# =============================================================================
# ruler mode (sonar-distance.py)
# =============================================================================
RULER_SRC = r'''
TRIG_PIN = 17
ECHO_PIN = 18
PING_EVERY_MS = 100     # ≥60 ms so the last echo dies out before the next ping
ECHO_TIMEOUT_US = 30000 # ≈5 m round trip; longer than this means no echo came back
MIN_CM = 2              # the HC-SR04 can't see closer than ~2 cm
MAX_CM = 400            # ...or reliably further than ~4 m
SOUND_CM_PER_US = 0.0343

from machine import Pin, time_pulse_us
import time

trig = Pin(TRIG_PIN, Pin.OUT, value=0)
echo = Pin(ECHO_PIN, Pin.IN)

def ping_us():
    """Fire one ping and return the echo pulse width in µs (negative on timeout)."""
    trig.value(0)
    time.sleep_us(2)
    trig.value(1)
    time.sleep_us(10)
    trig.value(0)
    return time_pulse_us(echo, 1, ECHO_TIMEOUT_US)

def read_cm():
    """Return (distance_cm, None) for a good reading or (None, reason) for a bad one."""
    us = ping_us()
    if us == -2:
        return None, "no_echo_start"
    if us == -1:
        return None, "timeout"
    cm = us * SOUND_CM_PER_US / 2
    if cm < MIN_CM:
        return None, "too_close"
    if cm > MAX_CM:
        return None, "too_far"
    return cm, None

def main():
    print("timestamp_ms,sensor,value")
    good = bad = 0
    next_ping = time.ticks_ms()
    try:
        while True:
            now = time.ticks_ms()
            if time.ticks_diff(now, next_ping) < 0:
                time.sleep_ms(1)
                continue
            next_ping = time.ticks_add(next_ping, PING_EVERY_MS)

            cm, reason = read_cm()
            if cm is None:
                bad += 1
                print("{},rejected,{}".format(now, reason))
            else:
                good += 1
                print("{},distance_cm,{:.1f}".format(now, cm))
    except KeyboardInterrupt:
        total = good + bad
        print("# stopped: {} pings, {} good, {} rejected ({:.0f}%)".format(
            total, good, bad, 100 * bad / total if total else 0))

main()
'''


# =============================================================================
# assay mode (MVI.py)
# =============================================================================
ASSAY_SRC = r'''
TRIG_PIN = 17
ECHO_PIN = 18
RED_PIN = 5             # on while NEAR
GREEN_PIN = 6           # on while FAR
NEAR_CM = 15            # closer than this -> NEAR (red on)
FAR_CM = 17             # further than this -> FAR again (15 + 2 cm margin)
CONFIRM_N = 2           # good readings in a row needed to change state
PING_EVERY_MS = 100     # ≥60 ms so the last echo dies out before the next ping
ECHO_TIMEOUT_US = 30000 # ≈5 m round trip
ARENA_DEPTH_CM = 33.0
ARENA_MARGIN_CM = 3.0   # allows for sensor jitter and the calibration offset
MIN_CM = 2
MAX_CM = ARENA_DEPTH_CM + ARENA_MARGIN_CM
SOUND_CM_PER_US = 0.0343
PRINT_DISTANCE = True   # False -> only crossings, dwell and rejections
CALIB_N = 10            # good readings used for calibration
CALIB_CM = 20.0         # true distance of the calibration object (FAR side)
CALIB_MAX_OFFSET_CM = 5 # warn if the sensor is off by more than this
CALIB_TOL_CM = 5        # calibration readings further than this from CALIB_CM are rejected
MAX_JUMP_CM = 10        # bigger change between two pings = implausible (≈1 m/s at 100 ms)

from machine import Pin, time_pulse_us
import time

trig = Pin(TRIG_PIN, Pin.OUT, value=0)
echo = Pin(ECHO_PIN, Pin.IN)
red = Pin(RED_PIN, Pin.OUT, value=0)
green = Pin(GREEN_PIN, Pin.OUT, value=0)

UNKNOWN, FAR, NEAR = "unknown", "far", "near"

def ping_us():
    trig.value(0)
    time.sleep_us(2)
    trig.value(1)
    time.sleep_us(10)
    trig.value(0)
    return time_pulse_us(echo, 1, ECHO_TIMEOUT_US)

def read_cm():
    """Return (distance_cm, None) for a good reading or (None, reason) for a bad one."""
    us = ping_us()
    if us == -2:
        return None, "no_echo_start"
    if us == -1:
        return None, "timeout"
    cm = us * SOUND_CM_PER_US / 2
    if cm < MIN_CM:
        return None, "too_close"
    if cm > MAX_CM:
        return None, "too_far"
    return cm, None

def show(state):
    red.value(1 if state == NEAR else 0)
    green.value(1 if state == FAR else 0)

def led_self_test():
    """Blink red, then green, so you can see both are wired before logging starts."""
    for led in (red, green, red, green):
        led.value(1)
        time.sleep_ms(300)
        led.value(0)
        time.sleep_ms(150)

def calibrate():
    """Take CALIB_N good readings with the object at CALIB_CM; return the offset (cm)."""
    print("# calibrating: keep the object at {:.0f} cm".format(CALIB_CM))
    red.value(1)
    green.value(1)
    samples = []
    next_ping = time.ticks_ms()
    while len(samples) < CALIB_N:
        now = time.ticks_ms()
        if time.ticks_diff(now, next_ping) < 0:
            time.sleep_ms(1)
            continue
        next_ping = time.ticks_add(next_ping, PING_EVERY_MS)
        cm, reason = read_cm()
        if cm is None:
            print("{},rejected,{}".format(now, reason))
            continue
        if abs(cm - CALIB_CM) > CALIB_TOL_CM:
            print("{},rejected,calib_implausible".format(now))
            continue
        samples.append(cm)
        print("{},calib_raw_cm,{:.1f}".format(now, cm))
    red.value(0)
    green.value(0)

    s = sorted(samples)
    mid = len(s) // 2
    median = s[mid] if len(s) % 2 else (s[mid - 1] + s[mid]) / 2
    offset = median - CALIB_CM
    now = time.ticks_ms()
    print("{},calib_offset_cm,{:.2f}".format(now, offset))
    print("{},calib_spread_cm,{:.2f}".format(now, s[-1] - s[0]))
    if abs(offset) > CALIB_MAX_OFFSET_CM:
        print("# WARNING: offset {:.1f} cm is large - is the object really at {:.0f} cm?".format(
            offset, CALIB_CM))
    print("# calibration done, you can move the object")
    return offset

class JumpFilter:
    """Reject a reading that jumps more than MAX_JUMP_CM from the last accepted one,
    unless the next reading confirms the jump (then the object really moved)."""

    def __init__(self, start_cm=None):
        self.last = start_cm       # last accepted reading
        self.pending = None        # a rejected jump waiting to be confirmed

    def accept(self, cm):
        if self.last is None or abs(cm - self.last) <= MAX_JUMP_CM:
            ok = True
        elif self.pending is not None and abs(cm - self.pending) <= MAX_JUMP_CM:
            ok = True              # two readings agree on the new distance
        else:
            ok = False
        if ok:
            self.last = cm
            self.pending = None
        else:
            self.pending = cm
        return ok

class Boundary:
    def __init__(self):
        self.state = UNKNOWN
        self.streak = 0            # readings in a row that point to the other state
        self.near_since = 0
        self.approaches = 0
        self.dwells = []

    def target_for(self, cm):
        """Which state this reading argues for (None = inside the NEAR_CM..FAR_CM gap)."""
        if cm < NEAR_CM:
            return NEAR
        if cm > FAR_CM:
            return FAR
        return None

    def update(self, now, cm):
        target = self.target_for(cm)

        if self.state == UNKNOWN:
            if target is not None:
                self.state = target
                if target == NEAR:
                    self.near_since = now
                show(self.state)
                print("# start state: {}".format(self.state))
            return

        if target is None or target == self.state:
            self.streak = 0
            return

        self.streak += 1
        if self.streak < CONFIRM_N:
            return

        self.streak = 0
        self.state = target
        show(self.state)
        if target == NEAR:
            self.approaches += 1
            self.near_since = now
            print("{},crossing,1".format(now))
        else:
            dwell = time.ticks_diff(now, self.near_since)
            self.dwells.append(dwell)
            print("{},crossing,-1".format(now))
            print("{},dwell_ms,{}".format(now, dwell))

def main():
    led_self_test()
    print("timestamp_ms,sensor,value")
    offset = calibrate()
    boundary = Boundary()
    jumps = JumpFilter(CALIB_CM)   # the object is still at CALIB_CM right now
    good = bad = 0
    next_ping = time.ticks_ms()
    try:
        while True:
            now = time.ticks_ms()
            if time.ticks_diff(now, next_ping) < 0:
                time.sleep_ms(1)
                continue
            next_ping = time.ticks_add(next_ping, PING_EVERY_MS)

            cm, reason = read_cm()
            if cm is None:
                bad += 1
                print("{},rejected,{}".format(now, reason))
                continue  # a bad reading never changes the state
            cm -= offset
            if not jumps.accept(cm):
                bad += 1
                print("{},rejected,jump".format(now))
                continue
            good += 1
            if PRINT_DISTANCE:
                print("{},distance_cm,{:.1f}".format(now, cm))
            boundary.update(now, cm)
    except KeyboardInterrupt:
        pass
    finally:
        red.value(0)
        green.value(0)
        total = good + bad
        print("# stopped: {} pings, {} good, {} rejected ({:.0f}%)".format(
            total, good, bad, 100 * bad / total if total else 0))
        d = boundary.dwells
        print("# approaches: {}, withdrawals: {}".format(boundary.approaches, len(d)))
        if d:
            print("# dwell_ms min {} / max {} / mean {:.0f}".format(
                min(d), max(d), sum(d) / len(d)))

main()
'''


# =============================================================================
# scan mode (sonar-scan.py)
# =============================================================================
SCAN_SRC = r'''
TRIG_PIN = 17
ECHO_PIN = 18
RED_PIN = 5             # on while the target is NEAR
GREEN_PIN = 6           # on while FAR / no target
SERVO_PIN = 21
SCAN_FROM_DEG = 0
SCAN_TO_DEG = 180
STEP_DEG = 10
SETTLE_MS = 200         # wait after each step before pinging (arm stops shaking)
FIRST_MOVE_MS = 800     # first move can be the full range
PINGS_PER_ANGLE = 5
MIN_GOOD = 3            # fewer good pings than this -> nan for that angle
PING_GAP_MS = 60        # ≥60 ms so the last echo dies out before the next ping
ECHO_TIMEOUT_US = 30000 # ≈5 m round trip
MIN_CM = 2
SCAN_MAX_CM = 45        # arena diagonal from the sensor + margin
SOUND_CM_PER_US = 0.0343
BASELINE_SWEEPS = 2     # sweeps of the EMPTY arena used as the baseline
CHANGE_CM = 5           # this much closer than baseline -> changed (set from the spread)
NEAR_CM = 15            # target closer than this -> NEAR (red on)
FAR_CM = 17             # target further than this -> FAR again (15 + 2 cm margin)
MIN_PULSE_US = 500      # pulse width the servo reads as 0 degrees
MAX_PULSE_US = 2500     # pulse width the servo reads as 180 degrees
LOG_REJECTED = False    # True -> also log every single bad ping

from machine import Pin, PWM, time_pulse_us
import time

trig = Pin(TRIG_PIN, Pin.OUT, value=0)
echo = Pin(ECHO_PIN, Pin.IN)
red = Pin(RED_PIN, Pin.OUT, value=0)
green = Pin(GREEN_PIN, Pin.OUT, value=0)
servo = PWM(Pin(SERVO_PIN), freq=50)

NAN = float("nan")
FAR, NEAR = "far", "near"

def write_angle(angle):
    pulse_us = MIN_PULSE_US + (MAX_PULSE_US - MIN_PULSE_US) * angle / 180
    servo.duty_u16(int(pulse_us / 20000 * 65535))

def ping_us():
    trig.value(0)
    time.sleep_us(2)
    trig.value(1)
    time.sleep_us(10)
    trig.value(0)
    return time_pulse_us(echo, 1, ECHO_TIMEOUT_US)

def read_cm():
    """Return (distance_cm, None) for a good reading or (None, reason) for a bad one."""
    us = ping_us()
    if us == -2:
        return None, "no_echo_start"
    if us == -1:
        return None, "timeout"
    cm = us * SOUND_CM_PER_US / 2
    if cm < MIN_CM:
        return None, "too_close"
    if cm > SCAN_MAX_CM:
        return None, "too_far"
    return cm, None

def median(values):
    s = sorted(values)
    mid = len(s) // 2
    return s[mid] if len(s) % 2 else (s[mid - 1] + s[mid]) / 2

def is_nan(x):
    return x != x

def measure_angle():
    """Median of PINGS_PER_ANGLE pings at the current angle, or NAN if too few were good."""
    good = []
    for i in range(PINGS_PER_ANGLE):
        if i:
            time.sleep_ms(PING_GAP_MS)
        cm, reason = read_cm()
        if cm is None:
            if LOG_REJECTED:
                print("{},rejected,{}".format(time.ticks_ms(), reason))
        else:
            good.append(cm)
    return median(good) if len(good) >= MIN_GOOD else NAN

def is_changed(cm, base):
    if is_nan(cm):
        return False
    if is_nan(base):
        return True                # an echo where the empty arena had none
    return base - cm > CHANGE_CM

def show(state):
    red.value(1 if state == NEAR else 0)
    green.value(1 if state == FAR else 0)

def led_self_test():
    """Blink red, then green, so you can see both are wired before logging starts."""
    for led in (red, green, red, green):
        led.value(1)
        time.sleep_ms(300)
        led.value(0)
        time.sleep_ms(150)

class Boundary:
    """MVI.py's NEAR/FAR hysteresis, checked once per sweep on the target distance."""

    def __init__(self):
        self.state = FAR           # the arena is empty when the baseline ends
        self.near_since = 0
        self.near_angle = NAN
        self.approaches = 0
        self.dwells = []
        show(self.state)

    def update(self, now, cm, angle):
        if self.state == FAR and not is_nan(cm) and cm < NEAR_CM:
            self.state = NEAR
            self.approaches += 1
            self.near_since = now
            self.near_angle = angle
            print("{},crossing,1".format(now))
            print("{},crossing_angle,{}".format(now, angle))
        elif self.state == NEAR and (is_nan(cm) or cm > FAR_CM):
            self.state = FAR
            dwell = time.ticks_diff(now, self.near_since)
            self.dwells.append(dwell)
            out_angle = self.near_angle if is_nan(angle) else angle
            print("{},crossing,-1".format(now))
            print("{},crossing_angle,{}".format(now, out_angle))
            print("{},dwell_ms,{}".format(now, dwell))
        elif self.state == NEAR:
            self.near_angle = angle
        show(self.state)

def main():
    led_self_test()
    angles = list(range(SCAN_FROM_DEG, SCAN_TO_DEG + 1, STEP_DEG))
    print("timestamp_ms,sensor,value")
    print("# keep the arena EMPTY for the first {} sweeps (baseline)".format(BASELINE_SWEEPS))
    write_angle(angles[0])
    time.sleep_ms(FIRST_MOVE_MS)

    history = {a: [] for a in angles}   # baseline sweeps only
    baseline = None
    boundary = None
    sweep = 0
    flagged = {}                        # angle -> sweeps it was changed in
    try:
        while True:
            order = angles if sweep % 2 == 0 else angles[::-1]
            print("{},sweep,{}".format(time.ticks_ms(), sweep))
            target_cm, target_angle = NAN, NAN
            for angle in order:
                write_angle(angle)
                time.sleep_ms(SETTLE_MS)
                cm = measure_angle()
                now = time.ticks_ms()
                print("{},scan_{},{:.1f}".format(now, angle, cm))

                if baseline is None:
                    history[angle].append(cm)
                    continue
                if is_changed(cm, baseline[angle]):
                    flagged[angle] = flagged.get(angle, 0) + 1
                    print("{},changed,{}".format(now, angle))
                    if is_nan(target_cm) or cm < target_cm:
                        target_cm, target_angle = cm, angle

            sweep += 1
            now = time.ticks_ms()
            if baseline is None:
                if sweep == BASELINE_SWEEPS:
                    baseline = {}
                    for a in angles:
                        good = [x for x in history[a] if not is_nan(x)]
                        baseline[a] = median(good) if good else NAN
                        print("{},baseline_{},{:.1f}".format(now, a, baseline[a]))
                    boundary = Boundary()
                    print("# baseline done, you can place the target")
                continue
            print("{},target_angle,{}".format(now, target_angle))
            print("{},target_cm,{:.1f}".format(now, target_cm))
            boundary.update(now, target_cm, target_angle)
    except KeyboardInterrupt:
        pass
    finally:
        red.value(0)
        green.value(0)
        write_angle(90)
        time.sleep_ms(500)
        servo.deinit()
        print("# stopped after {} sweeps, parked at 90 degrees".format(sweep))
        if flagged:
            print("# changed angles (sweeps flagged): {}".format(
                ", ".join("{}={}".format(a, flagged[a]) for a in sorted(flagged))))
        if boundary:
            d = boundary.dwells
            print("# approaches: {}, withdrawals: {}".format(boundary.approaches, len(d)))

main()
'''


# =============================================================================
# the dashboard page
# =============================================================================
PAGE_HTML = r'''
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Group 7 Sonar</title>
<!-- Served by the ESP32 (demo-wifi.py). Self-contained: no internet needed. -->
<style>
:root {
--bg: #f6f5f2; --card: #ffffff; --ink: #1d1d22; --muted: #6b6b75; --line: #e3e1dc;
--near: #d64541; --far: #2e9e5b; --blue: #2f6fd0; --orange: #e8891c; --purple: #7a4fc9;
}
@media (prefers-color-scheme: dark) {
:root:not([data-theme="light"]) {
--bg: #15161a; --card: #1f2026; --ink: #ececf1; --muted: #9a9aa6; --line: #33343c;
}
}
* { box-sizing: border-box; }
html, body { overflow-x: hidden; }
body { margin: 0; background: var(--bg); color: var(--ink);
font: 15px/1.4 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
header { padding: 14px 16px 6px; display: flex; flex-wrap: wrap; gap: 8px 16px; align-items: baseline; }
h1 { font-size: 18px; margin: 0; }
#where { color: var(--muted); font-size: 13px; }
nav { display: flex; gap: 8px; padding: 6px 16px 10px; flex-wrap: wrap; }
button { font: inherit; border: 1px solid var(--line); background: var(--card); color: var(--ink);
padding: 8px 14px; border-radius: 8px; cursor: pointer; }
button.on { background: var(--ink); color: var(--bg); border-color: var(--ink); }
button:disabled { opacity: .5; cursor: default; }
main { padding: 0 16px 16px; display: grid; gap: 12px; grid-template-columns: minmax(0, 1fr); }
@media (min-width: 900px) { main.two { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); } }
.card { background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 12px; min-width: 0; }
.card h2 { font-size: 14px; margin: 0 0 6px; color: var(--muted); font-weight: 600; }
canvas { width: 100%; display: block; }
#headline { font-size: 20px; font-weight: 700; margin: 0 16px 8px; }
#status { color: var(--muted); font-size: 13px; padding: 0 16px 6px; min-height: 1.4em; }
#big { font-size: clamp(48px, 16vw, 110px); font-weight: 800; text-align: center; line-height: 1.1; }
#bigsub { text-align: center; color: var(--muted); }
.row { display: flex; gap: 8px; flex-wrap: wrap; justify-content: center; margin: 12px 0; }
table { border-collapse: collapse; margin: 0 auto; font-variant-numeric: tabular-nums; }
td, th { padding: 4px 10px; text-align: right; border-bottom: 1px solid var(--line); }
.pass { color: var(--far); font-weight: 700; } .fail { color: var(--near); font-weight: 700; }
footer { padding: 0 16px 20px; display: flex; gap: 8px; flex-wrap: wrap; align-items: center; color: var(--muted); font-size: 13px; }
input { font: inherit; padding: 7px 10px; border: 1px solid var(--line); border-radius: 8px;
background: var(--card); color: var(--ink); min-width: 0; flex: 1 1 220px; }
.hidden { display: none !important; }
</style>
</head>
<body>
<header><h1>Distance Assay and Sonar Map · Group 7</h1><span id="where">connecting ...</span></header>
<nav>
<button data-mode="ruler">1 · Ruler</button>
<button data-mode="assay">2 · Assay</button>
<button data-mode="scan">3 · Scan</button>
</nav>
<div id="headline"></div>
<div id="status"></div>
<main id="ruler" class="hidden">
<div class="card">
<h2>Ruler check · hold a flat target, then press its true distance</h2>
<div id="big">–</div>
<div id="bigsub"></div>
<div class="row">
<button data-true="10">at 10 cm</button><button data-true="20">at 20 cm</button><button data-true="40">at 40 cm</button>
</div>
<table id="marks"></table>
</div>
</main>
<main id="assay" class="two hidden">
<div class="card"><h2>Distance over time · 15 / 17 cm boundary</h2><canvas id="chart"></canvas></div>
<div class="card"><h2>Comfort room · grows with time spent NEAR</h2><canvas id="room"></canvas></div>
</main>
<main id="scan" class="two hidden">
<div class="card"><h2>Full sonar map</h2><canvas id="mapFull"></canvas></div>
<div class="card"><h2>Target only · empty room hidden · path across sweeps</h2><canvas id="mapTarget"></canvas></div>
</main>
<footer>
<input id="note" placeholder="note for this run: conditions, who, where">
<button id="download">Download CSV</button>
<span id="count"></span>
</footer>
<script>
"use strict";
const NEAR_CM = 15, FAR_CM = 17, SCAN_MAX_CM = 45, ASSAY_WINDOW_S = 30, PATH_LEN = 15;
const MOUSE = { sniff: 1.5, couch: 4, curl: 8, sleep: 15 };   // dwell (s) for each mouse stage
const RULER_TOL_CM = 1, RULER_WINDOW = 10, POLL_MS = 500, MAX_KEEP = 40000;
let since = 0, run = -1, mode = null, S = null, busy = false, started = null;
function fresh() {
return { log: [], dist: [], t0: null, now: 0, near: null, nearSince: null, approaches: 0,
lastDwell: null, best: null, marks: [], cur: {}, prev: {}, base: {}, changed: {},
changedPrev: {}, angle: null, path: [], targetAngle: NaN, sweep: -1, status: "" };
}
// ---------- data from the board ----------
function feed(line) {
S.log.push(line);
if (S.log.length > MAX_KEEP) S.log.splice(0, S.log.length - MAX_KEEP);
if (line.startsWith("#")) { S.status = line.slice(1).trim(); return; }
const p = line.split(",");
if (p.length !== 3) return;
const ts = parseInt(p[0], 10);
if (isNaN(ts)) return;
const k = p[1], v = p[2], num = parseFloat(v);
if (S.t0 === null) S.t0 = ts;
const t = (ts - S.t0) / 1000;
S.now = t;
if (k === "distance_cm") { S.dist.push([t, num]); if (S.dist.length > 3000) S.dist.splice(0, 1000); }
else if (k === "calib_raw_cm") S.status = "calibrating ... " + v + " cm";
else if (k === "crossing") {
S.near = v === "1";
if (S.near) { S.approaches++; S.nearSince = t; }
else { S.best = S.nearSince !== null ? stage(t - S.nearSince)[1] : null; S.nearSince = null; }
}
else if (k === "dwell_ms") S.lastDwell = num / 1000;
else if (k === "sweep") { S.sweep = num; S.prev = S.cur; S.cur = {}; S.changedPrev = S.changed; S.changed = {}; }
else if (k.startsWith("scan_")) { S.angle = +k.slice(5); S.cur[S.angle] = num; }
else if (k.startsWith("baseline_")) S.base[+k.slice(9)] = num;
else if (k === "changed") S.changed[+v] = S.cur[+v];
else if (k === "target_angle") S.targetAngle = num;
else if (k === "target_cm" && !isNaN(num)) { S.path.push([S.targetAngle, num]); if (S.path.length > PATH_LEN) S.path.shift(); }
}
async function poll() {
if (busy) return;
busy = true;
try {
const r = await fetch("/data?since=" + since, { cache: "no-store" });
const text = await r.text();
const lines = text.split("\n");
const h = lines.shift().split(",");
const newRun = parseInt(h[2], 10);
if (newRun !== run) { run = newRun; S = fresh(); started = new Date(); if (since > 0) { since = 0; busy = false; return poll(); } }
since = parseInt(h[0], 10);
setMode(h[1]);
document.getElementById("where").textContent = h.slice(3).join(",") + " · " + location.host;
for (const l of lines) if (l.trim()) feed(l.trim());
if (lines.length > 140) setTimeout(poll, 0);
} catch (e) {
document.getElementById("where").textContent = "board not answering - same WiFi?";
}
busy = false;
}
function setMode(m) {
if (m === mode) return;
mode = m;
for (const id of ["ruler", "assay", "scan"]) document.getElementById(id).classList.toggle("hidden", id !== m);
document.querySelectorAll("nav button").forEach(b => { b.classList.toggle("on", b.dataset.mode === m); b.disabled = false; });
}
document.querySelectorAll("nav button").forEach(b => b.onclick = async () => {
if (b.dataset.mode === mode) return;
document.querySelectorAll("nav button").forEach(x => x.disabled = true);
document.getElementById("status").textContent = "switching to " + b.dataset.mode + " ...";
try { await fetch("/mode?m=" + b.dataset.mode, { cache: "no-store" }); } catch (e) {}
});
document.querySelectorAll("[data-true]").forEach(b => b.onclick = () => {
const r = S.dist.slice(-RULER_WINDOW).map(p => p[1]);
if (!r.length) return;
S.marks.push([+b.dataset.true, median(r), Math.max(...r) - Math.min(...r)]);
});
document.getElementById("download").onclick = () => {
const d = started || new Date(), pad = n => String(n).padStart(2, "0");
const stamp = d.getFullYear() + pad(d.getMonth() + 1) + pad(d.getDate()) + "-" + pad(d.getHours()) + pad(d.getMinutes()) + pad(d.getSeconds());
const note = document.getElementById("note").value.replace(/\n/g, " ");
const head = "# " + mode + " · " + d.toISOString().slice(0, 16).replace("T", " ") + " · " + note + "\n";
const blob = new Blob([head + S.log.join("\n") + "\n"], { type: "text/csv" });
const a = document.createElement("a");
a.href = URL.createObjectURL(blob);
a.download = mode + "-" + stamp + ".csv";
a.click();
setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};
// ---------- helpers ----------
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const median = a => { const s = [...a].sort((x, y) => x - y), m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };
const lerp = (a, b, f) => a + (b - a) * Math.max(0, Math.min(1, f));
const mix = (c1, c2, f) => "rgb(" + c1.map((x, i) => Math.round(lerp(x, c2[i], f))).join(",") + ")";
function stage(d) {
if (d >= MOUSE.sleep) return [4, "asleep"];
if (d >= MOUSE.curl) return [3, "curled up"];
if (d >= MOUSE.couch) return [2, "on the couch"];
if (d >= MOUSE.sniff) return [1, "sniffing around"];
return [0, "peeking in"];
}
function prep(canvas, aspect) {
const w = canvas.clientWidth, h = Math.round(w * aspect), dpr = window.devicePixelRatio || 1;
if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) {
canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr); canvas.style.height = h + "px";
}
const c = canvas.getContext("2d");
c.setTransform(dpr, 0, 0, dpr, 0, 0);
c.clearRect(0, 0, w, h);
return [c, w, h];
}
function headline() {
const el = document.getElementById("headline");
if (mode === "ruler" || !S || S.near === null && mode === "assay") { el.textContent = ""; return; }
const zone = S.near ? "NEAR" : "FAR";
el.textContent = zone + "  ·  approaches " + S.approaches + (S.lastDwell !== null ? "  ·  last dwell " + S.lastDwell.toFixed(1) + " s" : "");
el.style.color = S.near ? css("--near") : css("--far");
}
// ---------- ruler ----------
function drawRuler() {
const r = S.dist.slice(-RULER_WINDOW).map(p => p[1]);
document.getElementById("big").textContent = r.length ? r[r.length - 1].toFixed(1) + " cm" : "–";
document.getElementById("bigsub").textContent = r.length ?
"median of last " + r.length + ": " + median(r).toFixed(1) + " cm · spread " + (Math.max(...r) - Math.min(...r)).toFixed(1) + " cm" : "";
const rows = S.marks.map(([t, m]) => {
const ok = Math.abs(m - t) <= RULER_TOL_CM;
return "<tr><td>" + t + " cm</td><td>" + m.toFixed(1) + "</td><td>" + (m - t >= 0 ? "+" : "") + (m - t).toFixed(1) +
"</td><td class='" + (ok ? "pass" : "fail") + "'>" + (ok ? "PASS" : "FAIL") + "</td></tr>";
});
document.getElementById("marks").innerHTML = rows.length ? "<tr><th>true</th><th>read</th><th>error</th><th>±1 cm</th></tr>" + rows.join("") : "";
}
// ---------- assay ----------
function drawChart() {
const [c, w, h] = prep(document.getElementById("chart"), 0.62);
const L = 38, R = 8, T = 8, B = 26, ymax = 40;
const now = S.now, x0 = now - ASSAY_WINDOW_S;
const X = t => L + (t - x0) / (ASSAY_WINDOW_S + 1) * (w - L - R), Y = cm => T + (1 - cm / ymax) * (h - T - B);
c.fillStyle = "rgba(214,69,65,0.08)"; c.fillRect(L, Y(NEAR_CM), w - L - R, Y(0) - Y(NEAR_CM));
c.strokeStyle = css("--line"); c.lineWidth = 1; c.fillStyle = css("--muted"); c.font = "11px sans-serif";
for (let cm = 0; cm <= ymax; cm += 10) { c.beginPath(); c.moveTo(L, Y(cm)); c.lineTo(w - R, Y(cm)); c.stroke(); c.fillText(cm, 8, Y(cm) + 4); }
for (let t = Math.ceil(x0 / 5) * 5; t <= now; t += 5) c.fillText(t + " s", X(t) - 10, h - 8);
c.setLineDash([5, 4]);
c.strokeStyle = css("--near"); c.beginPath(); c.moveTo(L, Y(NEAR_CM)); c.lineTo(w - R, Y(NEAR_CM)); c.stroke();
c.strokeStyle = css("--far"); c.beginPath(); c.moveTo(L, Y(FAR_CM)); c.lineTo(w - R, Y(FAR_CM)); c.stroke();
c.setLineDash([]);
const pts = S.dist.filter(p => p[0] >= x0);
if (pts.length) {
c.strokeStyle = css("--blue"); c.lineWidth = 2; c.beginPath();
pts.forEach(([t, cm], i) => i ? c.lineTo(X(t), Y(Math.min(cm, ymax))) : c.moveTo(X(t), Y(Math.min(cm, ymax))));
c.stroke();
const [t, cm] = pts[pts.length - 1];
c.fillStyle = css("--blue"); c.beginPath(); c.arc(X(t), Y(Math.min(cm, ymax)), 4, 0, 7); c.fill();
}
}
function ellipse(c, x, y, rx, ry, color) { c.fillStyle = color; c.beginPath(); c.ellipse(x, y, rx, ry, 0, 0, 7); c.fill(); }
function rrect(c, x, y, w, h, r, color) { c.fillStyle = color; c.beginPath(); c.roundRect ? c.roundRect(x, y, w, h, r) : c.rect(x, y, w, h); c.fill(); }
function drawMouse(c, u, x, y, pose, ph) {
// u = pixels per room unit; (x, y) = belly on the floor/seat, room units, y up
const P = (px, py) => [px * u, (6.6 - py) * u];
const fur = "#9e9ea8", pink = "#f5a8b8", ink = "#1a1a1f";
let body, head, eyeOpen = true, tail;
if (pose === "walk") {
const bob = 0.05 * Math.abs(Math.sin(ph * 8));
body = [x, y + 0.32 + bob, 0.52, 0.29]; head = [x + 0.58, y + 0.45 + bob];
tail = [[x - 0.5, y + 0.3], [x - 0.9, y + 0.5 + 0.1 * Math.sin(ph * 6)], [x - 1.25, y + 0.35]];
[-0.25, 0.25].forEach((dx, k) => { const lift = 0.06 * Math.max(0, Math.sin(ph * 8 + k * Math.PI)); ellipse(c, ...P(x + dx, y + 0.05 + lift), 0.11 * u, 0.05 * u, pink); });
} else if (pose === "peek") {
body = [x, y + 0.32, 0.45, 0.27]; head = [x + 0.52, y + 0.42 + 0.04 * Math.sin(ph * 3)];
tail = [[x - 0.45, y + 0.3], [x - 0.7, y + 0.15], [x - 0.95, y + 0.25]];
} else if (pose === "sit") {
body = [x, y + 0.42, 0.42, 0.4]; head = [x + 0.32, y + 0.95];
tail = [[x - 0.35, y + 0.15], [x - 0.75, y + 0.1], [x - 0.95, y + 0.4]];
} else {
const br = 0.015 * Math.sin(ph * (pose === "sleep" ? 1.5 : 3));
body = [x, y + 0.27, 0.58, 0.26 + br]; head = [x + 0.5, y + 0.28]; eyeOpen = pose === "curl";
tail = [[x - 0.5, y + 0.15], [x - 0.2, y - 0.02], [x + 0.3, y + 0.02]];
}
c.strokeStyle = pink; c.lineWidth = Math.max(2, 0.06 * u); c.lineCap = "round"; c.beginPath();
tail.forEach((p, i) => i ? c.lineTo(...P(...p)) : c.moveTo(...P(...p))); c.stroke();
ellipse(c, ...P(body[0], body[1]), body[2] * u, body[3] * u, fur);
const [hx, hy] = head;
ellipse(c, ...P(hx - 0.08, hy + 0.24), 0.16 * u, 0.16 * u, fur);
ellipse(c, ...P(hx - 0.08, hy + 0.24), 0.09 * u, 0.09 * u, pink);
ellipse(c, ...P(hx, hy), 0.25 * u, 0.25 * u, fur);
ellipse(c, ...P(hx + 0.24, hy - 0.04), 0.055 * u, 0.055 * u, pink);
if (eyeOpen) ellipse(c, ...P(hx + 0.08, hy + 0.05), 0.045 * u, 0.045 * u, ink);
else { c.strokeStyle = ink; c.lineWidth = 1.5; c.beginPath(); c.moveTo(...P(hx + 0.03, hy + 0.04)); c.lineTo(...P(hx + 0.13, hy + 0.03)); c.stroke(); }
c.strokeStyle = "#666"; c.lineWidth = 0.7;
for (const dy of [-0.04, 0.08]) { c.beginPath(); c.moveTo(...P(hx + 0.25, hy - 0.04)); c.lineTo(...P(hx + 0.48, hy - 0.04 + dy)); c.stroke(); }
if (pose === "sleep") { const [bx, by] = P(x - 0.62, y + 0.34); rrect(c, bx, by, 0.95 * u, 0.32 * u, 0.08 * u, "#7399d9"); }
}
function drawRoom() {
const [c, w, h] = prep(document.getElementById("room"), 0.66);
const u = w / 10, P = (x, y) => [x * u, (6.6 - y) * u];
const R = (x, y, rw, rh, col) => { c.fillStyle = col; const [px, py] = P(x, y + rh); c.fillRect(px, py, rw * u, rh * u); };
const RR = (x, y, rw, rh, col) => { const [px, py] = P(x, y + rh); rrect(c, px, py, rw * u, rh * u, 0.12 * u, col); };
const ph = performance.now() / 1000;
const near = S.near === true && S.nearSince !== null;
const dwell = near ? S.now - S.nearSince : 0;
const [st, label] = near ? stage(dwell) : [null, null];
const night = near ? Math.max(0, Math.min(1, (dwell - MOUSE.curl) / (MOUSE.sleep - MOUSE.curl))) : 0;
R(0, 1.2, 10, 4.6, mix([252, 242, 217], [41, 46, 82], night));
R(0, 0.6, 10, 0.6, mix([184, 133, 92], [77, 56, 46], night));
R(0.2, 1.2, 1.1, 2.6, "#59381f"); R(0.3, 1.2, 0.9, 2.5, "#140f0c");
R(2.2, 3.4, 2.0, 1.6, mix([158, 209, 250], [13, 18, 51], night));
c.strokeStyle = "#fff"; c.lineWidth = 0.08 * u; { const [px, py] = P(2.2, 5.0); c.strokeRect(px, py, 2 * u, 1.6 * u); }
c.beginPath(); c.moveTo(...P(3.2, 3.4)); c.lineTo(...P(3.2, 5.0)); c.stroke();
if (night < 0.5) { c.globalAlpha = 1 - 2 * night; ellipse(c, ...P(2.8, 4.5), 0.28 * u, 0.28 * u, "#ffd933"); }
else {
c.globalAlpha = 2 * night - 1; ellipse(c, ...P(3.7, 4.55), 0.25 * u, 0.25 * u, "#f2f2d9");
c.fillStyle = "#fff"; c.font = (0.25 * u) + "px sans-serif";
for (const [sx, sy] of [[2.5, 4.6], [2.85, 3.7], [3.5, 3.6]]) c.fillText("✦", ...P(sx, sy));
}
c.globalAlpha = 1;
c.strokeStyle = "#444"; c.lineWidth = 2; c.beginPath(); c.moveTo(...P(9.45, 1.2)); c.lineTo(...P(9.45, 3.9)); c.stroke();
RR(9.05, 3.9, 0.8, 0.5, night > 0.4 ? "#ffe080" : "#d9ccb3");
if (night > 0.4) { c.globalAlpha = 0.14 * night; ellipse(c, ...P(9.45, 3.6), 1.3 * u, 1.3 * u, "#ffe680"); c.globalAlpha = 1; }
RR(5.0, 2.1, 3.8, 1.4, "#993d42"); RR(5.0, 1.3, 3.8, 0.8, "#c75454");
RR(4.6, 1.3, 0.45, 1.5, "#993d42"); RR(8.75, 1.3, 0.45, 1.5, "#993d42");
R(5.1, 1.0, 0.15, 0.3, "#333"); R(8.55, 1.0, 0.15, 0.3, "#333");
if (st !== null && st >= 3) RR(7.5, 2.25, 0.9, 0.45, "#f2ebd9");
c.textAlign = "center"; c.fillStyle = css("--ink");
if (st === null) {
c.font = (0.3 * u) + "px sans-serif";
c.fillText(S.lastDwell !== null ? "last visit " + S.lastDwell.toFixed(1) + " s · got as far as: " + (S.best || "-") : "room empty · waiting for a visitor", ...P(5, 6.0));
} else {
if (st === 0) drawMouse(c, u, 1.0, 1.2, "peek", ph);
else if (st === 1) {
const f = (dwell - MOUSE.sniff) / (MOUSE.couch - MOUSE.sniff), mx = lerp(1.2, 4.0, f);
drawMouse(c, u, mx, 1.2, "walk", ph);
if (Math.floor(ph * 2) % 2) { c.font = (0.4 * u) + "px sans-serif"; c.fillStyle = "#555"; c.fillText("?", ...P(mx + 0.6, 2.3)); }
} else if (st === 2) drawMouse(c, u, 6.3, 2.2, "sit", ph);
else drawMouse(c, u, 6.6, 2.2, st === 3 ? "curl" : "sleep", ph);
if (st === 4) for (let k = 0; k < 3; k++) {
const rise = (ph * 0.6 + k / 3) % 1;
c.globalAlpha = 1 - rise; c.fillStyle = "#fff"; c.font = "bold " + ((0.28 + 0.3 * rise) * u) + "px sans-serif";
c.fillText("z", ...P(7.3 + 0.6 * rise, 2.9 + 1.4 * rise));
}
c.globalAlpha = 1; c.fillStyle = css("--ink"); c.font = "bold " + (0.36 * u) + "px sans-serif";
c.fillText(label + " · " + dwell.toFixed(1) + " s", ...P(5, 6.0));
}
const comfort = st !== null ? Math.min(1, dwell / MOUSE.sleep) : 0;
R(1, 0.12, 8, 0.28, "#ddd");
R(1, 0.12, 8 * comfort, 0.28, mix([242, 153, 51], [115, 89, 217], comfort));
c.font = (0.24 * u) + "px sans-serif"; c.fillStyle = css("--muted");
c.textAlign = "right"; c.fillText("comfort", ...P(0.9, 0.17));
c.textAlign = "left"; c.fillText(Math.round(100 * comfort) + "%", ...P(9.1, 0.17));
c.textAlign = "start";
}
// ---------- scan ----------
function polarFrame(canvas) {
const [c, w, h] = prep(canvas, 0.62);
const cx = w / 2, cy = h - 22, r = Math.min(w / 2 - 34, h - 40);
const pt = (deg, cm) => [cx + Math.cos(deg * Math.PI / 180) * cm / SCAN_MAX_CM * r, cy - Math.sin(deg * Math.PI / 180) * cm / SCAN_MAX_CM * r];
c.strokeStyle = css("--line"); c.fillStyle = css("--muted"); c.font = "11px sans-serif"; c.lineWidth = 1;
for (let cm = 10; cm <= 40; cm += 10) { c.beginPath(); c.arc(cx, cy, cm / SCAN_MAX_CM * r, Math.PI, 2 * Math.PI); c.stroke(); c.fillText(cm, cx + cm / SCAN_MAX_CM * r - 6, cy + 14); }
for (let a = 0; a <= 180; a += 30) { c.beginPath(); c.moveTo(cx, cy); c.lineTo(...pt(a, SCAN_MAX_CM)); c.stroke(); const [lx, ly] = pt(a, SCAN_MAX_CM + 4); c.textAlign = "center"; c.fillText(a + "°", lx, ly + 4); c.textAlign = "start"; }
return { c, cx, cy, r, pt };
}
function dots(f, obj, color, size, alpha) {
f.c.globalAlpha = alpha; f.c.fillStyle = color;
for (const [a, cm] of Object.entries(obj)) if (!isNaN(cm)) { f.c.beginPath(); f.c.arc(...f.pt(+a, cm), size, 0, 7); f.c.fill(); }
f.c.globalAlpha = 1;
}
function drawScan() {
const f = polarFrame(document.getElementById("mapFull"));
const base = Object.entries(S.base).filter(([, cm]) => !isNaN(cm)).sort((x, y) => x[0] - y[0]);
if (base.length) {
f.c.strokeStyle = "#999"; f.c.lineWidth = 2; f.c.beginPath();
base.forEach(([a, cm], i) => i ? f.c.lineTo(...f.pt(+a, cm)) : f.c.moveTo(...f.pt(+a, cm))); f.c.stroke();
}
dots(f, S.prev, css("--blue"), 3, 0.3);
dots(f, S.cur, css("--blue"), 5, 1);
if (S.angle !== null) { f.c.strokeStyle = css("--orange"); f.c.lineWidth = 1.5; f.c.beginPath(); f.c.moveTo(f.cx, f.cy); f.c.lineTo(...f.pt(S.angle, SCAN_MAX_CM)); f.c.stroke(); }
f.c.fillStyle = css("--muted"); f.c.fillText("sweep " + Math.max(S.sweep, 0) + (base.length ? "" : " · baseline: keep the arena empty"), 6, 14);
const g = polarFrame(document.getElementById("mapTarget"));
g.c.fillStyle = "rgba(214,69,65,0.08)"; g.c.beginPath(); g.c.moveTo(g.cx, g.cy); g.c.arc(g.cx, g.cy, NEAR_CM / SCAN_MAX_CM * g.r, Math.PI, 2 * Math.PI); g.c.fill();
g.c.setLineDash([5, 4]); g.c.lineWidth = 1.5;
g.c.strokeStyle = css("--near"); g.c.beginPath(); g.c.arc(g.cx, g.cy, NEAR_CM / SCAN_MAX_CM * g.r, Math.PI, 2 * Math.PI); g.c.stroke();
g.c.strokeStyle = css("--far"); g.c.beginPath(); g.c.arc(g.cx, g.cy, FAR_CM / SCAN_MAX_CM * g.r, Math.PI, 2 * Math.PI); g.c.stroke();
g.c.setLineDash([]);
dots(g, S.changedPrev, css("--orange"), 5, 0.3);
dots(g, S.changed, css("--orange"), 7, 1);
if (S.path.length) {
g.c.strokeStyle = css("--purple"); g.c.globalAlpha = 0.5; g.c.lineWidth = 1.5; g.c.beginPath();
S.path.forEach(([a, cm], i) => i ? g.c.lineTo(...g.pt(a, cm)) : g.c.moveTo(...g.pt(a, cm))); g.c.stroke();
S.path.forEach(([a, cm], i) => { g.c.globalAlpha = 0.25 + 0.75 * (i + 1) / S.path.length; g.c.fillStyle = css("--purple"); g.c.beginPath(); g.c.arc(...g.pt(a, cm), 5, 0, 7); g.c.fill(); });
g.c.globalAlpha = 1;
}
}
// ---------- loop ----------
function frame() {
if (S && mode) {
document.getElementById("status").textContent = S.status;
document.getElementById("count").textContent = S.log.length + " lines this run";
headline();
if (mode === "ruler") drawRuler();
else if (mode === "assay") { drawChart(); drawRoom(); }
else if (mode === "scan") drawScan();
}
requestAnimationFrame(frame);
}
S = fresh();
document.getElementById("where").textContent = "page loaded, waiting for data ...";
poll(); setInterval(poll, POLL_MS);
requestAnimationFrame(frame);
</script>
</body>
</html>
'''


main()
