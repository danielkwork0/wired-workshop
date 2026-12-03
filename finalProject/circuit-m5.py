import os

W, H = 1800, 1010
INK = "#1d1d1f"
RED, ORANGE, BLUE, GREEN, GOLD, BROWN = "#d62728", "#e07b00", "#1f77b4", "#2ca02c", "#d4a017", "#8c564b"
out = []


def line(pts, color=INK, w=3, hops=()):
    d = f"M{pts[0][0]},{pts[0][1]}"
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        hs = sorted(h for h in hops if y0 == y1 and min(x0, x1) < h < max(x0, x1))
        if x1 < x0:
            hs = hs[::-1]
        for h in hs:
            s = 1 if x1 > x0 else -1
            d += f" L{h - 9 * s},{y0} A9,9 0 0 {1 if s > 0 else 0} {h + 9 * s},{y0}"
        d += f" L{x1},{y1}"
    out.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linejoin="round"/>')


def dot(x, y, c=INK):
    out.append(f'<circle cx="{x}" cy="{y}" r="6" fill="{c}"/>')


def text(x, y, s, size=17, color=INK, anchor="start", weight="normal"):
    out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>')


def box(x, y, w, h, fill, stroke="#2b3a55", r=10):
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="2.5"/>')


def res_h(x, y, label, color, label_above=True):
    box(x, y - 13, 80, 26, "#fff", INK, 2)
    if label:
        text(x + 40, y - 20 if label_above else y + 34, label, 15, INK, "middle", "bold")


def res_v(x, y, label):
    box(x - 13, y, 26, 90, "#fff", INK, 2)
    text(x + 22, y + 40, label.split()[0], 15, INK, "start", "bold")
    text(x + 22, y + 60, label.split()[1], 15, INK, "start", "bold")


def led(x, y, fill):
    out.append(f'<polygon points="{x},{y - 14} {x + 28},{y} {x},{y + 14}" fill="{fill}" stroke="{INK}" stroke-width="2"/>'
               f'<path d="M{x + 28},{y - 14} V{y + 14}" stroke="{INK}" stroke-width="3"/>'
               f'<path d="M{x + 8},{y - 20} l8,-10 M{x + 18},{y - 20} l8,-10" stroke="{fill}" stroke-width="2.5"/>')


def pin(x, y, label, side):
    dot(x, y, GOLD)
    if side == "L":
        text(x + 12, y + 6, label, 17, "#fff")
    else:
        text(x - 12, y + 6, label, 17, "#fff", "end")


GND_Y = 950
ESP_L, ESP_R = 640, 900
BUS_L, BUS_R = 380, 1200

# ---------------------------------------------------------------- ESP32
box(ESP_L, 40, ESP_R - ESP_L, 880, "#2b2b2b", INK, 14)
text(770, 80, "ESP32-S3", 26, "#fff", "middle", "bold")
text(770, 104, "DevKitC", 15, "#bbb", "middle")
box(60, 770, 300, 150, "#f6f6f8")
text(75, 798, "On the board, no wiring:", 16, INK, "start", "bold")
out.append('<circle cx="84" cy="826" r="9" fill="#c38cff" stroke="#1d1d1f" stroke-width="2"/>')
text(100, 832, "RGB LED GPIO48: room colour", 15)
text(75, 862, "USB-C native → MicroPico", 15)
text(75, 890, "USB-C UART (GPIO43/44) → laptop", 15)
text(75, 910, "data for m5-house.html", 15)

# ---------------------------------------------------------------- HC-SR04 + divider
box(60, 60, 270, 280, "#e8f0fb")
text(195, 50, "HC-SR04 (on sweep servo)", 18, INK, "middle", "bold")
for cy, lab in ((150, "T"), (260, "R")):
    out.append(f'<circle cx="125" cy="{cy}" r="42" fill="#cfd6df" stroke="#555" stroke-width="2.5"/>')
    text(125, cy + 6, lab, 18, INK, "middle")
for y, lab in ((110, "VCC"), (170, "TRIG"), (230, "ECHO"), (300, "GND")):
    text(318, y + 6, lab, 17, INK, "end")
