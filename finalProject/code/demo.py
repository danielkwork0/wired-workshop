# demo.py  -  Final project (Group 7) · the one script to run for the demo  ·  runs on the LAPTOP
# =============================================================================
# WHAT IT DOES
#   One entry point for the whole instrument. Pick a mode; demo.py sends the
#   matching board script to the ESP32 over USB (no Thonny, nothing saved on
#   the board), shows it live, saves the run and analyses it when you close
#   the window.
#
#     1 ruler   sonar-distance.py   live distance, big number. Hold a flat target
#                                   at 10 / 20 / 40 cm and press 1 / 2 / 4 in the
#                                   window: the median of the last readings is
#                                   compared with the true distance (±1 cm test).
#     2 assay   MVI.py              distance over time, 20/25 cm boundary, NEAR/FAR,
#                                   approach count. Start with the target at 30 cm
#                                   (calibration). Then 10 hand approaches.
#     3 scan    sonar-scan.py       servo sweep: full sonar map + target-only map
#                                   with its path. Arena EMPTY for the first 2 sweeps.
#
#   Close the window to stop. The board gets Ctrl-C (servo parks at 90°), its
#   summary is printed, and for assay / scan analyze.py prints the per-visit
#   table and saves the figure next to the log.
#
# USAGE
#   python3 demo.py                       asks for the mode and a one-line note
#   python3 demo.py scan                  mode given, port found automatically
#   python3 demo.py assay --port /dev/cu.usbmodem1101
#   python3 demo.py scan --replay runs/scan-....csv     replay a saved run, no board
#
#   Logs go to runs/<mode>-<date>-<time>.csv, with the note as the first line
#   ("what you did": conditions, who, where).
#
#   Close Thonny (or any serial monitor) first: only one program can hold the port.
#
# NEEDS
#   python3 with matplotlib and pyserial  (pip install matplotlib pyserial)
#   sonar-distance.py, MVI.py, sonar-scan.py, analyze.py, dashboard.py in this folder
# =============================================================================

import argparse
import glob
import math
import os
import statistics
import sys
import threading
import time

import analyze
import dashboard

HERE = os.path.dirname(os.path.abspath(__file__))
MODES = {
    "ruler": "sonar-distance.py",
    "assay": "MVI.py",
    "scan": "sonar-scan.py",
}
RULER_KEYS = {"1": 10, "2": 20, "4": 40}   # key pressed -> true distance (cm)
RULER_TOL_CM = 1.0
RULER_WINDOW = 10       # readings in the ruler median
ASSAY_WINDOW_S = 30     # seconds of distance shown in the assay view
BAUD = 115200


# --- board link (MicroPython raw REPL, the same protocol mpremote uses) -------

def board_source(mode):
    """The board script without its full-line comments, so less goes over USB."""
    with open(os.path.join(HERE, MODES[mode])) as f:
        lines = [l for l in f if not l.lstrip().startswith("#")]
    return "".join(lines)


def find_port():
    ports = sorted(glob.glob("/dev/cu.usbmodem*") + glob.glob("/dev/cu.usbserial*")
                   + glob.glob("/dev/cu.wchusbserial*") + glob.glob("/dev/cu.SLAB*"))
    if not ports:
        sys.exit("no ESP32 found - plug it in (ls /dev/cu.usb*), or pass --port")
    if len(ports) > 1:
        print("several ports, using {} (pass --port to choose): {}".format(
            ports[0], ", ".join(ports)))
    return ports[0]


def read_until(ser, marker, timeout):
    buf = b""
    deadline = time.time() + timeout
    while marker not in buf:
        if time.time() > deadline:
            raise RuntimeError("board did not answer (got {!r})".format(buf[-80:]))
        buf += ser.read(64)
    return buf


def start_board(port, mode):
    import serial
    try:
        ser = serial.Serial(port, BAUD, timeout=0.1)
    except serial.SerialException as e:
        sys.exit("can't open {}: {}\nis Thonny still connected?".format(port, e))
    ser.write(b"\r\x03\x03")             # stop whatever is running (main.py too)
    time.sleep(0.3)
    ser.reset_input_buffer()
    ser.write(b"\r\x01")                 # raw REPL
    read_until(ser, b"raw REPL; CTRL-B to exit\r\n>", 5)
    code = board_source(mode).encode()
    for i in range(0, len(code), 256):
        ser.write(code[i:i + 256])
        time.sleep(0.01)
    ser.write(b"\x04")                   # run it
    first = read_until(ser, b"OK", 5)
    return ser, first.split(b"OK", 1)[1]


