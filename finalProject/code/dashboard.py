# dashboard.py  -  Final project (Group 7) · step 5 (M5)  ·  runs on the LAPTOP, not the board
# =============================================================================
# WHAT IT DOES
#   Live dashboard for sonar-scan.py: two sonar maps side by side, redrawn as
#   the servo sweeps.
#
#     left   full sonar map: every angle's distance this sweep (blue), the
#            previous sweep (faded), the empty-arena baseline (grey line) and
#            the servo's current direction.
#     right  the same space with the empty room hidden: only angles flagged
#            as changed are drawn, and the target position from each sweep is
#            joined into a path, newest brightest. The 20/25 cm boundary is
#            drawn as two arcs; the title shows NEAR/FAR, approaches and the
#            last dwell.
#
#   Every line from the board is also written to a CSV file, so the run is
#   saved off the board for analyze.py.
#
# USAGE
#   1. Save sonar-scan.py on the board as main.py (Thonny: File > Save as >
#      MicroPython device > main.py), then CLOSE Thonny so the port is free.
#   2. python3 dashboard.py --port /dev/cu.usbmodem1101 --save run1.csv
#      (find the port with:  ls /dev/cu.usbmodem*)
#      The dashboard soft-resets the board so main.py starts from the
#      beginning: keep the arena empty for the baseline sweeps.
#   3. Close the window to stop. The board is interrupted and the servo parks.
#
#   Replay a saved run without the board:
#      python3 dashboard.py --replay run1.csv
#
# NEEDS
#   python3 with matplotlib and pyserial  (pip install matplotlib pyserial)
# =============================================================================

import argparse
import math
import threading
import time

NEAR_CM = 20            # must match sonar-scan.py
FAR_CM = 25
MAX_CM = 45             # SCAN_MAX_CM in sonar-scan.py
PATH_LEN = 15           # sweeps of target path kept on the right map
REPLAY_ROWS_PER_S = 40


class State:
    def __init__(self):
        self.lock = threading.Lock()
        self.sweep = -1
        self.current = {}              # angle -> cm, this sweep
        self.previous = {}             # angle -> cm, last sweep
        self.baseline = {}
        self.changed = {}              # angle -> cm, this sweep
        self.changed_prev = {}
        self.angle = None              # where the servo points now
        self._target_angle = math.nan
        self.path = []                 # (angle, cm) per sweep with a target
        self.near = False
        self.approaches = 0
        self.last_dwell = None
        self.status = "waiting for the board ..."

    def feed(self, line):
        line = line.strip()
        if line.startswith("#"):
            self.status = line[1:].strip()
            return
        parts = line.split(",")
        if len(parts) != 3:
            return
        try:
            int(parts[0])
        except ValueError:
            return
        sensor, value = parts[1], parts[2]
        with self.lock:
            if sensor == "sweep":
                self.sweep = int(value)
                self.previous, self.current = self.current, {}
                self.changed_prev, self.changed = self.changed, {}
            elif sensor.startswith("scan_"):
                self.angle = int(sensor[5:])
                self.current[self.angle] = num(value)
            elif sensor.startswith("baseline_"):
                self.baseline[int(sensor[9:])] = num(value)
            elif sensor == "changed":
                a = int(value)
                self.changed[a] = self.current.get(a, math.nan)
            elif sensor == "target_angle":
                self._target_angle = num(value)
            elif sensor == "target_cm":
                cm = num(value)
                if not math.isnan(cm):
                    self.path.append((self._target_angle, cm))
                    del self.path[:-PATH_LEN]
            elif sensor == "crossing":
                self.near = value == "1"
                if self.near:
                    self.approaches += 1
            elif sensor == "dwell_ms":
                self.last_dwell = int(value) / 1000


def num(value):
    try:
        return float(value)
    except ValueError:
        return math.nan


def read_serial(port, state, save, stop):
    import serial
    ser = serial.Serial(port, 115200, timeout=0.2)
    ser.write(b"\x03\x03")             # Ctrl-C: stop whatever is running
    time.sleep(0.2)
    ser.write(b"\x04")                 # Ctrl-D: soft reset, main.py starts fresh
    buf = b""
    try:
        while not stop.is_set():
            buf += ser.read(256)
            while b"\n" in buf:
                raw, buf = buf.split(b"\n", 1)
                line = raw.decode("utf-8", "replace").rstrip("\r")
                if save:
                    save.write(line + "\n")
                    save.flush()
                state.feed(line)
    finally:
        ser.write(b"\x03")             # Ctrl-C: board parks the servo and stops
        time.sleep(0.3)
        ser.close()


