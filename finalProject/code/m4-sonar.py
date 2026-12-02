# m4-sonar.py  -  Final project (Group 7) · M4 + M5 board side  ·  runs ON THE BOARD
# =============================================================================
# WHAT IT DOES
#   sonar-scan.py (m3-mvi.py + the servo sweep) plus a data line on the board's
#   SECOND USB-C port. Every line the board prints still appears in the
#   MicroPico terminal as usual, and is also sent out of the second port.
#   The laptop reads that port and shows it live:
#     M4  m4-map.html        the sonar map
#     M5  m5-dashboard.html  the full dashboard (map, timeline, waterfall, visits)
#   Both pages use this same board script.
#
#   Below the data-port part is a COPY of sonar-scan.py (settings and code;
#   its long explanation is only in sonar-scan.py). If you change a setting in
#   sonar-scan.py, change it here too.
#
# THE TWO USB-C PORTS (ESP32-S3 DevKitC)
#   "USB"          native USB          -> MicroPico: Run / Stop / terminal (COM3)
#   "UART" / "COM" USB-to-serial chip  -> the data line to m4-map.html
#                  wired inside the board to GPIO43 (TX) and GPIO44 (RX)
#   Plug BOTH into the laptop. Windows shows the second one as a new COM port
#   (CP210x or CH343 in Device Manager).
#
# HOW TO RUN (VS Code, with this file open)
#   Ctrl+Alt+S   M4: opens the sonar map in the browser and runs this file
#   Ctrl+Alt+D   M5: opens the dashboard in the browser and runs this file
#   (Or: python demo-server.py m4 / m5 on the laptop, then MicroPico Run.)
#   1. Place the object at 20 cm straight ahead for the calibration.
#   2. Take it out, keep the arena EMPTY for the baseline sweeps.
#   3. Place the target. Stop as usual (MicroPico Stop): the servo walks back
#      to 90° and keeps holding there (its signal stays on, so the next Run
#      starts without a kick).
#
# DATA PORT CONFIGURATION
DATA_UART = 1           # UART1, moved onto the pins of the second USB-C port
DATA_TX_PIN = 43        # board -> laptop
DATA_RX_PIN = 44        # laptop -> board (only "send me the backlog")
DATA_BAUD = 115200      # must match BAUD in m4-map.html / m5-dashboard.html / demo-server.py
KEEP_LINES = 150        # baseline / crossing / dwell lines kept for a late laptop
RECENT_LINES = 45       # plus the last lines (about one sweep)
# =============================================================================

from machine import UART

HEAD = ("timestamp_ms", "config_")             # always resent, never trimmed
KEEP = ("calib_", "baseline_", "crossing", "dwell_ms")    # resent, oldest dropped first


class DataPort:
    """Sends every printed line out of the second USB-C port, one line per \n."""

    def __init__(self):
        self.uart = UART(DATA_UART, baudrate=DATA_BAUD, tx=DATA_TX_PIN, rx=DATA_RX_PIN)
        self.head = []             # for a laptop that opens the port late
        self.keep = []
        self.recent = []

    def add(self, line):
        if self.uart.any():        # the laptop just opened the port: send the backlog
            self.uart.read()
            for old in self.head + self.keep + self.recent:
                self.uart.write(old + "\n")
        parts = line.split(",")
        key = parts[1] if len(parts) == 3 else ""
        if any(key.startswith(k) for k in HEAD):
            self.head.append(line)
        elif any(key.startswith(k) for k in KEEP):
            self.keep.append(line)
            if len(self.keep) > KEEP_LINES:
                self.keep.pop(0)
        else:
            self.recent.append(line)
            if len(self.recent) > RECENT_LINES:
                self.recent.pop(0)
        self.uart.write(line + "\n")


_print = print


def print(*args):
    """Every print below goes to the MicroPico terminal AND to the second port."""
    line = " ".join(str(a) for a in args)
    _print(line)
    data.add(line)


data = DataPort()
_print("# sending data on the second USB-C port (GPIO{} TX, {} baud)".format(
    DATA_TX_PIN, DATA_BAUD))


# =============================================================================
# COPY OF sonar-scan.py (keep the settings in sync)
# =============================================================================
# PIN CONFIGURATION
TRIG_PIN = 17
ECHO_PIN = 18
RED_PIN = 5             # on while the target is NEAR
GREEN_PIN = 6           # on while FAR / no target
SERVO_PIN = 21
# SETTINGS
CENTER_DEG = 90         # straight into the arena: calibration happens here
RIGHT_END_DEG = 0       # servo angle that points 90° to the right (first sweep starts here)
LEFT_END_DEG = 180      # servo angle that points 90° to the left
STEP_DEG = 10
SETTLE_MS = 200         # wait after each step before pinging (arm stops shaking)
FIRST_MOVE_MS = 800     # let the servo settle at CENTER_DEG before calibrating
RAMP_MS = 40            # per STEP_DEG when moving without measuring (no hard swings)
CALIB_N = 10            # good readings used for calibration (as m3-mvi.py)
CALIB_CM = 20.0         # true distance of the calibration object, straight ahead
CALIB_TOL_CM = 5        # calibration readings further than this from CALIB_CM are rejected
CALIB_MAX_OFFSET_CM = 5 # warn if the sensor is off by more than this
CLEAR_MS = 5000         # time to take the calibration object out before the baseline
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
# =============================================================================

from machine import Pin, PWM, time_pulse_us
import time

trig = Pin(TRIG_PIN, Pin.OUT, value=0)
echo = Pin(ECHO_PIN, Pin.IN)
red = Pin(RED_PIN, Pin.OUT, value=0)
green = Pin(GREEN_PIN, Pin.OUT, value=0)