oled_hops = (BUS_L,)
line([(330, 110), (ESP_L, 110)], RED)
text(485, 100, "5 V (USB)", 15, RED, "middle")
line([(330, 170), (ESP_L, 170)], BLUE)
text(485, 160, "TRIG", 15, BLUE, "middle")
line([(330, 230), (420, 230)], GREEN)
res_h(420, 230, "R1 1 kΩ", GREEN)
line([(500, 230), (ESP_L, 230)], GREEN)
dot(540, 230)
text(590, 220, "≈3.3 V", 15, GREEN, "middle")
text(352, 256, "5 V", 15, GREEN)
line([(540, 230), (540, 255)], GREEN)
res_v(540, 255, "R2 2kΩ")
line([(540, 345), (540, 410), (BUS_L, 410)])
dot(BUS_L, 410)
line([(330, 300), (BUS_L, 300)])
dot(BUS_L, 300)
pin(ESP_L, 110, "5V", "L")
pin(ESP_L, 170, "GPIO17", "L")
pin(ESP_L, 230, "GPIO18", "L")

# ---------------------------------------------------------------- OLED
box(60, 470, 270, 260, "#eef7ee")
text(195, 462, "SSD1306 OLED 128×64", 18, INK, "middle", "bold")
out.append('<rect x="85" y="500" width="150" height="90" rx="4" fill="#0b1a2a" stroke="#555" stroke-width="2"/>')
text(160, 552, "hedgehog face", 14, "#7fd1ff", "middle")
text(160, 620, "I²C addr 0x3C", 14, "#555", "middle")
for y, lab in ((520, "VCC"), (580, "SDA"), (640, "SCL"), (700, "GND")):
    text(318, y + 6, lab, 17, INK, "end")
line([(330, 520), (ESP_L, 520)], ORANGE, hops=oled_hops)
text(510, 510, "3.3 V", 15, ORANGE, "middle")
line([(330, 580), (ESP_L, 580)], BLUE, hops=oled_hops)
text(510, 570, "SDA", 15, BLUE, "middle")
line([(330, 640), (ESP_L, 640)], BLUE, hops=oled_hops)
text(510, 630, "SCL", 15, BLUE, "middle")
line([(330, 700), (ESP_L, 700)])
dot(BUS_L, 700)
pin(ESP_L, 520, "3V3", "L")
pin(ESP_L, 580, "GPIO12", "L")
pin(ESP_L, 640, "GPIO13", "L")
pin(ESP_L, 700, "GND", "L")
line([(BUS_L, 300), (BUS_L, GND_Y)])
dot(BUS_L, GND_Y)

# ---------------------------------------------------------------- LEDs
leds = [(100, "GPIO5", "330 Ω", "#ff6b6b"), (150, "GPIO6", "330 Ω", "#5ed16a"),
        (210, "GPIO1", "220 Ω", "#ffd23f"), (255, "GPIO2", "", "#ffd23f"),
        (310, "GPIO10", "220 Ω", "#7cc0f5"), (355, "GPIO11", "", "#7cc0f5"),
        (410, "GPIO15", "220 Ω", "#b494e6"), (455, "GPIO16", "", "#b494e6")]
for y, g, rv, col in leds:
    pin(ESP_R, y, g, "R")
    line([(ESP_R, y), (960, y)], BLUE)
    res_h(960, y, rv, BLUE)
    line([(1040, y), (1090, y)], BLUE)
    led(1090, y, col)
    line([(1118, y), (BUS_R, y)])
    dot(BUS_R, y)
for y, lab, col in ((100, "RED: heart lost", RED), (150, "GREEN: gaining lives", GREEN),
                    (237, "FOOD bar ×2", "#b8860b"), (337, "CLEAN bar ×2", BLUE), (437, "SLEEP bar ×2", "#7d4fc4")):
    text(1222, y + 6, lab, 17, col, "start", "bold")

