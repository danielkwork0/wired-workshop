# m5-house.py  -  Final project (Group 7) · M5 hedgehog house  ·  runs ON THE BOARD
# =============================================================================
# WHAT IT DOES
#   The sonar of m4-sonar.py looks over a house painted on an A4 sheet and
#   follows the hedgehog (the target) from room to room:
#       KITCHEN     top left       eats      -> gains lives, fills the FOOD bar
#       BEDROOM     bottom left    sleeps    -> gains lives (much faster once asleep),
#                                               fills the SLEEP bar
#       PLAYGROUND  top right      plays     -> loses lives, empties all bars faster
#       BATHROOM    bottom right   bathes    -> fills the CLEAN bar
#   The longer it stays in a room (dwell), the stronger the effect. At 0 lives
#   it's game over; a long nap in the bedroom brings it back (or the button).
#
# THE NEEDS: food, clean, sleep
#   Three bars from 0 to 1, each with 2 LEDs: both on = full (BAR_FULL or more),
#   one on = half (BAR_HALF or more), none = empty. Every bar slowly runs down
#   (x PLAYGROUND_DRAIN_X while playing) and only fills in its own room, faster
#   the longer it stays (same dwell boost as the lives). Every empty bar costs
#   EMPTY_BAR_RATE lives per minute, wherever the hedgehog is.
#   The LEDs and the buzzer show where it is and what it does. Every line also
#   goes out of the second USB-C port to m5-house.html, the live house on the laptop.
#
# THE HOUSE  (A4 landscape, our floor plan; cm from the paper's bottom-left corner)
#
#    y 20 +---------------+---------------+
#         |    KITCHEN    |  PLAYGROUND   |
#    y 11 +----- door ----+---- door -----+
#         |    BEDROOM   door  BATHROOM   |
#    y  3 +---------------+---------------+
#                        [S]                     S = sensor, centred, just below the paper
#       x 1.5          14.85             28.2
#
#   Each sweep gives the hedgehog's angle and distance; that is turned into
#   x, y on the paper (hog_x / hog_y) and looked up in the plan above. There is
#   no corridor: every spot of the paper belongs to one of the four rooms (the
#   strip below the house counts as the room above it).
#   Hysteresis: it only leaves a room once it is more than WALL_MARGIN_CM past
#   the room's wall, so it doesn't flicker while sitting on a wall line.
#   Servo 0° points to the RIGHT when you stand behind the sensor.
#
# TRACKING
#   Same baseline idea as m4-sonar.py (empty-house sweeps, then "changed" angles;
#   the closest changed angle is the hedgehog). Once it's found, the next sweep
#   only covers TRACK_DEG around it, so the position updates every ~2 s instead
#   of every ~6 s. Lost -> a full sweep again.
#
# THE LEDS AND THE BUZZER
#   onboard RGB   colour of the room: kitchen orange, bedroom purple breathing
#                 (slower when asleep), playground rainbow, bathroom blue wave,
#                 away off, game over red pulse
#   green LED     on while the hedgehog gains lives, flashes on every new heart
#   red LED       flashes on every lost heart, blinks faster as lives run low,
#                 on at game over
#   buzzer        a jingle per room on entering, then the room's sound (nom nom,
#                 snoring, play blips, drips), heartbeat when lives are low,
#                 game over / revive tunes
#                 (the mute button in m5-house.html silences it, and the laptop too)
#   bedroom fan   a second servo: a 360 (continuous rotation) one spins round and
#                 round like a real fan; a normal 180 one (FAN_360 = False) swings
#                 back and forth. On / off from the laptop ("Fan" in m5-house.html)
#   button        new game
#
# THE SCREEN (SSD1306 OLED, 128x64, I2C)
#   The hedgehog, side view like a pixel-art sprite: chewing next to an apple
#   in the kitchen, sleepy eyes in bed, Zzz asleep, bouncing in the playground,
#   sulking in the rain in the bathroom, worried when lives are low, X eye at
#   game over. During setup it also says what to do.
#   The driver is built into this file (class SSD1306 below): nothing to install.
#
# WIRING (as m4-sonar.py, plus)
#   GPIO7 --- piezo buzzer (+) ; buzzer (-) --- GND     (passive piezo: PWM tones)
#   GPIO4 --- push button --- GND                       (internal pull-up)
#   fan servo (SG90 360 / FS90R): orange signal --- GPIO14 ; + --- 5V ; - --- GND
#   OLED  VCC --- 3V3 ; GND --- GND ; SDA --- GPIO12 ; SCL --- GPIO13
#   need LEDs, each: GPIO --- 220 ohm --- LED long leg ; short leg --- GND
#       food   GPIO1 (1st LED) / GPIO2 (2nd)
#       clean  GPIO10 / GPIO11
#       sleep  GPIO15 / GPIO16
#   Onboard RGB LED on GPIO48: nothing to wire.
#
# OUTPUT (on top of m4-sonar.py's lines)
#   timestamp_ms,hog_x,<cm> / hog_y,<cm>   where on the paper, every sweep it's found
#   timestamp_ms,room,<kitchen|bedroom|playground|bathroom|away>   on every change
#   timestamp_ms,dwell_ms,<ms>        time spent in the room it just left
#   timestamp_ms,lives,<x>            every second while it changes, and every sweep
#   timestamp_ms,heart,<+1|-1>        a whole heart gained / lost
#   timestamp_ms,asleep,1             fell asleep in the bedroom
#   timestamp_ms,bar_<food|clean|sleep>,<0-1>   every second, and every sweep
#   timestamp_ms,fan,<1|0>            bedroom fan on / off (laptop's "f")
#   timestamp_ms,muted,<1|0>          buzzer muted / unmuted (laptop's "m" / "u")
#   timestamp_ms,gameover,1 / revive,1 / newgame,1
#
# HOW TO RUN
#   Ctrl+Alt+D in VS Code with this file open (or python demo-server.py m5, then
#   MicroPico Run). Then: object at 20 cm straight ahead (calibration), take it
#   out and keep the house EMPTY (baseline), then put the hedgehog in the house.
#
# DATA PORT CONFIGURATION (as m4-sonar.py)
DATA_UART = 1
DATA_TX_PIN = 43
DATA_RX_PIN = 44
DATA_BAUD = 115200      # must match BAUD in m5-house.html / demo-server.py
KEEP_LINES = 150
RECENT_LINES = 45
# PIN CONFIGURATION
TRIG_PIN = 17
ECHO_PIN = 18
RED_PIN = 5
GREEN_PIN = 6
SERVO_PIN = 21
BUZZER_PIN = 7
RGB_PIN = 48
BUTTON_PIN = 4
FAN_PIN = 14
OLED_SDA_PIN = 12
OLED_SCL_PIN = 13
FOOD_LED_PINS = (1, 2)
CLEAN_LED_PINS = (10, 11)
SLEEP_LED_PINS = (15, 16)
# SONAR SETTINGS
CENTER_DEG = 90
RIGHT_END_DEG = 0
LEFT_END_DEG = 180
STEP_DEG = 10
SETTLE_MS = 150
FIRST_MOVE_MS = 800
RAMP_MS = 40
CALIB_N = 10
CALIB_CM = 20.0
CALIB_TOL_CM = 5
CALIB_MAX_OFFSET_CM = 5
CLEAR_MS = 5000
PINGS_PER_ANGLE = 3
MIN_GOOD = 2
PING_GAP_MS = 60
ECHO_TIMEOUT_US = 30000
MIN_CM = 2
SCAN_MAX_CM = 45
SOUND_CM_PER_US = 0.0343
BASELINE_SWEEPS = 2
CHANGE_CM = 4
TRACK_DEG = 30          # tracking sweeps cover the last angle ± this
SAME_HOG_CM = 1.5       # changed angles this close to the nearest one see the same hedgehog
MIN_PULSE_US = 500
MAX_PULSE_US = 2500
# HOUSE SETTINGS (cm from the paper's bottom-left corner, as on our floor plan)
PAPER_W_CM = 29.7
PAPER_H_CM = 21.0
SENSOR_X_CM = 14.85     # centre of the long edge
SENSOR_Y_CM = -1.0      # the sensor sits just outside the paper
HOUSE_X0_CM = 1.5       # outer walls
HOUSE_X1_CM = 28.2
HOUSE_Y0_CM = 3.0
HOUSE_Y1_CM = 20.0
MID_X_CM = 14.85        # left rooms / right rooms wall
MID_Y_CM = 11.0         # top rooms / bottom rooms wall
WALL_MARGIN_CM = 1.0    # hysteresis: this far past a wall before it changes room
OUTSIDE_CM = 3.0        # further than this outside the house walls -> away
HOG_RADIUS_CM = 2.0     # the sonar sees the hedgehog's front: add this to reach its middle
LOST_SWEEPS = 2         # sweeps without the hedgehog before it counts as "away"
# GAME SETTINGS
MAX_LIVES = 5
START_LIVES = 3
LOW_LIVES = 1.5         # heartbeat + red blinking below this
KITCHEN_RATE = 2.0      # lives per minute (before the dwell boost)
BEDROOM_RATE = 0.5      # awake
ASLEEP_RATE = 4.0       # asleep
PLAYGROUND_RATE = -3.0
BATHROOM_RATE = 0.0
SLEEP_MS = 8000         # in bed this long -> asleep
DWELL_RAMP_S = 20       # the effect grows +100 % every this many seconds in the room
DWELL_MAX_X = 3         # ... up to this many times the base rate
REVIVE_MS = 10000       # after game over: a nap this long in the bedroom revives it
LIVES_EVERY_MS = 1000
# NEEDS SETTINGS (bars from 0 = empty to 1 = full; rates in bars per minute)
BAR_START = 0.7
BAR_FULL = 0.75         # both LEDs from here
BAR_HALF = 0.25         # one LED from here, none (and losing lives) below
FOOD_FILL = 1.0         # in the kitchen (before the dwell boost)
CLEAN_FILL = 1.0        # in the bathroom
SLEEP_FILL = 0.3        # in the bedroom, awake
ASLEEP_FILL = 1.2       # in the bedroom, asleep
FOOD_DRAIN = 0.25       # everywhere else
CLEAN_DRAIN = 0.15
SLEEP_DRAIN = 0.2
PLAYGROUND_DRAIN_X = 2  # playing drains all bars this many times faster
EMPTY_BAR_RATE = -1.0   # lives per minute for every empty bar
SOUND = True
BUZZ_DUTY = 8000        # loudness, 0-32768
RGB_MAX = 60            # brightness of the onboard RGB, 0-255
OLED_ADDR = 0x3C        # some modules are 0x3D
OLED_W = 128
OLED_H = 64
OLED_EVERY_MS = 150     # a redraw takes ~25 ms, so not on every wait() loop
FAN_360 = True          # continuous-rotation servo: spin. False: a normal servo, swing
FAN_SPIN_US = 1000      # 360 servo speed: 1500 = stop, 1000 / 2000 = full speed each way,
                        # 1300 = gentle. Beyond 1000-2000 our servo ignores the signal and stops.