def duty_for(angle):
    pulse_us = MIN_PULSE_US + (MAX_PULSE_US - MIN_PULSE_US) * angle / 180
    return int(pulse_us / 20000 * 65535)


# Setting up a NEW PWM channel sends at least one wrong pulse (MicroPython
# configures it at 50% duty = 10 ms first and the 90° value only takes effect
# a period later), and that one pulse kicks the servo hard to one side. So the
# PWM is never deinit'ed at Stop: it keeps holding 90°, and on the next Run
# MicroPython reuses the running channel instead of setting up a new one.
# (Only the first Run after power-on / reset can still kick once.)
servo = PWM(Pin(SERVO_PIN), freq=50, duty_u16=duty_for(CENTER_DEG))
servo_at = CENTER_DEG

NAN = float("nan")
FAR, NEAR = "far", "near"


def write_angle(angle):
    global servo_at
    servo.duty_u16(duty_for(angle))
    servo_at = angle


def move_to(angle):
    """Walk the servo to angle in STEP_DEG steps (no measuring), never one big jump."""
    step = STEP_DEG if angle > servo_at else -STEP_DEG
    for a in range(servo_at + step, angle, step):
        write_angle(a)
        time.sleep_ms(RAMP_MS)
    write_angle(angle)
    time.sleep_ms(SETTLE_MS)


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


def calibrate():
    """m3-mvi.py's calibration, at CENTER_DEG: take CALIB_N good readings with the
    object at CALIB_CM straight ahead; return the offset (cm)."""
    print("# calibrating: keep the object at {:.0f} cm, straight ahead".format(CALIB_CM))
    red.value(1)
    green.value(1)
    samples = []
    while len(samples) < CALIB_N:
        time.sleep_ms(PING_GAP_MS)
        cm, reason = read_cm()
        now = time.ticks_ms()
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
    offset = median(s) - CALIB_CM
    now = time.ticks_ms()
    print("{},calib_offset_cm,{:.2f}".format(now, offset))
    print("{},calib_spread_cm,{:.2f}".format(now, s[-1] - s[0]))
    if abs(offset) > CALIB_MAX_OFFSET_CM:
        print("# WARNING: offset {:.1f} cm is large - is the object really at {:.0f} cm?".format(
            offset, CALIB_CM))
    return offset


def measure_angle(offset):
    """Median of PINGS_PER_ANGLE pings at the current angle (minus the calibration
    offset), or NAN if too few were good."""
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
    return median(good) - offset if len(good) >= MIN_GOOD else NAN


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
    """m3-mvi.py's NEAR/FAR hysteresis, checked once per sweep on the target distance."""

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
            # a vanished target withdrew where it was last seen NEAR
            out_angle = self.near_angle if is_nan(angle) else angle
            print("{},crossing,-1".format(now))
            print("{},crossing_angle,{}".format(now, out_angle))
            print("{},dwell_ms,{}".format(now, dwell))
        elif self.state == NEAR:
            self.near_angle = angle
        show(self.state)


def main():
    led_self_test()
    step = STEP_DEG if LEFT_END_DEG > RIGHT_END_DEG else -STEP_DEG
    right_to_left = list(range(RIGHT_END_DEG, LEFT_END_DEG + step, step))
    angles = sorted(right_to_left)
    print("timestamp_ms,sensor,value")
    write_angle(CENTER_DEG)
    time.sleep_ms(FIRST_MOVE_MS)
    offset = calibrate()

    print("# calibration done: take the object OUT, keep the arena EMPTY "
          "for the first {} sweeps (baseline)".format(BASELINE_SWEEPS))
    for _ in range(CLEAR_MS // 500):   # green blinks while you clear the arena
        green.value(1)
        time.sleep_ms(250)
        green.value(0)
        time.sleep_ms(250)
    move_to(RIGHT_END_DEG)             # 90° right; the first sweep goes right -> left

    history = {a: [] for a in angles}   # baseline sweeps only
    baseline = None
    boundary = None
    sweep = 0
    flagged = {}                        # angle -> sweeps it was changed in
    try:
        while True:
            # right -> left, then left -> right, ... so the servo never jumps back
            order = right_to_left if sweep % 2 == 0 else right_to_left[::-1]
            print("{},sweep,{}".format(time.ticks_ms(), sweep))
            target_cm, target_angle = NAN, NAN
            for angle in order:
                write_angle(angle)
                time.sleep_ms(SETTLE_MS)
                cm = measure_angle(offset)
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
        move_to(CENTER_DEG)
        time.sleep_ms(300)
        # no servo.deinit(): the PWM keeps holding 90° (see the note at PWM(...))
        print("# stopped after {} sweeps, holding 90 degrees".format(sweep))
        if flagged:
            print("# changed angles (sweeps flagged): {}".format(
                ", ".join("{}={}".format(a, flagged[a]) for a in sorted(flagged))))
        if boundary:
            d = boundary.dwells
            print("# approaches: {}, withdrawals: {}".format(boundary.approaches, len(d)))


try:
    # the page draws its rings and limits from these, so it always matches
    for name, value in (("near_cm", NEAR_CM), ("far_cm", FAR_CM),
                        ("max_cm", SCAN_MAX_CM), ("baseline_sweeps", BASELINE_SWEEPS),
                        ("calib_cm", CALIB_CM), ("calib_n", CALIB_N), ("clear_ms", CLEAR_MS),
                        ("change_cm", CHANGE_CM), ("step_deg", STEP_DEG)):
        print("{},config_{},{}".format(time.ticks_ms(), name, value))
    main()
finally:
    print("# board stopped")