# piezo + button
pin(ESP_R, 530, "GPIO7", "R")
line([(ESP_R, 530), (1080, 530)], BLUE)
out.append('<rect x="1080" y="510" width="44" height="40" rx="4" fill="#fff" stroke="#1d1d1f" stroke-width="2.5"/>'
           '<circle cx="1102" cy="530" r="12" fill="#ddd" stroke="#1d1d1f" stroke-width="2"/>')
text(1102, 500, "piezo (passive)", 15, INK, "middle", "bold")
line([(1124, 530), (BUS_R, 530)])
dot(BUS_R, 530)
text(1222, 536, "buzzer: room sounds", 17, INK, "start", "bold")

pin(ESP_R, 600, "GPIO4", "R")
line([(ESP_R, 600), (1050, 600)], BLUE)
out.append('<circle cx="1050" cy="600" r="5" fill="#1d1d1f"/><circle cx="1120" cy="600" r="5" fill="#1d1d1f"/>'
           '<path d="M1050,600 L1112,580" stroke="#1d1d1f" stroke-width="3"/><path d="M1085,588 v-16 M1072,572 h26" stroke="#1d1d1f" stroke-width="3"/>')
text(1085, 630, "push button", 15, INK, "middle", "bold")
line([(1120, 600), (BUS_R, 600)])
dot(BUS_R, 600)
text(1222, 606, "new game (internal pull-up)", 17, INK, "start", "bold")
line([(BUS_R, 100), (BUS_R, GND_Y)])
dot(BUS_R, GND_Y)

# ---------------------------------------------------------------- servos + battery
BAT_P, BAT_N = 1650, 1730
for (y_sig, gpio, name, sub, top) in ((690, "GPIO21", "Sweep servo", "SG90 · carries HC-SR04", 650),):
    pin(ESP_R, y_sig, gpio, "R")
    line([(ESP_R, y_sig), (1320, y_sig)], ORANGE, hops=(BUS_R,))
    text(1260, y_sig - 8, "signal", 14, ORANGE, "middle")
    box(1320, top, 220, 80, "#fdf3e4")
    text(1430, top + 32, name, 18, INK, "middle", "bold")
    text(1430, top + 56, sub, 13, "#555", "middle")
    text(1530, top + 22, "V+", 13, INK, "end")
    text(1530, top + 68, "GND", 13, INK, "end")
    line([(1540, top + 18), (BAT_P, top + 18)], RED, 3.5)
    dot(BAT_P, top + 18, RED)
    line([(1540, top + 62), (BAT_N, top + 62)], BROWN, 3.5, hops=(BAT_P,))
    dot(BAT_N, top + 62)
box(1600, 420, 180, 120, "#fff8dc")
out.append('<path d="M1630,452 h40 M1640,466 h20" stroke="#1d1d1f" stroke-width="4"/>')
text(1625, 458, "+", 20, RED, "end", "bold")
text(1690, 500, "External", 16, INK, "middle", "bold")
text(1690, 522, "5 V battery", 16, INK, "middle", "bold")
line([(BAT_P, 540), (BAT_P, 668)], RED, 3.5)
text(BAT_P - 8, 580, "+5 V servo", 14, RED, "end")
text(BAT_P - 8, 598, "supply", 14, RED, "end")
line([(BAT_N, 540), (BAT_N, GND_Y)], INK, 3.5)
text(BAT_N + 8, 580, "−", 22, INK, "start", "bold")
dot(BAT_N, GND_Y)

# ---------------------------------------------------------------- common ground
pin(ESP_R, 870, "GND", "R")
line([(ESP_R, 870), (940, 870), (940, GND_Y)])
dot(940, GND_Y)
line([(BUS_L, GND_Y), (BAT_N, GND_Y)], INK, 6)
text(1055, 990, "COMMON GROUND (breadboard − rail): ESP32 · HC-SR04 · R2 · OLED · all LEDs · piezo · button · servo · battery −",
     17, INK, "middle", "bold")

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
       f'font-family="Segoe UI, Arial, sans-serif"><rect width="{W}" height="{H}" fill="#fff"/>'
       + "".join(out) + "</svg>")
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "circuit-m5.svg")
with open(path, "w") as f:
    f.write(svg)
print(path)