FAN_MIN_DEG = 40        # normal servo: the fan swings between these
FAN_MAX_DEG = 140
FAN_PERIOD_MS = 2500    # one swing there and back
# =============================================================================

from machine import UART, Pin, PWM, I2C, time_pulse_us
from array import array
import framebuf
import neopixel
import math
import random
import time

HEAD = ("timestamp_ms", "config_")
KEEP = ("calib_", "baseline_", "room", "dwell_ms", "gameover", "revive", "newgame", "asleep",
        "fan", "muted")


class DataPort:
    """m4-sonar.py's data port; also takes "n" (new game), "m" / "u" (mute / unmute) and "f" (fan) from the laptop."""

    def __init__(self):
        self.uart = UART(DATA_UART, baudrate=DATA_BAUD, tx=DATA_TX_PIN, rx=DATA_RX_PIN)
        self.head = []
        self.keep = []
        self.recent = []
        self.new_game = False
        self.mute = None           # True / False when the laptop asked to (un)mute
        self.toggle_fan = False

    def poll(self):
        if not self.uart.any():
            return
        got = self.uart.read() or b""
        if b"n" in got:
            self.new_game = True
        if b"m" in got:
            self.mute = True
        if b"u" in got:
            self.mute = False
        if b"f" in got:
            self.toggle_fan = True
        if b"?" in got:
            for old in self.head + self.keep + self.recent:
                self.uart.write(old + "\n")

    def add(self, line):
        self.poll()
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
    line = " ".join(str(a) for a in args)
    _print(line)
    data.add(line)


