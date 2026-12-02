# analyze.py  -  Final project (Group 7) · step 4 (M3)  ·  runs on the LAPTOP, not the board
# =============================================================================
# WHAT IT DOES
#   Reads a saved log from MVI.py or sonar-scan.py and answers the question:
#   how often does the target approach and withdraw, how close does it get,
#   how long does it stay, and (scan logs) where is it?
#
#   Prints one line per visit (approach -> withdrawal) and a summary, then
#   saves a figure next to the log (<log>.png).
#
#   MVI.py log:        distance over time with the 15/17 cm boundary, NEAR
#                      visits shaded, closest distance and dwell per visit.
#                      Closest distance uses a SMOOTH_N-reading moving median,
#                      so one stray ping can't set it.
#   sonar-scan.py log: the same per-visit table (distance = target_cm once per
#                      sweep, direction = crossing_angle), plus how often each
#                      angle was flagged as changed and the mean sonar map.
#
# USAGE
#   python3 analyze.py run1.csv
#   python3 analyze.py run1.csv --show      also open the figure in a window
#
#   The log is the CSV from the dashboard's "Download CSV" button, or the
#   VS Code terminal output pasted into a file. Comment lines (#) and anything that
#   isn't timestamp_ms,sensor,value are skipped.
#
# NEEDS
#   python3 with matplotlib  (pip install matplotlib)
# =============================================================================

import argparse
import math
import statistics
import sys

NEAR_CM = 15            # must match the board script
FAR_CM = 17
SMOOTH_N = 3            # moving-median window for closest distance (MVI logs)


def read_log(path):
    rows = []
    with open(path) as f:
        for line in f:
            parts = line.strip().split(",")
            if len(parts) != 3 or parts[0].startswith("#"):
                continue
            try:
                ts = int(parts[0])
            except ValueError:
                continue                   # header row or REPL noise
            rows.append((ts, parts[1], parts[2]))
    return rows


def num(value):
    try:
        return float(value)
    except ValueError:
        return math.nan


def smooth(rows, label, n):
    """Replace each distance with the median of the last n distances."""
    out = []
    window = []
    for ts, sensor, value in rows:
        if sensor == label:
            window = (window + [num(value)])[-n:]
            value = str(statistics.median(window))
        out.append((ts, sensor, value))
    return out


def visits(rows, distance_label):
    """Pair each approach with the next withdrawal. Returns a list of dicts."""
    out = []
    current = None
    pending_angle = None
    for ts, sensor, value in rows:
        if sensor == "crossing" and value == "1":
            current = {"start": ts, "end": None, "closest": math.nan,
                       "dwell_ms": None, "angle_in": None, "angle_out": None}
            pending_angle = "angle_in"
        elif sensor == "crossing" and value == "-1" and current:
            current["end"] = ts
            pending_angle = "angle_out"
        elif sensor == "crossing_angle" and current and pending_angle:
            current[pending_angle] = num(value)
            pending_angle = None
        elif sensor == "dwell_ms" and current and current["end"] is not None:
            current["dwell_ms"] = int(value)
            out.append(current)
            current = None
        elif sensor == distance_label and current and current["end"] is None:
            cm = num(value)
            if not math.isnan(cm) and not cm >= current["closest"]:
                current["closest"] = cm
    if current:
        out.append(current)                # still NEAR when the log ended
    return out


def fmt(x, spec="{:.1f}"):
    return "-" if x is None or (isinstance(x, float) and math.isnan(x)) else spec.format(x)


def report(vs, t0, scan):
    print("")
    head = "visit  start_s  closest_cm  dwell_s"
    print(head + ("  angle_in  angle_out" if scan else ""))
    for i, v in enumerate(vs, 1):
        dwell = v["dwell_ms"] / 1000 if v["dwell_ms"] is not None else None
        line = "{:>5}  {:>7}  {:>10}  {:>7}".format(
            i, fmt((v["start"] - t0) / 1000), fmt(v["closest"]),
            fmt(dwell, "{:.2f}") if dwell is not None else "open")
        if scan:
            line += "  {:>8}  {:>9}".format(fmt(v["angle_in"], "{:.0f}"),
                                           fmt(v["angle_out"], "{:.0f}"))
        print(line)

    done = [v for v in vs if v["dwell_ms"] is not None]
    print("")
    print("approaches: {}   withdrawals: {}".format(len(vs), len(done)))
    if done:
        d = [v["dwell_ms"] / 1000 for v in done]
        print("dwell_s:    median {:.2f}   range {:.2f} - {:.2f}   total {:.1f}".format(
            statistics.median(d), min(d), max(d), sum(d)))
    c = [v["closest"] for v in vs if not math.isnan(v["closest"])]
    if c:
        print("closest_cm: median {:.1f}   range {:.1f} - {:.1f}".format(
            statistics.median(c), min(c), max(c)))