def read_board(ser, first, on_line, stop):
    """Feed every line from the board to on_line until stop is set and the script ends."""
    # raw REPL output: <stdout> \x04 <traceback, if any> \x04 >
    buf = first
    ends = 0
    stopping_since = None
    while True:
        if stop.is_set() and stopping_since is None:
            ser.write(b"\x03")           # Ctrl-C: the script cleans up and prints its summary
            stopping_since = time.time()
        buf += ser.read(256)
        while b"\n" in buf or b"\x04" in buf:
            n, e = buf.find(b"\n"), buf.find(b"\x04")
            if e >= 0 and (n < 0 or e < n):
                raw, buf = buf[:e], buf[e + 1:]
                ends += 1
            else:
                raw, buf = buf[:n], buf[n + 1:]
            line = raw.decode("utf-8", "replace").strip("\r")
            if line:
                on_line(line)
        if ends >= 2:
            break
        if stopping_since and time.time() - stopping_since > 5:
            break
    ser.write(b"\x02")                   # back to the normal REPL
    ser.close()


def read_replay(path, on_line, stop):
    with open(path) as f:
        for line in f:
            if stop.is_set():
                return
            on_line(line.rstrip("\n"))
            time.sleep(1 / dashboard.REPLAY_ROWS_PER_S)
    on_line("# replay finished - close the window")


# --- live views ----------------------------------------------------------------

class Series:
    """Distance readings and boundary state, for the ruler and assay views."""

    def __init__(self):
        self.lock = threading.Lock()
        self.points = []           # (t_s, cm)
        self.t0 = None
        self.near = None
        self.approaches = 0
        self.last_dwell = None
        self.status = "waiting for the board ..."

    def feed(self, line):
        if line.startswith("#"):
            self.status = line[1:].strip()
            return
        parts = line.split(",")
        if len(parts) != 3:
            return
        try:
            ts = int(parts[0])
        except ValueError:
            return
        sensor, value = parts[1], parts[2]
        with self.lock:
            if self.t0 is None:
                self.t0 = ts
            t = (ts - self.t0) / 1000
            if sensor == "distance_cm":
                self.points.append((t, float(value)))
            elif sensor == "calib_raw_cm":
                self.status = "calibrating ... {} cm".format(value)
            elif sensor == "crossing":
                self.near = value == "1"
                if self.near:
                    self.approaches += 1
            elif sensor == "dwell_ms":
                self.last_dwell = int(value) / 1000


def ruler_view(fig, series, marks):
    ax = fig.add_subplot(1, 1, 1)
    ax.axis("off")
    big = ax.text(0.5, 0.62, "", ha="center", va="center", fontsize=90, weight="bold")
    sub = ax.text(0.5, 0.40, "", ha="center", va="center", fontsize=16, color="0.35")
    table = ax.text(0.5, 0.18, "", ha="center", va="top", fontsize=14, family="monospace")
    status = fig.text(0.5, 0.03, "", ha="center", color="0.3")
    ax.text(0.5, 0.95, "hold a flat target at 10 / 20 / 40 cm, then press 1 / 2 / 4",
            ha="center", fontsize=13)

    def recent():
        with series.lock:
            return [cm for _, cm in series.points[-RULER_WINDOW:]]

    def on_key(event):
        if event.key not in RULER_KEYS:
            return
        r = recent()
        if not r:
            return
        true_cm = RULER_KEYS[event.key]
        med = statistics.median(r)
        marks.append((true_cm, med, max(r) - min(r)))
        print("ruler {} cm: median {:.1f} cm, error {:+.1f} cm, spread {:.1f} cm  {}".format(
            true_cm, med, med - true_cm, max(r) - min(r),
            "PASS" if abs(med - true_cm) <= RULER_TOL_CM else "FAIL"))

    fig.canvas.mpl_connect("key_press_event", on_key)

    def draw(_):
        r = recent()
        if r:
            big.set_text("{:.1f} cm".format(r[-1]))
            sub.set_text("median of last {}: {:.1f} cm   spread {:.1f} cm".format(
                len(r), statistics.median(r), max(r) - min(r)))
        rows = ["{:>5} cm  read {:5.1f}  error {:+.1f}  {}".format(
            t, m, m - t, "PASS" if abs(m - t) <= RULER_TOL_CM else "FAIL")
            for t, m, _ in marks]
        table.set_text("\n".join(rows))
        status.set_text(series.status)

    return draw