data = DataPort()
_print("# sending data on the second USB-C port (GPIO{} TX, {} baud)".format(
    DATA_TX_PIN, DATA_BAUD))

trig = Pin(TRIG_PIN, Pin.OUT, value=0)
echo = Pin(ECHO_PIN, Pin.IN)
red = Pin(RED_PIN, Pin.OUT, value=0)
green = Pin(GREEN_PIN, Pin.OUT, value=0)
button = Pin(BUTTON_PIN, Pin.IN, Pin.PULL_UP)
pixel = neopixel.NeoPixel(Pin(RGB_PIN), 1)
buzzer = PWM(Pin(BUZZER_PIN), freq=1000, duty_u16=0)
bar_leds = {name: [Pin(p, Pin.OUT, value=0) for p in pins] for name, pins in
            (("food", FOOD_LED_PINS), ("clean", CLEAN_LED_PINS), ("sleep", SLEEP_LED_PINS))}

NAN = float("nan")
KITCHEN, BEDROOM, PLAYGROUND, BATHROOM = "kitchen", "bedroom", "playground", "bathroom"
AWAY = "away"
RATES = {KITCHEN: KITCHEN_RATE, BEDROOM: BEDROOM_RATE, PLAYGROUND: PLAYGROUND_RATE,
         BATHROOM: BATHROOM_RATE}
# need -> (the room that fills it, fill, drain)
NEEDS = {"food": (KITCHEN, FOOD_FILL, FOOD_DRAIN), "clean": (BATHROOM, CLEAN_FILL, CLEAN_DRAIN),
         "sleep": (BEDROOM, SLEEP_FILL, SLEEP_DRAIN)}

# (Hz, ms) - 0 Hz is a rest
ENTER_TUNE = {
    KITCHEN: [(523, 80), (659, 80), (784, 140)],
    BEDROOM: [(392, 160), (330, 160), (262, 300)],
    PLAYGROUND: [(880, 60), (0, 30), (880, 60), (1175, 140)],
    BATHROOM: [(1200, 60), (900, 60), (600, 60), (400, 160)],
    AWAY: [(300, 120), (0, 60), (300, 120)],
}
NOM = [(700, 40), (0, 50), (820, 40)]
SNORE = [(110, 400), (0, 200), (98, 500)]
DRIP = [(1500, 20), (0, 40), (1150, 25)]
HEARTBEAT = [(150, 60), (0, 110), (150, 70)]
HEART_UP = [(988, 60), (1319, 90)]
HEART_DOWN = [(300, 80), (200, 140)]
GAME_OVER = [(523, 220), (494, 220), (466, 220), (440, 600)]
HAPPY = [(523, 100), (659, 100), (784, 100), (1047, 260)]


def is_nan(x):
    return x != x


def median(values):
    s = sorted(values)
    mid = len(s) // 2
    return s[mid] if len(s) % 2 else (s[mid - 1] + s[mid]) / 2


def hue_to_rgb(hue):
    sector = int(hue * 6) % 6
    f = hue * 6 - int(hue * 6)
    return ((1, f, 0), (1 - f, 1, 0), (0, 1, f), (0, 1 - f, 1), (f, 0, 1), (1, 0, 1 - f))[sector]


class Effects:
    """LEDs and buzzer, updated from wait() so they keep moving during a sweep."""

    def __init__(self):
        self.notes = []
        self.note_end = 0
        self.mode = "setup"        # setup | <room> | gameover
        self.asleep = False
        self.gaining = False
        self.lives = START_LIVES
        self.flash_red = 0
        self.flash_green = 0
        self.next_sound = 0
        self.muted = False
        self.bars = {}

    def play(self, tune):
        if SOUND and not self.muted:
            self.notes = list(tune)
            self.note_end = 0

    def set_mute(self, muted, now):
        self.muted = muted
        if muted:
            self.notes = []
            buzzer.duty_u16(0)
        print("{},muted,{}".format(now, 1 if self.muted else 0))

    def flash(self, led, now):
        if led == "red":
            self.flash_red = time.ticks_add(now, 250)
        else:
            self.flash_green = time.ticks_add(now, 250)

    def tick(self, now):
        if time.ticks_diff(now, self.note_end) >= 0:
            if self.notes:
                hz, ms = self.notes.pop(0)
                if hz:
                    buzzer.freq(hz)
                    buzzer.duty_u16(BUZZ_DUTY)
                else:
                    buzzer.duty_u16(0)
                self.note_end = time.ticks_add(now, ms)
            else:
                buzzer.duty_u16(0)
                self.ambient(now)
        self.leds(now)

    def ambient(self, now):
        """The room's own sound every few seconds."""
        if time.ticks_diff(now, self.next_sound) < 0:
            return
        gap = 3000
        if self.mode in ("setup", "gameover"):
            return
        if self.lives < LOW_LIVES:
            self.play(HEARTBEAT)
            gap = int(400 + 800 * self.lives / LOW_LIVES)
        elif self.mode == KITCHEN:
            self.play(NOM)
            gap = 2500
        elif self.mode == BEDROOM and self.asleep:
            self.play(SNORE)
            gap = 3500
        elif self.mode == PLAYGROUND:
            self.play([(random.choice((660, 880, 990, 1175, 1320)), 50)])
            gap = random.choice((300, 500, 900))
        elif self.mode == BATHROOM:
            self.play(DRIP)
            gap = 2200
        self.next_sound = time.ticks_add(now, gap)

    def leds(self, now):
        m = self.mode
        if m == "setup":
            return                 # calibration / self-test drive the LEDs themselves
        t = now / 1000
        if m == KITCHEN:
            c, lvl = (1, 0.45, 0), 0.8 + 0.2 * math.sin(t * 9)
        elif m == BEDROOM:
            c = (0.5, 0.1, 1)
            lvl = (1 - math.cos(t * (1.2 if self.asleep else 3))) / 2 * (0.5 if self.asleep else 1)
        elif m == PLAYGROUND:
            c, lvl = hue_to_rgb((t / 2) % 1), 1
        elif m == BATHROOM:
            c, lvl = (0, 0.4, 1), 0.55 + 0.45 * math.sin(t * 4)
        elif m == "gameover":
            c, lvl = (1, 0, 0), (1 - math.cos(t * 2)) / 2
        else:
            c, lvl = (0, 0, 0), 0
        pixel[0] = tuple(int(x * lvl * RGB_MAX) for x in c)
        pixel.write()

        r = m == "gameover" or time.ticks_diff(self.flash_red, now) > 0
        if not r and self.lives < LOW_LIVES:
            period = 200 + 600 * self.lives / LOW_LIVES
            r = (now % int(period)) < period / 2
        g = time.ticks_diff(self.flash_green, now) > 0 or (self.gaining and m != "gameover")
        red.value(1 if r else 0)
        green.value(1 if g else 0)

        for name, value in self.bars.items():
            lit = 2 if value >= BAR_FULL else 1 if value >= BAR_HALF else 0
            for i, led in enumerate(bar_leds[name]):
                led.value(1 if i < lit else 0)

    def off(self):
        buzzer.duty_u16(0)
        pixel[0] = (0, 0, 0)
        pixel.write()
        red.value(0)
        green.value(0)
        for leds in bar_leds.values():
            for led in leds:
                led.value(0)