def read_replay(path, state, stop):
    with open(path) as f:
        for line in f:
            if stop.is_set():
                return
            state.feed(line)
            time.sleep(1 / REPLAY_ROWS_PER_S)
    state.status = "replay finished"


def polar(points):
    pts = [(a, cm) for a, cm in sorted(points.items()) if not math.isnan(cm)]
    return [math.radians(a) for a, _ in pts], [cm for _, cm in pts]


def setup_axis(ax, title):
    ax.set_thetamin(0)
    ax.set_thetamax(180)
    ax.set_rlim(0, MAX_CM)
    ax.set_title(title, pad=12)


def scan_view(fig, state):
    """Draw the two sonar maps on fig; returns the per-frame draw function."""
    ax_l = fig.add_subplot(1, 2, 1, projection="polar")
    ax_r = fig.add_subplot(1, 2, 2, projection="polar")
    status = fig.text(0.5, 0.03, "", ha="center", color="0.3")
    arc = [math.radians(a) for a in range(0, 181, 2)]

    def draw(_):
        with state.lock:
            cur, prev, base = dict(state.current), dict(state.previous), dict(state.baseline)
            chg, chg_prev = dict(state.changed), dict(state.changed_prev)
            angle, path = state.angle, list(state.path)
            near, n, dwell, sweep = state.near, state.approaches, state.last_dwell, state.sweep

        ax_l.clear()
        setup_axis(ax_l, "full sonar map  (sweep {})".format(max(sweep, 0)))
        if base:
            ax_l.plot(*polar(base), "-", color="0.65", lw=1.5, label="baseline (empty)")
        ax_l.plot(*polar(prev), "o", color="tab:blue", alpha=0.25, ms=4, label="last sweep")
        ax_l.plot(*polar(cur), "o", color="tab:blue", ms=6, label="this sweep")
        if angle is not None:
            ax_l.plot([math.radians(angle)] * 2, [0, MAX_CM], color="tab:orange", lw=1)
        ax_l.legend(loc="lower center", bbox_to_anchor=(0.5, -0.22), ncol=3, fontsize=8)

        ax_r.clear()
        zone = "NEAR" if near else "FAR"
        setup_axis(ax_r, "target only (empty room hidden)\n{}  ·  approaches {}{}".format(
            zone, n, "  ·  last dwell {:.1f} s".format(dwell) if dwell is not None else ""))
        ax_r.fill_between(arc, 0, NEAR_CM, color="tab:red", alpha=0.08)
        ax_r.plot(arc, [NEAR_CM] * len(arc), "--", color="tab:red", lw=1)
        ax_r.plot(arc, [FAR_CM] * len(arc), "--", color="tab:green", lw=1)
        ax_r.plot(*polar(chg_prev), "s", color="tab:orange", alpha=0.25, ms=6)
        ax_r.plot(*polar(chg), "s", color="tab:orange", ms=8, label="changed angle")
        if path:
            th = [math.radians(a) for a, _ in path]
            r = [cm for _, cm in path]
            ax_r.plot(th, r, "-", color="tab:purple", lw=1, alpha=0.6)
            ax_r.scatter(th, r, c=range(len(path)), cmap="Purples", vmin=-3,
                         vmax=len(path) - 1, s=40, zorder=3, label="target path")
        ax_r.legend(loc="lower center", bbox_to_anchor=(0.5, -0.22), ncol=2, fontsize=8)
        status.set_text(state.status)

    return draw


def main():
    ap = argparse.ArgumentParser()
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--port", help="board serial port, e.g. /dev/cu.usbmodem1101")
    src.add_argument("--replay", help="saved CSV to play back")
    ap.add_argument("--save", help="write every line from the board to this file")
    args = ap.parse_args()

    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation

    state = State()
    stop = threading.Event()
    save = open(args.save, "w") if args.save else None
    if args.port:
        reader = threading.Thread(target=read_serial, args=(args.port, state, save, stop))
    else:
        reader = threading.Thread(target=read_replay, args=(args.replay, state, stop))
    reader.daemon = True
    reader.start()

    fig = plt.figure(figsize=(13, 6))
    draw = scan_view(fig, state)

    anim = FuncAnimation(fig, draw, interval=250, cache_frame_data=False)
    try:
        plt.show()
    finally:
        stop.set()
        reader.join(timeout=2)
        if save:
            save.close()
            print("saved: {}".format(args.save))
    del anim


if __name__ == "__main__":
    main()
