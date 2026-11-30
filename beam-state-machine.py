# beam-state-machine.py  -  Day 2 extension  ·  the d2-05 beam-break, as a state machine
# =============================================================================
# WHAT IT DOES
#   Same sensor, same wiring, same log format as d2-05-beam-break.py - but the
#   debounce and the break/restore logic live in a state machine instead of a
#   tangle of "state", "last_change" and "break_started" variables.
#
# THE STATE MACHINE
#
#       INTACT        beam is intact, nothing in it
#       MAYBE_BROKEN  pin says broken, waiting DEBOUNCE_MS to believe it
#       BROKEN        something is in the beam
#       MAYBE_INTACT  pin says intact, waiting DEBOUNCE_MS to believe it
#
#   INTACT       -- pin reads broken -----------------> MAYBE_BROKEN
#   MAYBE_BROKEN -- pin reads intact again -----------> INTACT        (bounce)
#   MAYBE_BROKEN -- still broken after DEBOUNCE_MS ---> BROKEN        report "break"
#   BROKEN       -- pin reads intact -----------------> MAYBE_INTACT
#   MAYBE_INTACT -- pin reads broken again -----------> BROKEN        (bounce)
#   MAYBE_INTACT -- still intact after DEBOUNCE_MS ---> INTACT        report "poke"/"hold"
#
#   A break shorter than HOLD_MS is a "poke", longer is a "hold" - in a rig,
#   the difference between a mouse sniffing a port and a mouse sitting in it.
#
# WIRING - same as d2-05-beam-break.py
#   Receiver (3-wire):  3.3 V --- red     GND --- black     OUT (white) --- GPIO15
#   Emitter  (2-wire):  3.3 V --- red     GND --- black
#   GPIO5 ---[ 220-330 ohm ]--- LED --- GND    (lit while the beam is broken)
#
# PIN CONFIGURATION
BEAM_PIN = 15
LED_PIN = 5
BEAM_PULLUP = True
BROKEN_VALUE = 0       # what the pin reads while the beam is blocked
DEBOUNCE_MS = 20
HOLD_MS = 500          # breaks longer than this count as a "hold", not a "poke"
STATS_EVERY = 10       # print polling stats after every this many breaks
# =============================================================================

from machine import Pin
import math
import time


class Beam:
    INTACT, MAYBE_BROKEN, BROKEN, MAYBE_INTACT = range(4)
    STATE_NAMES = ("intact", "maybe_broken", "broken", "maybe_intact")

    def __init__(self, report):
        self.state = self.INTACT
        self.entered = 0               # when we entered the current state
        self.break_started = 0         # when the current break was confirmed
        self.report = report           # called with (event, t, duration_ms)
        self.actions = {
            self.INTACT:       self.on_intact,
            self.MAYBE_BROKEN: self.on_maybe_broken,
            self.BROKEN:       self.on_broken,
            self.MAYBE_INTACT: self.on_maybe_intact,
        }

    def update(self, broken, t):
        """broken: True if the pin reads broken right now. t: ms since start."""
        new = self.actions[self.state](broken, t)
        if new != self.state:
            self.state = new
            self.entered = t

    def settled(self, t):
        return t - self.entered >= DEBOUNCE_MS

    # --- one function per state: look at the pin, return the next state

    def on_intact(self, broken, t):
        return self.MAYBE_BROKEN if broken else self.INTACT

    def on_maybe_broken(self, broken, t):
        if not broken:
            return self.INTACT                 # bounce
        if not self.settled(t):
            return self.MAYBE_BROKEN
        self.break_started = self.entered      # the break began at the first edge
        self.report("break", self.entered, 0)
        return self.BROKEN

    def on_broken(self, broken, t):
        return self.BROKEN if broken else self.MAYBE_INTACT

    def on_maybe_intact(self, broken, t):
        if broken:
            return self.BROKEN                 # bounce
        if not self.settled(t):
            return self.MAYBE_INTACT
        duration = self.entered - self.break_started
        self.report("hold" if duration >= HOLD_MS else "poke",
                    self.entered, duration)
        return self.INTACT


beam = Pin(BEAM_PIN, Pin.IN, Pin.PULL_UP if BEAM_PULLUP else None)
led = Pin(LED_PIN, Pin.OUT)

start = time.ticks_ms()
counts = {"break": 0, "poke": 0, "hold": 0}
loop = {"n": 0, "sum": 0, "sq": 0, "max": 0}    # iteration times, in us


def print_stats():
    n = loop["n"]
    avg = loop["sum"] / n
    std = math.sqrt(max(loop["sq"] / n - avg * avg, 0))
    print("# polling over {} iterations: avg {:.1f} us, std {:.1f} us, max {} us"
          .format(n, avg, std, loop["max"]))
    loop.update(n=0, sum=0, sq=0, max=0)


def report(event, t, duration):
    counts[event] += 1
    if event == "break":
        print("{},beam,0   # broken - break {}".format(t, counts["break"]))
    else:
        print("{},beam,1   # intact after {} ms - {} {}"
              .format(t, duration, event, counts[event]))


sm = Beam(report)

print("Beam-break state machine on GPIO{}. Wave a hand through the beam. Ctrl-C to stop."
      .format(BEAM_PIN))
if beam.value() == BROKEN_VALUE:
    print("Warning: the beam reads broken at the start - check alignment.")
print("timestamp_ms,sensor,value")

last = time.ticks_us()

try:
    while True:
        t = time.ticks_diff(time.ticks_ms(), start)
        breaks = counts["break"]
        sm.update(beam.value() == BROKEN_VALUE, t)
        led.value(1 if sm.state in (Beam.BROKEN, Beam.MAYBE_INTACT) else 0)

        now = time.ticks_us()
        dt = time.ticks_diff(now, last)
        last = now
        loop["n"] += 1
        loop["sum"] += dt
        loop["sq"] += dt * dt
        if dt > loop["max"]:
            loop["max"] = dt

        if counts["break"] != breaks and counts["break"] % STATS_EVERY == 0:
            print_stats()
            last = time.ticks_us()      # don't bill the print to the next window

except KeyboardInterrupt:
    led.value(0)
    print("")
    print("stopped - {} breaks: {} pokes, {} holds".format(
        counts["break"], counts["poke"], counts["hold"]))
    print("Now poke fast, hold still, and wave slowly. Set DEBOUNCE_MS = 0 and")
    print("try again: which state is the machine bouncing between?")