class SSD1306(framebuf.FrameBuffer):
    """SSD1306 OLED over I2C: the I2C part of micropython-lib's ssd1306.py (MIT),
    copied in so the board needs no extra file and MicroPico's Run just works."""

    def __init__(self, width, height, i2c, addr=0x3C):
        self.i2c = i2c
        self.addr = addr
        self.width = width
        self.height = height
        self.pages = height // 8
        self.buffer = bytearray(self.pages * width)
        self.temp = bytearray(2)
        self.write_list = [b"\x40", None]       # 0x40: "display data follows"
        super().__init__(self.buffer, width, height, framebuf.MONO_VLSB)
        for cmd in (
            0xAE,                    # display off
            0x20, 0x00,              # horizontal addressing
            0x40,                    # start line 0
            0xA1,                    # column 127 -> SEG0
            0xA8, height - 1,        # multiplex ratio
            0xC8,                    # scan from COM[N-1] to COM0
            0xD3, 0x00,              # display offset
            0xDA, 0x02 if width > 2 * height else 0x12,
            0xD5, 0x80,              # clock
            0xD9, 0xF1,              # pre-charge (internal VCC)
            0xDB, 0x30,              # VCOM deselect
            0x81, 0xFF,              # contrast
            0xA4,                    # show the RAM
            0xA6,                    # not inverted
            0xAD, 0x30,              # internal IREF
            0x8D, 0x14,              # charge pump on (internal VCC)
            0xAF,                    # display on
        ):
            self.write_cmd(cmd)
        self.fill(0)
        self.show()

    def write_cmd(self, cmd):
        self.temp[0] = 0x80
        self.temp[1] = cmd
        self.i2c.writeto(self.addr, self.temp)

    def show(self):
        x0 = (128 - self.width) // 2
        for cmd in (0x21, x0, x0 + self.width - 1, 0x22, 0, self.pages - 1):
            self.write_cmd(cmd)
        self.write_list[1] = self.buffer
        self.i2c.writevto(self.addr, self.write_list)

    # framebuf only has ellipse() and poly() from MicroPython 1.20 on: on older
    # firmware these slower Python versions (same arguments) are used instead.
    if not hasattr(framebuf.FrameBuffer, "ellipse"):
        def ellipse(self, x, y, xr, yr, c, f=False, m=0xF):
            # m: which quarters, bit 0 top right, 1 top left, 2 bottom left, 3 bottom right
            m = 0xF if m is None else m
            for dy in range(-yr, yr + 1):
                w = int(xr * math.sqrt(max(0, 1 - (dy / yr) ** 2)) + 0.5) if yr else xr
                right = (dy <= 0 and m & 1) or (dy >= 0 and m & 8)
                left = (dy <= 0 and m & 2) or (dy >= 0 and m & 4)
                if f:
                    if left or right:
                        x0 = x - w if left else x
                        self.hline(x0, y + dy, (x + w if right else x) - x0 + 1, c)
                else:
                    if right:
                        self.pixel(x + w, y + dy, c)
                    if left:
                        self.pixel(x - w, y + dy, c)
            if not f:            # also column by column, so the flat parts have no gaps
                for dx in range(-xr, xr + 1):
                    h = int(yr * math.sqrt(max(0, 1 - (dx / xr) ** 2)) + 0.5) if xr else yr
                    if m & (1 if dx >= 0 else 2):
                        self.pixel(x + dx, y - h, c)
                    if m & (8 if dx >= 0 else 4):
                        self.pixel(x + dx, y + h, c)

    if not hasattr(framebuf.FrameBuffer, "poly"):
        def poly(self, x, y, coords, c, f=False):
            n = len(coords) // 2
            pts = [(coords[2 * i], coords[2 * i + 1]) for i in range(n)]
            if f:                # scanline fill
                ys = [p[1] for p in pts]
                for py in range(min(ys), max(ys) + 1):
                    xs = []
                    for i in range(n):
                        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
                        if y0 <= py < y1 or y1 <= py < y0:
                            xs.append(x0 + (py - y0) * (x1 - x0) / (y1 - y0))
                    xs.sort()
                    for k in range(0, len(xs) - 1, 2):
                        a, b = int(xs[k] + 0.5), int(xs[k + 1] + 0.5)
                        self.hline(x + a, y + py, b - a + 1, c)
            for i in range(n):   # the outline (also crisp edges for the fill)
                (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
                self.line(x + x0, y + y0, x + x1, y + y1, c)


class Screen:
    """The hedgehog on the OLED: side view, facing left, like a pixel-art sprite
    (quills on the back, a smooth face and snout, little feet). Redrawn from
    wait() every OLED_EVERY_MS."""

    BX, BY = 74, 33            # middle of the body
    RX, RY, RY_LOW = 32, 21, 11
    FACE = (-19, 4, 13, 9)     # relative to the body: x, y, rx, ry
    SNOUT = array("h", (-28, -2, -44, 8, -43, 11, -26, 13))

    def __init__(self):
        self.msg = ""
        self.next = 0
        try:
            i2c = I2C(0, sda=Pin(OLED_SDA_PIN), scl=Pin(OLED_SCL_PIN), freq=400000)
            self.oled = SSD1306(OLED_W, OLED_H, i2c, addr=OLED_ADDR)
        except OSError:
            self.oled = None
            print("# no screen on GPIO{} / GPIO{}: running without it".format(
                OLED_SDA_PIN, OLED_SCL_PIN))
        rx, ry, low = self.RX, self.RY, self.RY_LOW

        def rim(deg, grow=0):
            a = math.radians(deg)
            r = ry if math.sin(a) < 0 else low
            return int((rx + grow) * math.cos(a)), int((r + grow) * math.sin(a))

        # spikes all along the back, from the forehead round to the tail
        self.spikes = []
        for k, deg in enumerate(range(200, 384, 10)):
            tip = rim(deg + 3, (8, 5, 7)[k % 3])
            self.spikes.append(array("h", rim(deg - 5) + tip + rim(deg + 5)))
        # the quills' texture: dark 2x2 blocks in slanted rows, away from the face
        fx_, fy_, frx, fry = self.FACE
        self.quills = []
        for row, y in enumerate(range(-ry + 2, low - 1, 3)):
            for x in range(-rx + 2 + row * 2 % 5, rx - 2, 5):
                if ((x / rx) ** 2 + (y / (ry if y < 0 else low)) ** 2 < 0.85
                        and ((x - fx_) / (frx + 3)) ** 2 + ((y - fy_) / (fry + 3)) ** 2 > 1):
                    self.quills.append((x, y))

    def tick(self, now):
        if self.oled is None or time.ticks_diff(now, self.next) < 0:
            return
        self.next = time.ticks_add(now, OLED_EVERY_MS)
        o = self.oled
        o.fill(0)
        self.draw(o, now / 1000)
        if self.msg and fx.mode in ("setup", AWAY):
            o.text(self.msg, max(0, (OLED_W - 8 * len(self.msg)) // 2), OLED_H - 8)
        o.show()

    def draw(self, o, t):
        m = fx.mode
        asleep = m == BEDROOM and fx.asleep
        worried = m in RATES and not asleep and fx.lives < LOW_LIVES
        bx, by = self.BX, self.BY
        ground = by + self.RY_LOW + 7
        for x in range(20, 124, 4):
            o.hline(x, ground, 2, 1)
        if m == AWAY:
            o.text("?", bx - 4, by - 4)
            return
        if m == PLAYGROUND and not worried:
            by -= int(4 * abs(math.sin(t * 6)))
        elif asleep:
            by += int(t % 3 < 1.5)

        # feet, the spiky back, then the quills' texture
        for dx in (-26, -14, 8, 20):
            o.fill_rect(bx + dx, by + self.RY_LOW - 2, 6, ground - by - self.RY_LOW, 1)
        for pts in self.spikes:
            o.poly(bx, by, pts, 1, True)
        o.ellipse(bx, by, self.RX, self.RY, 1, True, 3)
        o.ellipse(bx, by, self.RX, self.RY_LOW, 1, True, 12)
        for x, y in self.quills:
            o.fill_rect(bx + x, by + y, 2, 2, 0)
            o.pixel(bx + x + 2, by + y - 1, 0)

        # the smooth face and snout, with a dark line where the quills start
        fx_, fy_, frx, fry = self.FACE
        fx_ += bx
        fy_ += by
        o.ellipse(fx_ + 1, fy_ - 1, frx + 2, fry + 2, 0, True, 1)
        o.ellipse(fx_, fy_, frx, fry, 1, True)
        o.poly(bx, by, self.SNOUT, 1, True)
        nx, ny = bx - 44, by + 9
        o.fill_rect(nx - 2, ny - 2, 4, 4, 1)          # nose
        o.pixel(nx - 2, ny - 2, 0)

        ex, ey = fx_ - 3, fy_ - 2
        if m == "gameover":
            o.line(ex - 3, ey - 3, ex + 3, ey + 3, 0)
            o.line(ex - 3, ey + 3, ex + 3, ey - 3, 0)
        elif asleep or (t % 4) < 0.2:
            o.ellipse(ex, ey, 3, 2, 0, False, 12)
        elif m == BEDROOM:
            o.fill_rect(ex - 3, ey - 1, 7, 3, 0)
        else:
            o.fill_rect(ex - 2, ey - 3, 4, 6, 0)
            o.pixel(ex, ey - 2, 1)                     # shine
        if worried:
            o.line(ex - 4, ey - 6, ex + 3, ey - 8, 0)

        mx, my = bx - 34, by + 12
        if m == "gameover":
            o.hline(mx - 3, my, 7, 0)
        elif worried or m == BATHROOM:
            o.ellipse(mx, my + 2, 3, 2, 0, False, 3)
        elif m == PLAYGROUND:
            o.ellipse(mx, my - 1, 4, 3, 0, True, 12)
        elif m == KITCHEN:
            if int(t * 4) % 2:
                o.ellipse(mx, my, 2, 2, 0, True)
            else:
                o.hline(mx - 2, my, 5, 0)
        elif m == BEDROOM and not asleep:
            o.ellipse(mx, my, 2, 2, 0, True)
        else:
            o.ellipse(mx, my - 1, 3, 2, 0, False, 12)

        if asleep:
            for i in range(int(t * 2) % 3 + 1):
                o.text("Z" if i == 2 else "z", 4 + i * 9, max(0, by - 14 - i * 8))
        elif worried:
            o.ellipse(bx - 40, by - 8, 2, 3, 1, True)
            o.pixel(bx - 40, by - 12, 1)
        elif m == KITCHEN:
            ax, ay = 10, ground - 5
            o.ellipse(ax, ay, 4, 4, 1, True)
            o.vline(ax, ay - 7, 3, 1)
            o.pixel(ax + 1, ay - 7, 1)
            if int(t * 4) % 2:
                o.fill_rect(ax + 3, ay - 2, 2, 3, 0)
        elif m == BATHROOM:
            for x0, ph in ((8, 0), (24, 0.5), (124, 0.25)):
                y = int(((t * 0.8 + ph) % 1) * ground)
                o.ellipse(x0, y, 1, 2, 1, True)
                o.pixel(x0, y - 3, 1)

    def off(self):
        if self.oled:
            self.oled.fill(0)
            self.oled.show()
            self.oled = None


fx = Effects()
screen = Screen()
house = None
pressed_at = None


def wait(ms):
    """sleep_ms that keeps the LEDs, screen, fan, buzzer, lives, button and laptop commands going."""
    global pressed_at
    end = time.ticks_add(time.ticks_ms(), ms)
    while True:
        now = time.ticks_ms()
        fx.tick(now)
        screen.tick(now)
        fan.tick(now)
        data.poll()
        if data.mute is not None:
            fx.set_mute(data.mute, now)
            data.mute = None
        if data.toggle_fan:
            data.toggle_fan = False
            fan.toggle(now)
        if house:
            house.tick(now)
            if button.value() == 0:
                if pressed_at is None:
                    pressed_at = now
                elif pressed_at != -1 and time.ticks_diff(now, pressed_at) > 50:
                    pressed_at = -1        # once per press, not again while held
                    house.new_game(now)
            else:
                pressed_at = None
            if data.new_game:
                data.new_game = False
                house.new_game(now)
        left = time.ticks_diff(end, now)
        if left <= 0:
            return
        time.sleep_ms(min(left, 10))


def duty_for(angle):
    pulse_us = MIN_PULSE_US + (MAX_PULSE_US - MIN_PULSE_US) * angle / 180
    return int(pulse_us / 20000 * 65535)


# never deinit'ed: see the note at PWM(...) in m4-sonar.py
servo = PWM(Pin(SERVO_PIN), freq=50, duty_u16=duty_for(CENTER_DEG))
servo_at = CENTER_DEG


def write_angle(angle):
    global servo_at
    servo.duty_u16(duty_for(angle))
    servo_at = angle


class Fan:
    """The bedroom fan: a 360 servo spinning at FAN_SPIN_US, or a normal one
    swinging between FAN_MIN_DEG and FAN_MAX_DEG."""

    def __init__(self):
        # 360 servo: no pulses at all = stopped (a 1500 us pulse can still creep)
        self.servo = PWM(Pin(FAN_PIN), freq=50, duty_u16=0 if FAN_360 else duty_for(FAN_MIN_DEG))
        self.on = False

    def toggle(self, now):
        self.on = not self.on
        if FAN_360:
            self.servo.duty_u16(int(FAN_SPIN_US / 20000 * 65535) if self.on else 0)
        print("{},fan,{}".format(now, 1 if self.on else 0))

    def tick(self, now):
        if self.on and not FAN_360:
            swing = (1 - math.cos(2 * math.pi * (now % FAN_PERIOD_MS) / FAN_PERIOD_MS)) / 2
            self.servo.duty_u16(duty_for(FAN_MIN_DEG + (FAN_MAX_DEG - FAN_MIN_DEG) * swing))

    def off(self):
        self.on = False
        self.servo.duty_u16(0 if FAN_360 else duty_for(FAN_MIN_DEG))


fan = Fan()


def move_to(angle):
    step = STEP_DEG if angle > servo_at else -STEP_DEG
    for a in range(servo_at + step, angle, step):
        write_angle(a)
        wait(RAMP_MS)
    write_angle(angle)
    wait(SETTLE_MS)


def ping_us():
    trig.value(0)
    time.sleep_us(2)
    trig.value(1)
    time.sleep_us(10)
    trig.value(0)
    return time_pulse_us(echo, 1, ECHO_TIMEOUT_US)


def read_cm():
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


def calibrate():
    print("# calibrating: keep the object at {:.0f} cm, straight ahead".format(CALIB_CM))
    screen.msg = "object at {:.0f}cm".format(CALIB_CM)
    red.value(1)
    green.value(1)
    samples = []
    while len(samples) < CALIB_N:
        wait(PING_GAP_MS)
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
    good = []
    for i in range(PINGS_PER_ANGLE):
        if i:
            wait(PING_GAP_MS)
        cm, _ = read_cm()
        if cm is not None:
            good.append(cm)
    return median(good) - offset if len(good) >= MIN_GOOD else NAN


def is_changed(cm, base):
    if is_nan(cm):
        return False
    if is_nan(base):
        return True
    return base - cm > CHANGE_CM


def to_paper(cm, angle):
    """Sonar reading -> cm on the paper, from its bottom-left corner."""
    if is_nan(cm) or is_nan(angle):
        return NAN, NAN
    a = math.radians(angle)
    r = cm + HOG_RADIUS_CM
    return SENSOR_X_CM + r * math.cos(a), SENSOR_Y_CM + r * math.sin(a)


def area(x, y):
    """Our floor plan: which room (or away) x, y is in."""
    if (x < HOUSE_X0_CM - OUTSIDE_CM or x > HOUSE_X1_CM + OUTSIDE_CM
            or y > HOUSE_Y1_CM + OUTSIDE_CM):
        return AWAY
    if x < MID_X_CM:
        return KITCHEN if y >= MID_Y_CM else BEDROOM
    return PLAYGROUND if y >= MID_Y_CM else BATHROOM


class House:
    """Which room the hedgehog is in, and its lives."""

    def __init__(self, now):
        self.games = 0
        self.new_game(now)

    def new_game(self, now):
        self.games += 1
        self.lives = START_LIVES
        self.dead = False
        self.asleep = False
        self.room = None
        self.since = now
        self.last = now
        self.last_print = now
        self.last_bars = now
        self.lost = 0
        self.bars = fx.bars = {name: BAR_START for name in NEEDS}
        fx.mode = AWAY
        fx.lives = self.lives
        fx.gaining = False
        fx.play(HAPPY)
        print("{},newgame,{}".format(now, self.games))
        print("{},lives,{:.2f}".format(now, self.lives))
        self.print_bars(now)

    def classify(self, x, y):
        if is_nan(x):
            self.lost += 1
            return self.room if self.lost < LOST_SWEEPS else AWAY
        self.lost = 0
        m = WALL_MARGIN_CM
        for dx, dy in ((0, 0), (m, 0), (-m, 0), (0, m), (0, -m)):
            if self.room is not None and area(x + dx, y + dy) == self.room:
                return self.room   # still within WALL_MARGIN_CM of its room
        return area(x, y)

    def boost(self, now):
        dwell_s = time.ticks_diff(now, self.since) / 1000
        return min(1 + dwell_s / DWELL_RAMP_S, DWELL_MAX_X)

    def rate(self, now):
        if self.dead:
            return 0
        r = EMPTY_BAR_RATE * sum(1 for v in self.bars.values() if v < BAR_HALF)
        if self.room in RATES:
            if self.room == BEDROOM:
                base = ASLEEP_RATE if self.asleep else BEDROOM_RATE
            else:
                base = RATES[self.room]
            r += base * self.boost(now)
        return r

    def update_bars(self, now, dt):
        for name, (room, fill, drain) in NEEDS.items():
            if self.room == room:
                d = (ASLEEP_FILL if room == BEDROOM and self.asleep else fill) * self.boost(now)
            else:
                d = -drain * (PLAYGROUND_DRAIN_X if self.room == PLAYGROUND else 1)
            self.bars[name] = max(0.0, min(1.0, self.bars[name] + d * dt / 60000))
        if time.ticks_diff(now, self.last_bars) >= LIVES_EVERY_MS:
            self.print_bars(now)

    def print_bars(self, now):
        self.last_bars = now
        for name in NEEDS:
            print("{},bar_{},{:.2f}".format(now, name, self.bars[name]))

    def tick(self, now):
        dt = time.ticks_diff(now, self.last)
        if dt < 100:
            return
        self.last = now
        dwell = time.ticks_diff(now, self.since)
        if self.room == BEDROOM and not self.asleep and dwell >= SLEEP_MS:
            self.asleep = fx.asleep = True
            print("{},asleep,1".format(now))
        if self.dead:
            if self.room == BEDROOM and dwell >= REVIVE_MS:
                self.dead = False
                self.lives = START_LIVES
                self.since = now
                fx.mode = BEDROOM
                fx.play(HAPPY)
                print("{},revive,1".format(now))
                print("{},lives,{:.2f}".format(now, self.lives))
            return
        self.update_bars(now, dt)
        r = self.rate(now)
        fx.gaining = r > 0
        if r == 0:
            return
        old = self.lives
        self.lives = max(0.0, min(float(MAX_LIVES), self.lives + r * dt / 60000))
        fx.lives = self.lives
        if int(self.lives) > int(old):
            fx.flash("green", now)
            fx.play(HAPPY if self.lives >= MAX_LIVES else HEART_UP)
            print("{},heart,1".format(now))
        elif math.ceil(self.lives) < math.ceil(old):
            fx.flash("red", now)
            fx.play(HEART_DOWN)
            print("{},heart,-1".format(now))
        if self.lives <= 0:
            self.dead = True
            fx.mode = "gameover"
            fx.gaining = False
            fx.play(GAME_OVER)
            print("{},lives,0.00".format(now))
            print("{},gameover,1".format(now))
            return
        if time.ticks_diff(now, self.last_print) >= LIVES_EVERY_MS:
            self.last_print = now
            print("{},lives,{:.2f}".format(now, self.lives))

    def update(self, now, cm, angle):
        """Once per sweep, with the hedgehog's position (NAN if not found)."""
        self.tick(now)
        x, y = to_paper(cm, angle)
        if not is_nan(x):
            print("{},hog_x,{:.1f}".format(now, x))
            print("{},hog_y,{:.1f}".format(now, y))
        room = self.classify(x, y)
        if room != self.room:
            if self.room is not None:
                print("{},dwell_ms,{}".format(now, time.ticks_diff(now, self.since)))
            self.room = room
            self.since = now
            self.asleep = fx.asleep = False
            if not self.dead:
                fx.mode = room
                fx.next_sound = time.ticks_add(now, 1500)
                fx.play(ENTER_TUNE[room])
            print("{},room,{}".format(now, room))
        print("{},lives,{:.2f}".format(now, self.lives))
        self.last_print = now
        self.print_bars(now)


def self_test():
    for led in (red, green, red, green):
        led.value(1)
        wait(250)
        led.value(0)
        wait(100)
    for c in ((RGB_MAX, 0, 0), (0, RGB_MAX, 0), (0, 0, RGB_MAX), (0, 0, 0)):
        pixel[0] = c
        pixel.write()
        wait(200)
    for name in NEEDS:
        for led in bar_leds[name]:
            led.value(1)
            wait(150)
        for led in bar_leds[name]:
            led.value(0)
    fx.play(HAPPY)
    wait(700)


def sweep_order(all_angles, target_angle, sweep):
    if is_nan(target_angle):
        return all_angles if sweep % 2 == 0 else all_angles[::-1]
    target_angle = round(target_angle / STEP_DEG) * STEP_DEG
    lo = max(min(all_angles), target_angle - TRACK_DEG)
    hi = min(max(all_angles), target_angle + TRACK_DEG)
    window = [a for a in all_angles if lo <= a <= hi]
    # start from the end the servo is closest to
    return window if abs(servo_at - lo) <= abs(servo_at - hi) else window[::-1]


def main():
    global house
    self_test()
    step = STEP_DEG if LEFT_END_DEG > RIGHT_END_DEG else -STEP_DEG
    all_angles = sorted(range(RIGHT_END_DEG, LEFT_END_DEG + step, step))
    print("timestamp_ms,sensor,value")
    write_angle(CENTER_DEG)
    wait(FIRST_MOVE_MS)
    offset = calibrate()

    print("# calibration done: take the object OUT, keep the house EMPTY "
          "for the first {} sweeps (baseline)".format(BASELINE_SWEEPS))
    screen.msg = "keep it EMPTY"
    for _ in range(CLEAR_MS // 500):
        green.value(1)
        wait(250)
        green.value(0)
        wait(250)
    move_to(RIGHT_END_DEG)

    history = {a: [] for a in all_angles}
    baseline = None
    sweep = 0
    target_angle = NAN
    try:
        while True:
            order = sweep_order(all_angles, target_angle, sweep) if baseline else (
                all_angles if sweep % 2 == 0 else all_angles[::-1])
            print("{},sweep,{}".format(time.ticks_ms(), sweep))
            target_cm, target_angle = NAN, NAN
            hits = []
            for angle in order:
                if abs(angle - servo_at) > STEP_DEG:
                    move_to(angle)
                else:
                    write_angle(angle)
                    wait(SETTLE_MS)
                cm = measure_angle(offset)
                now = time.ticks_ms()
                print("{},scan_{},{:.1f}".format(now, angle, cm))
                if baseline is None:
                    history[angle].append(cm)
                    continue
                if is_changed(cm, baseline[angle]):
                    print("{},changed,{}".format(now, angle))
                    hits.append((cm, angle))
                    if is_nan(target_cm) or cm < target_cm:
                        target_cm, target_angle = cm, angle

            # the beam is ~30° wide, so 2-3 angles see the hedgehog: its middle is
            # their average angle (the nearest one alone jumps ~2.5 cm per sweep)
            same = [a for c, a in hits if c - target_cm <= SAME_HOG_CM]
            if same:
                target_angle = sum(same) / len(same)

            sweep += 1
            now = time.ticks_ms()
            if baseline is None:
                if sweep == BASELINE_SWEEPS:
                    baseline = {}
                    for a in all_angles:
                        good = [x for x in history[a] if not is_nan(x)]
                        baseline[a] = median(good) if good else NAN
                        print("{},baseline_{},{:.1f}".format(now, a, baseline[a]))
                    house = House(now)
                    print("# baseline done, put the hedgehog in the house")
                    screen.msg = "put hog in!"
                continue
            print("{},target_angle,{:.0f}".format(now, target_angle))
            print("{},target_cm,{:.1f}".format(now, target_cm))
            house.update(now, target_cm, target_angle)
    except KeyboardInterrupt:
        pass
    finally:
        h, house = house, None
        fx.notes = []
        fx.mode = "setup"
        fx.off()
        screen.off()
        fan.off()
        move_to(CENTER_DEG)
        print("# stopped after {} sweeps, holding 90 degrees".format(sweep))
        if h:
            print("# games: {}, lives at the end: {:.2f}".format(h.games, h.lives))


try:
    for name, value in (("max_cm", SCAN_MAX_CM),
                        ("baseline_sweeps", BASELINE_SWEEPS), ("calib_cm", CALIB_CM),
                        ("calib_n", CALIB_N), ("clear_ms", CLEAR_MS), ("change_cm", CHANGE_CM),
                        ("step_deg", STEP_DEG), ("paper_w_cm", PAPER_W_CM),
                        ("paper_h_cm", PAPER_H_CM), ("sensor_x_cm", SENSOR_X_CM),
                        ("sensor_y_cm", SENSOR_Y_CM), ("house_x0_cm", HOUSE_X0_CM),
                        ("house_x1_cm", HOUSE_X1_CM), ("house_y0_cm", HOUSE_Y0_CM),
                        ("house_y1_cm", HOUSE_Y1_CM), ("mid_x_cm", MID_X_CM),
                        ("mid_y_cm", MID_Y_CM),
                        ("wall_margin_cm", WALL_MARGIN_CM), ("hog_radius_cm", HOG_RADIUS_CM),
                        ("max_lives", MAX_LIVES),
                        ("start_lives", START_LIVES), ("low_lives", LOW_LIVES),
                        ("kitchen_rate", KITCHEN_RATE), ("bedroom_rate", BEDROOM_RATE),
                        ("asleep_rate", ASLEEP_RATE), ("playground_rate", PLAYGROUND_RATE),
                        ("bathroom_rate", BATHROOM_RATE), ("sleep_ms", SLEEP_MS),
                        ("dwell_ramp_s", DWELL_RAMP_S), ("dwell_max_x", DWELL_MAX_X),
                        ("revive_ms", REVIVE_MS), ("bar_start", BAR_START),
                        ("bar_full", BAR_FULL), ("bar_half", BAR_HALF), ("food_fill", FOOD_FILL),
                        ("clean_fill", CLEAN_FILL), ("sleep_fill", SLEEP_FILL),
                        ("asleep_fill", ASLEEP_FILL), ("food_drain", FOOD_DRAIN),
                        ("clean_drain", CLEAN_DRAIN), ("sleep_drain", SLEEP_DRAIN),
                        ("playground_drain_x", PLAYGROUND_DRAIN_X),
                        ("empty_bar_rate", EMPTY_BAR_RATE)):
        print("{},config_{},{}".format(time.ticks_ms(), name, value))
    main()
finally:
    print("# board stopped")
