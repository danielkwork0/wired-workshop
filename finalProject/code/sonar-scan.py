# sonar-scan.py  -  Final project (Group 7) · M4 (board only, no laptop map)  ·  servo sweep + sonar map
# =============================================================================
# WHAT IT DOES
#   Mounts the HC-SR04 on the servo arm and sweeps it across the arena. At each
#   angle the servo stops, waits for the arm to stop shaking, then takes a few
#   pings and keeps their median. That gives one distance per angle per sweep:
#   a sonar map.
#
#   The first BASELINE_SWEEPS sweeps are the EMPTY arena (no target inside).
#   Their per-angle median is the baseline. After that, any angle that reads
#   CHANGE_CM closer than its baseline (or echoes where the baseline had none)
#   is logged as "changed": something is there that wasn't before.
#
# THE TARGET AND THE BOUNDARY (same 15/17 cm as m3-mvi.py, in every direction)
#   At the end of each sweep the closest changed angle is the target: its
#   angle and distance are logged. That distance goes through the same NEAR/FAR
#   hysteresis as m3-mvi.py, once per sweep:
#
#       FAR   -- target < 15 cm (NEAR_CM) ---> NEAR   red on,   crossing +1 + its angle
#       NEAR  -- target > 17 cm (FAR_CM)  ---> FAR    green on, crossing -1 + its angle,
#                                                     dwell_ms (time spent NEAR)
#   A sweep with no changed angle means the target is gone: that counts as FAR.
#   Because the boundary is only checked once per sweep, crossing times and
#   dwell are only as precise as one sweep (about 10 s with the defaults).
#
# START: CALIBRATION (as m3-mvi.py), then the sweep
#   The servo starts at CENTER_DEG (90°, straight into the arena) without
#   swinging. Place an object at CALIB_CM (20 cm) straight ahead: both LEDs
#   are on while CALIB_N good readings are taken. Their median minus CALIB_CM
#   is the offset, subtracted from every later reading. Then the green LED
#   blinks for CLEAR_MS: take the object out, the arena must be EMPTY for
#   the baseline. The servo then walks to RIGHT_END_DEG (90° right).
#
# SWEEP
#   0 (right) -> 180 (left), then 180 -> 0, and so on, in STEP_DEG steps, so
#   the servo never has to fly back to the start. With STEP_DEG = 10 that is
#   19 angles; at ~0.5 s per angle one sweep takes about 10 s. If the servo
#   goes LEFT first, swap RIGHT_END_DEG and LEFT_END_DEG.
#
#   The HC-SR04 beam is roughly 30 degrees wide, so one object usually shows
#   up at 2-3 neighbouring angles. That is why the success test allows ±15°.
#
# REJECTING IMPLAUSIBLE READINGS
#   Same as m3-mvi.py: no echo, timeout, closer than MIN_CM, or further than
#   SCAN_MAX_CM. Looking along the arena at a slant reaches further than the
#   depth (corners), so SCAN_MAX_CM is larger than MVI's MAX_CM. Walls hit at
#   a steep angle often send no echo back at all: that's normal, the angle
#   just has no reading (logged as nan).
#   An angle needs at least MIN_GOOD of its PINGS_PER_ANGLE pings to be good,
#   otherwise it is nan for that sweep.
#
# WIRING
#   HC-SR04 VCC  --- ESP32 5V            HC-SR04 GND --- GND
#   HC-SR04 TRIG ------------------- GPIO17
#   HC-SR04 ECHO --[ 1 kΩ ]--+------ GPIO18     (never wire ECHO straight in)
#                         [ 2 kΩ ]
#                           GND
#   GPIO5 ---[ 330 Ω ]--- red LED   --- GND      (on while the target is NEAR)
#   GPIO6 ---[ 330 Ω ]--- green LED --- GND      (on while FAR / no target)
#
#   Servo red         --- external 5 V battery +      (NEVER the ESP32 3.3 V pin)
#   Servo brown/black --- external 5 V battery -
#   Servo orange      --- GPIO21
#   battery -  --- ESP32 GND                          (one shared-ground wire, essential)
#   battery +  and ESP32 5V/3.3V are NEVER joined
#
#   The HC-SR04 sits on the servo arm, eyes as close to the shaft as possible,
#   with enough cable slack to reach both ends of the sweep. 90° must point
#   straight into the arena.
#
# OUTPUT (CSV; m4-sonar.py + m4-map.html show it live and the page saves it)
#   timestamp_ms,calib_raw_cm,<cm>       each calibration reading (raw)
#   timestamp_ms,calib_offset_cm,<cm>    offset found (subtracted afterwards)
#   timestamp_ms,calib_spread_cm,<cm>    max - min of the calibration readings
#   timestamp_ms,sweep,<n>               a sweep starts (n = 0, 1, 2 ...)
#   timestamp_ms,scan_<angle>,<cm>       median distance at that angle (nan = no reading)
#   timestamp_ms,baseline_<angle>,<cm>   empty-arena distance, once, after the baseline sweeps
#   timestamp_ms,changed,<angle>         this angle reads CHANGE_CM closer than its baseline
#   timestamp_ms,target_angle,<deg>      closest changed angle this sweep (nan = no target)
#   timestamp_ms,target_cm,<cm>          its distance
#   timestamp_ms,crossing,1              approach  (FAR -> NEAR)
#   timestamp_ms,crossing,-1             withdrawal (NEAR -> FAR)
#   timestamp_ms,crossing_angle,<deg>    direction of that crossing
#   timestamp_ms,dwell_ms,<ms>           time NEAR, logged with each withdrawal
#   timestamp_ms,rejected,<reason>       a single ping thrown away (if LOG_REJECTED)
#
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


main()
