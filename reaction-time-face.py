# reaction-time-face.py  -  Day 1 extension  ·  d1-07-reaction-time + a verdict
# =============================================================================
# WHAT'S ADDED
#   Same task as d1-07-reaction-time.py. At the end it also prints an ASCII face
#   and a (completely unscientific) verdict on your pressing pattern: how fast,
#   how consistent, how jumpy.
#
# THE SPECIFICATION YOU WERE GIVEN
#   Press START. Wait a random 1-3 seconds. Turn on the LED. Measure how
#   quickly the participant presses the button. Repeat 10 times.
#
#   This file is a worked version. Build your own from blink.py and button.py
#   first — comparing yours with this afterwards teaches more than copying it.
#
# THE INSTRUMENTATION CHAIN, IN THIS ONE FILE
#   sensor .......... the response button on GPIO4
#   conditioning .... the random 1-3 s wait, so the cue cannot be anticipated
#   computation ..... ticks_ms() at the cue, ticks_diff() at the response
#   output .......... the LED cue, and one printed row per trial
#
# WHAT THE NUMBERS MEAN
#   A human simple visual reaction time is normally 180-280 ms. Anything under
#   about 100 ms is an anticipation, not a response — this program calls those
#   out rather than averaging them in silently.
#
# WIRING
#   GPIO5 ---[ 220-330 ohm ]--- LED --- GND
#   GPIO4 --- button --- GND        (internal pull-up, so pressed reads 0)
#
# PIN CONFIGURATION
LED_PIN = 5
BUTTON_PIN = 4
TRIALS = 10
MIN_WAIT_MS = 1000
MAX_WAIT_MS = 3000
FALSE_START_MS = 100   # faster than this is an anticipation, not a response
DEBOUNCE_MS = 30
FAST_MS = 220          # median below this counts as fast
SLOW_MS = 320          # median above this counts as slow
STEADY_SD_MS = 40      # spread below this counts as consistent
JUMPY_COUNT = 3        # this many false starts and you are trigger-happy
SLEEPY_COUNT = 3       # this many misses and you were asleep
# =============================================================================

from machine import Pin
import math
import time
import urandom

led = Pin(LED_PIN, Pin.OUT)
button = Pin(BUTTON_PIN, Pin.IN, Pin.PULL_UP)


FACES = {
    "jumpy": [
        r"    \ | /    ",
        r"  ( O   O )  ",
        r"  (   o   )  ",
        r"   \  ~  /   ",
    ],
    "asleep": [
        r"    _____   z",
        r"  ( -   - ) Z",
        r"  (   .   )  ",
        r"   \_____/   ",
    ],
    "ninja": [
        r"    _____    ",
        r"  [=======]  ",
        r"  ( >   < )  ",
        r"   \_____/   ",
    ],
    "cool": [
        r"    _____    ",
        r"  (-[]-[]-)  ",
        r"  (   -   )  ",
        r"   \_\_/_/   ",
    ],
    "happy": [
        r"    _____    ",
        r"  ( ^   ^ )  ",
        r"  (   v   )  ",
        r"   \_\_/_/   ",
    ],
    "wobbly": [
        r"    _____    ",
        r"  ( @   o )  ",
        r"  (   ~   )  ",
        r"   \_/\_/    ",
    ],
    "turtle": [
        r"    _____    ",
        r"  ( -   - )  ",
        r"  (   _   )  ",
        r"   \_____/   ",
    ],
}


def verdict(results, false_starts, misses):
    if false_starts >= JUMPY_COUNT:
        return "jumpy", "Trigger-happy. You guess instead of waiting - the LED is the cue, not your gut."
    if misses >= SLEEPY_COUNT or not results:
        return "asleep", "Hello? The LED was on. Coffee first, science later."
    ordered = sorted(results)
    median = ordered[len(ordered) // 2]
    mean = sum(results) / len(results)
    sd = math.sqrt(sum((r - mean) ** 2 for r in results) / len(results))
    steady = sd < STEADY_SD_MS
    if median < FAST_MS and steady:
        return "ninja", "Fast AND steady. Suspiciously good - are you a robot?"
    if median < FAST_MS:
        return "cool", "Fast, but all over the place. Sharp reflexes, wandering attention."
    if median <= SLOW_MS and steady:
        return "happy", "Right in the normal human range, and consistent. A model participant."
    if median <= SLOW_MS:
        return "wobbly", "Normal speed, but some trials drifted. Attention comes and goes."
    return "turtle", "Slow and steady. Careful, deliberate... or still on Day 0."


def print_face(results, false_starts, misses):
    name, text = verdict(results, false_starts, misses)
    print("")
    for line in FACES[name]:
        print("        " + line)
    print("")
    print("  " + text)


def wait_for_press(timeout_ms=None):
    """Block until the button goes down. Returns the tick when it did."""
    start = time.ticks_ms()
    while button.value() == 1:
        if timeout_ms and time.ticks_diff(time.ticks_ms(), start) > timeout_ms:
            return None
        time.sleep_ms(1)
    pressed_at = time.ticks_ms()
    # Wait for the release too, so one long press is not read as two trials.
    while button.value() == 0:
        time.sleep_ms(1)
    time.sleep_ms(DEBOUNCE_MS)
    return pressed_at


print("Reaction-time task - {} trials".format(TRIALS))
print("Press the button to start.")
wait_for_press()

results = []
false_starts = 0
misses = 0

print("")
print("trial,reaction_ms,note")

for trial in range(1, TRIALS + 1):
    led.value(0)

    # urandom.getrandbits gives us a random wait without needing a clock the
    # board does not have. The participant must not be able to predict the cue.
    wait_ms = MIN_WAIT_MS + urandom.getrandbits(11) % (MAX_WAIT_MS - MIN_WAIT_MS)

    # Watch for a press DURING the wait - that is a false start, and a device
    # that ignores them reports reaction times that are too good to be true.
    jumped = False
    wait_start = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), wait_start) < wait_ms:
        if button.value() == 0:
            jumped = True
            break
        time.sleep_ms(1)

    if jumped:
        false_starts += 1
        print("{},,pressed before the cue".format(trial))
        while button.value() == 0:
            time.sleep_ms(1)
        time.sleep_ms(300)
        continue

    # The cue. Timestamp it in the same instant the LED comes on.
    led.value(1)
    cue_at = time.ticks_ms()

    pressed_at = wait_for_press(timeout_ms=3000)
    led.value(0)

    if pressed_at is None:
        misses += 1
        print("{},,no response".format(trial))
        continue

    rt = time.ticks_diff(pressed_at, cue_at)

    if rt < FALSE_START_MS:
        false_starts += 1
        print("{},{},too fast to be a real response".format(trial, rt))
    else:
        results.append(rt)
        print("{},{},".format(trial, rt))

    time.sleep_ms(400)

print("")
if results:
    ordered = sorted(results)
    median = ordered[len(ordered) // 2]
    print("{} valid trials".format(len(results)))
    print("median {} ms, fastest {} ms, slowest {} ms"
          .format(median, ordered[0], ordered[-1]))
else:
    print("no valid trials")
print("{} false starts, {} misses".format(false_starts, misses))
print("")
print("Report the MEDIAN, not the mean: one slow trial drags a mean of ten")
print("a long way, and the median tells you what a typical trial looked like.")

print_face(results, false_starts, misses)