def plot_assay(ax_t, ax_v, rows, vs, t0, label, title):
    pts = [((ts - t0) / 1000, num(v)) for ts, s, v in rows if s == label]
    pts = [p for p in pts if not math.isnan(p[1])]
    end = (rows[-1][0] - t0) / 1000
    for v in vs:
        stop = (v["end"] - t0) / 1000 if v["end"] is not None else end
        ax_t.axvspan((v["start"] - t0) / 1000, stop, color="tab:red", alpha=0.12, lw=0)
    if pts:
        ax_t.plot([p[0] for p in pts], [p[1] for p in pts],
                  ".-" if label == "target_cm" else "-", color="tab:blue", lw=1, ms=4)
    ax_t.axhline(NEAR_CM, color="tab:red", ls="--", lw=1, label="NEAR < {} cm".format(NEAR_CM))
    ax_t.axhline(FAR_CM, color="tab:green", ls="--", lw=1, label="FAR > {} cm".format(FAR_CM))
    ax_t.set_xlabel("time (s)")
    ax_t.set_ylabel("distance (cm)")
    ax_t.set_title(title)
    ax_t.legend(loc="upper right", fontsize=8)

    idx = list(range(1, len(vs) + 1))
    dwell = [v["dwell_ms"] / 1000 if v["dwell_ms"] is not None else 0 for v in vs]
    ax_v.bar(idx, dwell, color="tab:red", alpha=0.6, label="dwell (s)")
    ax_v.set_xlabel("visit")
    ax_v.set_ylabel("time NEAR (s)")
    ax_v.set_xticks(idx)
    ax_c = ax_v.twinx()
    ax_c.plot(idx, [v["closest"] for v in vs], "o", color="tab:blue", label="closest (cm)")
    ax_c.set_ylabel("closest distance (cm)")
    ax_c.set_ylim(0, FAR_CM)
    ax_v.set_title("per visit: dwell (bars), closest distance (dots)")


def plot_scan(ax_f, ax_m, rows):
    angles = sorted({int(s[5:]) for _, s, _ in rows if s.startswith("scan_")})
    counts = {a: 0 for a in angles}
    for _, s, v in rows:
        if s == "changed":
            counts[int(v)] = counts.get(int(v), 0) + 1
    ax_f.bar(angles, [counts[a] for a in angles], width=8, color="tab:orange")
    ax_f.set_xlabel("servo angle (deg)")
    ax_f.set_ylabel("sweeps flagged as changed")
    ax_f.set_title("where the scene changed")

    base = {int(s[9:]): num(v) for _, s, v in rows if s.startswith("baseline_")}
    scans = {a: [] for a in angles}
    for _, s, v in rows:
        if s.startswith("scan_") and not math.isnan(num(v)):
            scans[int(s[5:])].append(num(v))
    mean = [statistics.mean(scans[a]) if scans[a] else math.nan for a in angles]
    th = [math.radians(a) for a in angles]
    if base:
        ax_m.plot(th, [base.get(a, math.nan) for a in angles], "o-", color="0.6", ms=3,
                  label="baseline (empty)")
    ax_m.plot(th, mean, "o", color="tab:blue", ms=3, label="mean of all sweeps")
    ax_m.set_thetamin(0)
    ax_m.set_thetamax(180)
    ax_m.set_title("sonar map (cm)")
    ax_m.legend(loc="lower center", fontsize=8, bbox_to_anchor=(0.5, -0.25))


def analyze(log, show=False):
    """Print the visit table and summary for one log; save <log>.png. Returns the png path."""
    rows = read_log(log)
    if not rows:
        sys.exit("no timestamp_ms,sensor,value rows in {}".format(log))
    scan = any(s.startswith("scan_") for _, s, _ in rows)
    label = "target_cm" if scan else "distance_cm"
    t0 = rows[0][0]
    vs = visits(rows if scan else smooth(rows, label, SMOOTH_N), label)
    print("{}: {} rows, {:.1f} s, {} log".format(
        log, len(rows), (rows[-1][0] - t0) / 1000, "sonar-scan" if scan else "MVI"))
    report(vs, t0, scan)

    import matplotlib
    if not show:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    if scan:
        fig = plt.figure(figsize=(12, 8))
        ax_t = fig.add_subplot(2, 2, 1)
        ax_v = fig.add_subplot(2, 2, 2)
        ax_f = fig.add_subplot(2, 2, 3)
        ax_m = fig.add_subplot(2, 2, 4, projection="polar")
        plot_assay(ax_t, ax_v, rows, vs, t0, label, "target distance (once per sweep)")
        plot_scan(ax_f, ax_m, rows)
    else:
        fig, (ax_t, ax_v) = plt.subplots(1, 2, figsize=(12, 4.5),
                                         gridspec_kw={"width_ratios": [2, 1]})
        plot_assay(ax_t, ax_v, rows, vs, t0, label, "distance over time (NEAR visits shaded)")
    fig.tight_layout()
    out = log.rsplit(".", 1)[0] + ".png"
    fig.savefig(out, dpi=120)
    print("")
    print("figure saved: {}".format(out))
    if show:
        plt.show()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--show", action="store_true")
    args = ap.parse_args()
    analyze(args.log, args.show)


if __name__ == "__main__":
    main()