def assay_view(fig, series):
    ax = fig.add_subplot(1, 1, 1)
    status = fig.text(0.5, 0.01, "", ha="center", color="0.3")

    def draw(_):
        with series.lock:
            pts = list(series.points)
            near, n, dwell = series.near, series.approaches, series.last_dwell
        ax.clear()
        now = pts[-1][0] if pts else 0
        pts = [p for p in pts if p[0] >= now - ASSAY_WINDOW_S]
        zone = "NEAR" if near else "FAR"
        ax.axhspan(0, analyze.NEAR_CM, color="tab:red", alpha=0.08)
        ax.axhline(analyze.NEAR_CM, color="tab:red", ls="--", lw=1)
        ax.axhline(analyze.FAR_CM, color="tab:green", ls="--", lw=1)
        if pts:
            ax.plot([p[0] for p in pts], [p[1] for p in pts], color="tab:blue", lw=1.5)
            ax.plot(pts[-1][0], pts[-1][1], "o", color="tab:blue")
        ax.set_xlim(now - ASSAY_WINDOW_S, now + 1)
        ax.set_ylim(0, 40)
        ax.set_xlabel("time (s)")
        ax.set_ylabel("distance (cm)")
        ax.set_title("{}   ·   approaches {}{}".format(
            zone if near is not None else "-", n,
            "   ·   last dwell {:.1f} s".format(dwell) if dwell is not None else ""),
            fontsize=16, color="tab:red" if near else "tab:green")
        status.set_text(series.status)

    return draw


# --- main ----------------------------------------------------------------------

def ask_mode():
    print("modes:  1 ruler   2 assay   3 scan")
    choice = input("mode: ").strip().lower()
    by_number = dict(zip("123", MODES))
    mode = by_number.get(choice, choice)
    if mode not in MODES:
        sys.exit("unknown mode {!r}".format(choice))
    return mode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", nargs="?", choices=list(MODES))
    ap.add_argument("--port", help="board serial port (default: found automatically)")
    ap.add_argument("--replay", help="play back a saved log instead of using the board")
    ap.add_argument("--note", help="one line: what you did (conditions, who, where)")
    args = ap.parse_args()

    mode = args.mode or ask_mode()
    log_path = None
    if not args.replay:
        note = args.note if args.note is not None else input("note (what you did): ").strip()
        os.makedirs(os.path.join(HERE, "runs"), exist_ok=True)
        log_path = os.path.join(HERE, "runs", "{}-{}.csv".format(
            mode, time.strftime("%Y%m%d-%H%M%S")))
        log = open(log_path, "w")
        log.write("# {} · {} · {}\n".format(mode, time.strftime("%Y-%m-%d %H:%M"), note))
        port = args.port or find_port()
        print("{}: sending {} to the board on {} ...".format(mode, MODES[mode], port))
        ser, first = start_board(port, mode)
    else:
        log = None

    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation

    if mode == "scan":
        state = dashboard.State()
    else:
        state = Series()
    marks = []

    def on_line(line):
        if not line:
            return
        if log:
            log.write(line + "\n")
            log.flush()
        if line.startswith("#") or "Traceback" in line or "Error" in line:
            print(line)
        state.feed(line)

    stop = threading.Event()
    if args.replay:
        reader = threading.Thread(target=read_replay, args=(args.replay, on_line, stop))
    else:
        reader = threading.Thread(target=read_board, args=(ser, first, on_line, stop))
    reader.daemon = True
    reader.start()

    fig = plt.figure(figsize=(13, 6) if mode == "scan" else (11, 6))
    fig.canvas.manager.set_window_title("Group 7 · Distance Assay and Sonar Map · {}".format(mode))
    if mode == "scan":
        draw = dashboard.scan_view(fig, state)
    elif mode == "assay":
        draw = assay_view(fig, state)
    else:
        draw = ruler_view(fig, state, marks)
    anim = FuncAnimation(fig, draw, interval=250, cache_frame_data=False)
    plt.show()

    print("stopping ...")
    stop.set()
    reader.join(timeout=8)
    del anim
    if log:
        log.close()
        print("log saved: {}".format(log_path))

    source = log_path or args.replay
    if mode == "ruler":
        if marks:
            ok = sum(abs(m - t) <= RULER_TOL_CM for t, m, _ in marks)
            print("ruler check: {}/{} within ±{:.0f} cm".format(ok, len(marks), RULER_TOL_CM))
    else:
        plt.close("all")
        analyze.analyze(source, show=True)


if __name__ == "__main__":
    main()
