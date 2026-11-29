# morse-beacon.py  -  Day 1 extension  ·  type a message, the LED blinks it in Morse
# =============================================================================
# WHAT IT DOES
#   Type a message in the REPL and press Enter: the onboard RGB LED and the
#   breadboard LED both blink it in Morse code
#   and the REPL shows each letter's dots and dashes as it goes.
#   Press the button (or Enter on an empty line) to repeat the last message.
#   Stop it with Ctrl-C in the REPL, or the MicroPico stop button.
#
# WIRING - same as button.py (all optional: the onboard RGB LED needs none)
#   GPIO5 ---[ 220-330 ohm ]--- LED --- GND
#   One leg of the button --- GPIO4, other leg --- GND (internal pull-up)
#
# PIN CONFIGURATION  ->  change these if your board is wired differently
LED_PIN = 5
RGB_PIN = 48           # onboard WS2812, blinks along with the breadboard LED
RGB_COLOR = (0, 0, 40) # (red, green, blue), each 0-255. 255 is blinding - stay low
BUTTON_PIN = 4
UNIT_MS = 120          # length of one dot. Everything else is a multiple of it
DEBOUNCE_MS = 30
# =============================================================================

from machine import Pin
import neopixel
import select
import sys
import time

led = Pin(LED_PIN, Pin.OUT)
pixel = neopixel.NeoPixel(Pin(RGB_PIN), 1)
button = Pin(BUTTON_PIN, Pin.IN, Pin.PULL_UP)

# International Morse timing, in units: dot 1, dash 3, gap inside a letter 1,
# gap between letters 3, gap between words 7.
DOT, DASH = 1, 3
SYMBOL_GAP, LETTER_GAP, WORD_GAP = 1, 3, 7

CODE = {
    "A": ".-",    "B": "-...",  "C": "-.-.",  "D": "-..",   "E": ".",
    "F": "..-.",  "G": "--.",   "H": "....",  "I": "..",    "J": ".---",
    "K": "-.-",   "L": ".-..",  "M": "--",    "N": "-.",    "O": "---",
    "P": ".--.",  "Q": "--.-",  "R": ".-.",   "S": "...",   "T": "-",
    "U": "..-",   "V": "...-",  "W": ".--",   "X": "-..-",  "Y": "-.--",
    "Z": "--..",
    "0": "-----", "1": ".----", "2": "..---", "3": "...--", "4": "....-",
    "5": ".....", "6": "-....", "7": "--...", "8": "---..", "9": "----.",
    ".": ".-.-.-", ",": "--..--", "?": "..--..", "!": "-.-.--", "/": "-..-.",
}


def light(on):
    led.value(1 if on else 0)
    pixel[0] = RGB_COLOR if on else (0, 0, 0)
    pixel.write()


def blink(units):
    light(True)
    time.sleep_ms(units * UNIT_MS)
    light(False)


def send(message):
    words = message.upper().split()
    for w, word in enumerate(words):
        if w > 0:
            # The last letter already waited LETTER_GAP; top it up to a word gap.
            time.sleep_ms((WORD_GAP - LETTER_GAP) * UNIT_MS)
            print("   /")
        for letter in word:
            symbols = CODE.get(letter)
            if symbols is None:
                print("   {}  (no Morse for this, skipped)".format(letter))
                continue
            print("   {}  {}".format(letter, symbols))
            for i, s in enumerate(symbols):
                if i > 0:
                    time.sleep_ms(SYMBOL_GAP * UNIT_MS)
                blink(DOT if s == "." else DASH)
            time.sleep_ms(LETTER_GAP * UNIT_MS)


# input() would freeze the program until Enter, so the button could never be
# read. Instead we poll the keyboard and the button together, reading one
# character at a time and echoing it ourselves.
keyboard = select.poll()
keyboard.register(sys.stdin, select.POLLIN)


def prompt():
    sys.stdout.write("message> ")


print("Morse beacon on GPIO{}, repeat button on GPIO{}.  Ctrl-C to stop.".format(LED_PIN, BUTTON_PIN))
print("{} ms per dot = about {} words per minute.".format(UNIT_MS, 1200 // UNIT_MS))

last_message = ""
typed = ""
prev_ch = ""
last_button = button.value()
last_edge = time.ticks_ms()
prompt()

try:
    while True:
        if keyboard.poll(10):
            ch = sys.stdin.read(1)
            if ch == "\n" and prev_ch == "\r":
                pass                            # second half of a \r\n Enter
            elif ch in "\r\n":
                print()
                if typed.strip():
                    last_message = typed
                if last_message:
                    send(last_message)
                    print("done - button or Enter repeats it")
                typed = ""
                prompt()
            elif ch in "\x08\x7f":
                if typed:
                    typed = typed[:-1]
                    sys.stdout.write("\b \b")
            else:
                typed += ch
                sys.stdout.write(ch)
            prev_ch = ch

        state = button.value()
        now = time.ticks_ms()
        if state != last_button and time.ticks_diff(now, last_edge) > DEBOUNCE_MS:
            last_edge = now
            last_button = state
            if state == 0 and last_message:     # pressed reads 0 (pull-up)
                print()
                print("repeat: {}".format(last_message))
                send(last_message)
                print("done")
                prompt()
                sys.stdout.write(typed)

except KeyboardInterrupt:
    light(False)
    print()
    print("stopped - LEDs off")
