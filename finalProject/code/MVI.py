# MVI.py  -  Final project (Group 7) · step 2 (M2 / MVI)  ·  15/17 cm boundary
# =============================================================================
# WHAT IT DOES
#   Builds on sonar-distance.py: same pings, same rejection of bad readings,
#   plus a NEAR/FAR boundary with hysteresis, a red/green LED pair, and a log
#   line for every crossing.
#
# THE BOUNDARY (hysteresis)
#
#       FAR   -- distance < 15 cm (NEAR_CM) ---> NEAR   red on,   log crossing +1 (approach)
#       NEAR  -- distance > 17 cm (FAR_CM)  ---> FAR    green on, log crossing -1 (withdrawal)
#                                                       and dwell_ms (time spent NEAR)
#
#   Between 15 and 17 cm nothing changes. That 2 cm gap stops the state
#   flickering when the target sits right on the boundary and the readings
#   jitter. Set the gap from the spread you measure in the ruler check.
#   A change also needs CONFIRM_N good readings in a row on the new side,
#   so one stray ping can't make a crossing.
#
# CALIBRATION (first CALIB_N good readings)
#   Before starting, place an object at exactly CALIB_CM (20 cm, FAR side, so the run starts FAR) from
#   the sensor. Both LEDs stay on while the first CALIB_N good readings are taken.
#   The median of those readings is compared with CALIB_CM; the difference
#   becomes an offset that is subtracted from every later reading. The spread
#   (max - min) is printed too: use it to choose the NEAR/FAR gap.
#   Calibration readings are not fed to the boundary. Rejected pings don't
#   count toward the CALIB_N.
#
# REJECTING IMPLAUSIBLE READINGS
#   A reading is thrown away (logged as "rejected", never changes the state) if:
#     no_echo_start / timeout   the echo pulse never started or never ended
#     too_close                 closer than MIN_CM (below the sensor's range)
#     too_far                   beyond the arena: more than ARENA_DEPTH_CM +
#                               ARENA_MARGIN_CM. Nothing can be further than the
#                               far wall, so a longer echo is a reflection.
#     calib_implausible         during calibration, further than CALIB_TOL_CM
#                               from CALIB_CM (object not really at 20 cm)
#     jump                      more than MAX_JUMP_CM away from the last
#                               accepted reading. A hand can't move that far in
#                               one ping (PING_EVERY_MS), so it's usually an
#                               echo off something else. If the NEXT reading
#                               agrees with the jumped one (within MAX_JUMP_CM),
#                               the object really moved: it is accepted and
#                               becomes the new reference.
#
# WIRING
#   HC-SR04 VCC  --- ESP32 5V            HC-SR04 GND --- GND
#   HC-SR04 TRIG ------------------- GPIO17
#   HC-SR04 ECHO --[ 1 kΩ ]--+------ GPIO18     (never wire ECHO straight in)
#                         [ 2 kΩ ]
#                           GND
#   GPIO5 ---[ 330 Ω ]--- red LED   --- GND      (on while NEAR, < 15 cm)
#   GPIO6 ---[ 330 Ω ]--- green LED --- GND      (on while FAR,  > 17 cm)
#   LEDs: long leg (anode) toward the resistor, short leg (cathode) to GND.
#
# OUTPUT (CSV, paste into a file on the laptop)
#   timestamp_ms,calib_raw_cm,<cm>       each calibration reading (raw)
#   timestamp_ms,calib_offset_cm,<cm>    offset found (subtracted afterwards)
#   timestamp_ms,calib_spread_cm,<cm>    max - min of the calibration readings
#   timestamp_ms,distance_cm,<cm>        every good reading, corrected (if PRINT_DISTANCE)
#   timestamp_ms,rejected,<reason>       a reading thrown away (reasons above)
#   timestamp_ms,crossing,1              approach  (FAR -> NEAR)
#   timestamp_ms,crossing,-1             withdrawal (NEAR -> FAR)
#   timestamp_ms,dwell_ms,<ms>           time NEAR, logged with each withdrawal
#
# PIN CONFIGURATION
TRIG_PIN = 17
ECHO_PIN = 18
RED_PIN = 5             # on while NEAR
GREEN_PIN = 6           # on while FAR
# SETTINGS
NEAR_CM = 15            # closer than this -> NEAR (red on)
FAR_CM = 17             # further than this -> FAR again (15 + 2 cm margin)
CONFIRM_N = 2           # good readings in a row needed to change state
PING_EVERY_MS = 100     # ≥60 ms so the last echo dies out before the next ping
ECHO_TIMEOUT_US = 30000 # ≈5 m round trip
# Arena: 27.5 cm x 33 cm. ARENA_DEPTH_CM is the side the sensor looks along
# (sensor on a short wall -> 33; on a long wall -> 27.5).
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
# =============================================================================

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
            # First reading: just find out where we are, don't log a crossing.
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

        # Confirmed crossing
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
