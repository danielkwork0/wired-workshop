# Generates the comic panels as SVG-in-HTML (one file per panel), 1280x720.
import math, os

OUT = os.path.dirname(os.path.abspath(__file__))
W, H = 1280, 720
FONT = "'Comic Sans MS', 'Segoe Print', cursive"
MONO = "Consolas, 'Courier New', monospace"
INK = "#1b1b1b"

ROOM = {  # name: (x0, y0, x1, y1) cm on the A4 sheet, fill, emoji
    "KITCHEN": (1.5, 11, 14.85, 20, "#ffd9a8", "\U0001F34E"),
    "PLAYGROUND": (14.85, 11, 28.2, 20, "#c9f0c4", "⚽"),
    "BEDROOM": (1.5, 3, 14.85, 11, "#e2d2fa", "\U0001F6CF️"),
    "BATHROOM": (14.85, 3, 28.2, 11, "#c7e6ff", "\U0001F6C1"),
}


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x, y, s, size=24, anchor="middle", weight="normal", fill=INK, font=FONT, extra=""):
    return (f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" text-anchor="{anchor}" '
            f'font-weight="{weight}" fill="{fill}" {extra}>{esc(s)}</text>')


def caption(x, y, w, label, lines, size=24, fill="#ffe45c"):
    h = 22 + 34 + len(lines) * (size + 8)
    out = [f'<rect x="{x+6}" y="{y+6}" width="{w}" height="{h}" fill="{INK}"/>',
           f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{INK}" stroke-width="4"/>',
           text(x + 16, y + 38, label, 28, "start", "bold", font="Impact, 'Arial Black', sans-serif",
                extra='letter-spacing="1"')]
    for i, ln in enumerate(lines):
        out.append(text(x + 16, y + 38 + 34 + i * (size + 8), ln, size, "start"))
    return "".join(out)


def bubble(x, y, w, lines, tail, size=26, h=None, fill="white", bold=False):
    h = h or (34 + len(lines) * (size + 8))
    tx, ty = tail
    cx = min(max(tx, x + 40), x + w - 40)
    below = ty > y + h
    by = y + h if below else y
    d = -1 if below else 1
    base1, base2 = (cx - 18, by - 6 * (1 if below else -1)), (cx + 18, by - 6 * (1 if below else -1))
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="30" fill="{fill}" stroke="{INK}" stroke-width="4"/>',
           f'<path d="M{base1[0]},{base1[1]} L{tx},{ty} L{base2[0]},{base2[1]} Z" fill="{fill}"/>',
           f'<path d="M{cx-18},{by} L{tx},{ty} L{cx+18},{by}" fill="none" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>']
    for i, ln in enumerate(lines):
        out.append(text(x + w / 2, y + 22 + size * 0.85 + i * (size + 8), ln, size,
                        weight="bold" if bold else "normal"))
    return "".join(out)


def burst(x, y, r, label, size=34, fill="#ff5a36", n=14, rot=0):
    pts = []
    for i in range(2 * n):
        a = math.pi * i / n + rot
        rr = r if i % 2 == 0 else r * 0.68
        pts.append(f"{x + rr * math.cos(a):.1f},{y + rr * math.sin(a):.1f}")
    return (f'<polygon points="{" ".join(pts)}" fill="{fill}" stroke="{INK}" stroke-width="4"/>' +
            text(x, y + size * 0.35, label, size, weight="bold", fill="white",
                 font="Impact, 'Arial Black', sans-serif", extra=f'stroke="{INK}" stroke-width="1.5"'))


# ---------------------------------------------------------------- characters
def wren(x, y, s=1.0, mood="happy", pose="down", flip=False):
    """Dr. Wren, original cartoon researcher. Feet at (x, y)."""
    skin, hair, coat = "#f2c6a0", "#3d2b52", "#ffffff"
    g = []
    # legs + shoes
    g.append(f'<rect x="-34" y="-95" width="24" height="90" fill="#2d3e6b" stroke="{INK}" stroke-width="4"/>')
    g.append(f'<rect x="10" y="-95" width="24" height="90" fill="#2d3e6b" stroke="{INK}" stroke-width="4"/>')
    g.append(f'<ellipse cx="-26" cy="-4" rx="22" ry="10" fill="{INK}"/><ellipse cx="26" cy="-4" rx="22" ry="10" fill="{INK}"/>')
    # arms behind coat for "down"
    arms = {
        "down": [(-58, -195, -78, -100), (58, -195, 78, -100)],
        "point": [(-58, -195, -78, -100), (58, -195, 150, -250)],
        "mug": [(-58, -195, -78, -100), (58, -195, 40, -150)],
        "hold": [(-58, -195, -95, -150), (58, -195, 95, -150)],
        "clip": [(-58, -195, -20, -150), (58, -195, 78, -100)],
    }[pose]
    for (x1, y1, x2, y2) in arms:
        g.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{INK}" stroke-width="26" stroke-linecap="round"/>')
        g.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{coat}" stroke-width="18" stroke-linecap="round"/>')
        g.append(f'<circle cx="{x2}" cy="{y2}" r="13" fill="{skin}" stroke="{INK}" stroke-width="4"/>')
    # coat
    g.append(f'<path d="M-58,-215 L58,-215 L74,-85 L-74,-85 Z" fill="{coat}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>')
    g.append(f'<path d="M-22,-215 L0,-170 L22,-215 Z" fill="#2bb3a3" stroke="{INK}" stroke-width="3"/>')
    g.append(f'<line x1="0" y1="-170" x2="0" y2="-88" stroke="{INK}" stroke-width="3"/>')
    g.append(f'<rect x="-50" y="-160" width="38" height="22" rx="3" fill="#ffe45c" stroke="{INK}" stroke-width="2"/>')
    g.append(text(-31, -144, "WREN", 11, weight="bold", extra=('transform="translate(-62,0) scale(-1,1)"' if flip else "")))
    g.append(f'<rect x="20" y="-150" width="28" height="30" fill="none" stroke="{INK}" stroke-width="3"/>')
    g.append(f'<line x1="28" y1="-158" x2="28" y2="-140" stroke="#e23" stroke-width="4"/>')
    # neck + head
    g.append(f'<rect x="-12" y="-232" width="24" height="22" fill="{skin}" stroke="{INK}" stroke-width="3"/>')
    g.append(f'<circle cx="0" cy="-275" r="52" fill="{skin}" stroke="{INK}" stroke-width="4"/>')
    # hair: cap + bun + side curls
    g.append(f'<path d="M-52,-280 C-55,-345 55,-345 52,-280 C40,-305 -10,-318 -52,-280 Z" fill="{hair}" stroke="{INK}" stroke-width="4"/>')
    g.append(f'<circle cx="8" cy="-338" r="22" fill="{hair}" stroke="{INK}" stroke-width="4"/>')
    g.append(f'<path d="M-46,-275 q-14,25 -2,48" fill="none" stroke="{hair}" stroke-width="12" stroke-linecap="round"/>')
    # glasses
    for gx in (-20, 20):
        g.append(f'<circle cx="{gx}" cy="-275" r="16" fill="#dff3ff" fill-opacity="0.6" stroke="{INK}" stroke-width="4"/>')
    g.append(f'<line x1="-4" y1="-277" x2="4" y2="-277" stroke="{INK}" stroke-width="4"/>')
    # eyes, mouth
    if mood == "tired":
        for gx in (-20, 20):
            g.append(f'<path d="M{gx-8},-274 q8,5 16,0" fill="none" stroke="{INK}" stroke-width="3"/>')
            g.append(f'<path d="M{gx-10},-257 q10,6 20,0" fill="none" stroke="#8a6a9a" stroke-width="3"/>')
        g.append(f'<path d="M-14,-242 q14,-6 28,0" fill="none" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>')
    elif mood == "stern":
        for gx in (-20, 20):
            g.append(f'<circle cx="{gx}" cy="-274" r="4" fill="{INK}"/>')
        g.append(f'<path d="M-34,-298 L-8,-292 M34,-298 L8,-292" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>')
        g.append(f'<line x1="-12" y1="-243" x2="12" y2="-243" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>')
    else:
        for gx in (-20, 20):
            g.append(f'<circle cx="{gx}" cy="-275" r="4.5" fill="{INK}"/>')
        if mood == "excited":
            g.append(f'<path d="M-18,-248 Q0,-222 18,-248 Z" fill="#7a2030" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>')
        else:
            g.append(f'<path d="M-16,-247 Q0,-232 16,-247" fill="none" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>')
        g.append(f'<circle cx="-34" cy="-250" r="7" fill="#f59a9a" opacity="0.6"/><circle cx="34" cy="-250" r="7" fill="#f59a9a" opacity="0.6"/>')
    sx = -s if flip else s
    return f'<g transform="translate({x},{y}) scale({sx},{s})">{"".join(g)}</g>'


def spikes(cx, cy, rx, ry, a0, a1, n, out=16):
    pts = []
    for i in range(n + 1):
        t = a0 + (a1 - a0) * i / n
        r = 1.0 if i % 2 == 0 else 1.0
        k = 0 if i % 2 == 0 else out
        pts.append((cx + (rx + k) * math.cos(t), cy - (ry + k) * math.sin(t)))
    return pts


def hazel(x, y, s=1.0, mood="happy", flip=False):
    """Hazel, original cartoon hedgehog (the tracked target). Feet at (x, y), faces right."""
    g = []
    g.append('<ellipse cx="0" cy="-2" rx="72" ry="8" fill="#000" opacity="0.18"/>')
    # feet
    g.append(f'<ellipse cx="-30" cy="-6" rx="14" ry="8" fill="#c99a6b" stroke="{INK}" stroke-width="3"/>')
    g.append(f'<ellipse cx="25" cy="-6" rx="14" ry="8" fill="#c99a6b" stroke="{INK}" stroke-width="3"/>')
    # spiky back
    pts = spikes(-8, -40, 62, 46, math.radians(15), math.radians(200), 26, 18)
    pts = [(-75, -12)] + pts[::-1]
    path = "M" + " L".join(f"{px:.1f},{py:.1f}" for px, py in pts[::-1]) + " L40,-8 L-60,-8 Z"
    g.append(f'<path d="{path}" fill="#7b5130" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>')
    for i in range(6):  # spike highlights
        a = math.radians(40 + i * 25)
        g.append(f'<line x1="{-8 + 30*math.cos(a):.1f}" y1="{-40 - 24*math.sin(a):.1f}" '
                 f'x2="{-8 + 50*math.cos(a):.1f}" y2="{-40 - 40*math.sin(a):.1f}" stroke="#b88552" stroke-width="4" stroke-linecap="round"/>')
    # face / belly
    g.append(f'<path d="M20,-62 C55,-70 80,-45 96,-30 C88,-14 60,-6 22,-8 C10,-25 10,-50 20,-62 Z" fill="#f2d3a6" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>')
    g.append(f'<circle cx="97" cy="-30" r="7" fill="{INK}"/>')
    g.append(f'<circle cx="34" cy="-66" r="9" fill="#f2d3a6" stroke="{INK}" stroke-width="3"/>')
    if mood == "asleep":
        g.append(f'<path d="M48,-42 q8,6 16,0" fill="none" stroke="{INK}" stroke-width="3.5" stroke-linecap="round"/>')
    elif mood == "annoyed":
        g.append(f'<circle cx="56" cy="-41" r="5" fill="{INK}"/>')
        g.append(f'<line x1="46" y1="-54" x2="64" y2="-49" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>')
    else:
        g.append(f'<circle cx="56" cy="-42" r="6" fill="{INK}"/><circle cx="58" cy="-44" r="2" fill="white"/>')
    g.append(f'<circle cx="64" cy="-24" r="6" fill="#f59a9a" opacity="0.7"/>')
    if mood == "eat":
        g.append(f'<path d="M72,-18 q8,6 14,0" fill="none" stroke="{INK}" stroke-width="3"/>')
    elif mood in ("happy", "excited"):
        g.append(f'<path d="M74,-20 q8,8 16,2" fill="none" stroke="{INK}" stroke-width="3" stroke-linecap="round"/>')
    sx = -s if flip else s
    return f'<g transform="translate({x},{y}) scale({sx},{s})">{"".join(g)}</g>'


# ---------------------------------------------------------------- hardware
class House:
    """The A4 floor plan, seen from above, with the sensor just below the paper."""

    def __init__(self, x, y, w):
        self.x, self.y, self.w = x, y, w
        self.h = w * 21 / 29.7

    def p(self, xc, yc):
        return self.x + xc / 29.7 * self.w, self.y + self.h - yc / 21 * self.h

    def sensor(self):
        return self.p(14.85, -1.6)

    def draw(self, labels=True, small=False):
        o = [f'<rect x="{self.x+8}" y="{self.y+8}" width="{self.w}" height="{self.h}" fill="#000" opacity="0.25"/>',
             f'<rect x="{self.x}" y="{self.y}" width="{self.w}" height="{self.h}" fill="#fffdf6" stroke="{INK}" stroke-width="3"/>']
        fs = self.w / 30
        for name, (x0, y0, x1, y1, col, emo) in ROOM.items():
            ax, ay = self.p(x0, y1)
            bx, by = self.p(x1, y0)
            o.append(f'<rect x="{ax}" y="{ay}" width="{bx-ax}" height="{by-ay}" fill="{col}" stroke="{INK}" stroke-width="{3 if not small else 2}"/>')
            if labels:
                o.append(text((ax + bx) / 2, ay + fs * 1.5, name, fs * 0.9, weight="bold",
                              font="Impact, 'Arial Black', sans-serif", fill="#444"))
                o.append(text((ax + bx) / 2, (ay + by) / 2 + fs * 1.6, emo, fs * 2.2,
                              font="'Segoe UI Emoji', sans-serif", extra='opacity="0.85"'))
        # doors (gaps in walls)
        lw = 5 if not small else 3
        for (xa, ya, xb, yb) in [(6, 11, 9, 11), (20.5, 11, 23.5, 11), (14.85, 5.5, 14.85, 8.5)]:
            a, b = self.p(xa, ya), self.p(xb, yb)
            o.append(f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="#fffdf6" stroke-width="{lw}"/>')
        if labels and not small:
            o.append(text(self.x + self.w - 10, self.y + self.h - 8, "A4 · 29.7 × 21 cm", fs * 0.65, "end", fill="#666"))
        return "".join(o)

    def rig(self, deg=90):
        sx, sy = self.sensor()
        k = self.w / 560
        a = math.radians(deg)
        o = [f'<g transform="translate({sx},{sy}) scale({k})">',
             f'<rect x="-30" y="-6" width="60" height="44" rx="5" fill="#2f6fd6" stroke="{INK}" stroke-width="3"/>',
             text(0, 28, "SERVO", 11, weight="bold", fill="white"),
             f'<g transform="rotate({90-deg})">',
             f'<rect x="-40" y="-22" width="80" height="22" rx="3" fill="#1f8ed6" stroke="{INK}" stroke-width="3"/>',
             f'<circle cx="-20" cy="-26" r="11" fill="#d9dde2" stroke="{INK}" stroke-width="3"/>',
             f'<circle cx="20" cy="-26" r="11" fill="#d9dde2" stroke="{INK}" stroke-width="3"/>',
             '</g></g>']
        return "".join(o)

    def ray(self, deg, length_cm, color="#ff3b30", width=5, opacity=1.0, wedge=False):
        sx, sy = self.sensor()
        a = math.radians(deg)
        L = length_cm / 29.7 * self.w
        ex, ey = sx + L * math.cos(a), sy - L * math.sin(a)
        if wedge:
            a1, a2 = math.radians(deg - 7.5), math.radians(deg + 7.5)
            return (f'<path d="M{sx},{sy} L{sx + L*math.cos(a1):.1f},{sy - L*math.sin(a1):.1f} '
                    f'A{L},{L} 0 0 0 {sx + L*math.cos(a2):.1f},{sy - L*math.sin(a2):.1f} Z" '
                    f'fill="{color}" fill-opacity="{opacity}" stroke="none"/>')
        return (f'<line x1="{sx}" y1="{sy}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{color}" '
                f'stroke-width="{width}" stroke-opacity="{opacity}" stroke-linecap="round"/>')

    def waves(self, deg, r0=40, n=3, color="#ff3b30"):
        sx, sy = self.sensor()
        o = []
        for i in range(n):
            r = r0 + i * 22
            a1, a2 = math.radians(deg - 14), math.radians(deg + 14)
            o.append(f'<path d="M{sx + r*math.cos(a1):.1f},{sy - r*math.sin(a1):.1f} A{r},{r} 0 0 0 '
                     f'{sx + r*math.cos(a2):.1f},{sy - r*math.sin(a2):.1f}" fill="none" stroke="{color}" '
                     f'stroke-width="4" stroke-linecap="round" opacity="{1 - i*0.25}"/>')
        return "".join(o)


def led(x, y, color, on=True, r=11):
    glow = f'<circle cx="{x}" cy="{y}" r="{r*2.3}" fill="{color}" opacity="0.35"/>' if on else ""
    return glow + f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color if on else "#777"}" stroke="{INK}" stroke-width="3"/>'


def bench(x, y, s=1.0, red=True, green=True, rgb="#ff9d2e", oled="hog", need=(2, 1, 1)):
    """Breadboard with ESP32-S3, LEDs, OLED, buzzer. Top-left at (x, y), 340x180 at s=1."""
    o = [f'<g transform="translate({x},{y}) scale({s})">',
         f'<rect x="0" y="0" width="340" height="180" rx="10" fill="#eef0f2" stroke="{INK}" stroke-width="4"/>']
    for r in range(6):
        for c in range(30):
            o.append(f'<rect x="{12 + c*10.8:.1f}" y="{14 + r*28 + (12 if r > 2 else 0)}" width="3.5" height="3.5" fill="#9aa"/>')
    o.append(f'<rect x="20" y="22" width="120" height="140" rx="6" fill="#222" stroke="{INK}" stroke-width="3"/>')
    o.append(f'<rect x="50" y="40" width="60" height="50" fill="#555" stroke="#888" stroke-width="2"/>')
    o.append(text(80, 115, "ESP32-S3", 15, weight="bold", fill="white"))
    o.append(f'<rect x="38" y="150" width="26" height="16" rx="4" fill="#bbb" stroke="{INK}" stroke-width="2"/>')
    o.append(f'<rect x="96" y="150" width="26" height="16" rx="4" fill="#bbb" stroke="{INK}" stroke-width="2"/>')
    if rgb:
        o.append(led(124, 38, rgb, True, 6))
    # OLED
    o.append(f'<rect x="160" y="20" width="110" height="62" rx="4" fill="#111" stroke="{INK}" stroke-width="3"/>')
    if oled == "hog":
        o.append(f'<g transform="translate(205,70) scale(0.36)">{pixel_hog()}</g>')
        o.append(f'<circle cx="250" cy="62" r="7" fill="#7df9ff"/>')
    elif oled:
        o.append(text(215, 58, oled, 15, fill="#7df9ff", font=MONO))
    # red/green
    o.append(led(175, 120, "#ff3b30", red))
    o.append(led(210, 120, "#2ecc40", green))
    # need LEDs: food / clean / sleep
    cols = ["#ffb000", "#29a8ff", "#a764ff"]
    for i, (c, n) in enumerate(zip(cols, need)):
        o.append(led(250 + i * 30, 112, c, n >= 1, 7))
        o.append(led(250 + i * 30, 138, c, n >= 2, 7))
    o.append(f'<circle cx="300" cy="50" r="18" fill="#222" stroke="{INK}" stroke-width="3"/><circle cx="300" cy="50" r="4" fill="#666"/>')
    o.append('</g>')
    return "".join(o)


def pixel_hog():
    rows = ["....XXXXX.....",
            "..XXXXXXXXX...",
            ".XXXXXXXXXXX..",
            "XXXXXXXXXOOOO.",
            "XXXXXXXXOOEOOO",
            "XXXXXXXXOOOOOOX",
            ".XXXXXXXOOOOO.",
            "..O.O...O.O..."]
    o = []
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch in "XO":
                o.append(f'<rect x="{c*12-90}" y="{r*12-96}" width="12" height="12" fill="#7df9ff"/>')
    return "".join(o)


def laptop(x, y, w, h, screen, title="Hedgehog House"):
    o = [f'<rect x="{x+8}" y="{y+8}" width="{w}" height="{h}" rx="12" fill="#000" opacity="0.25"/>',
         f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="#3a3f47" stroke="{INK}" stroke-width="4"/>',
         f'<rect x="{x+14}" y="{y+14}" width="{w-28}" height="{h-28}" fill="#f8f9fb"/>',
         f'<rect x="{x+14}" y="{y+14}" width="{w-28}" height="26" fill="#dfe3ea"/>',
         '<circle cx="{0}" cy="{1}" r="5" fill="#ff5f56"/>'.format(x + 30, y + 27),
         '<circle cx="{0}" cy="{1}" r="5" fill="#ffbd2e"/>'.format(x + 46, y + 27),
         '<circle cx="{0}" cy="{1}" r="5" fill="#27c93f"/>'.format(x + 62, y + 27),
         text(x + w / 2, y + 33, title, 15, fill="#333", font="Segoe UI, sans-serif"),
         screen,
         f'<path d="M{x-30},{y+h} L{x+w+30},{y+h} L{x+w+10},{y+h+22} L{x-10},{y+h+22} Z" fill="#555b66" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>']
    return "".join(o)


def bars_widget(x, y, vals, lives):
    o = []
    for i, (name, v, col) in enumerate(zip(["FOOD", "CLEAN", "SLEEP"], vals, ["#ffb000", "#29a8ff", "#a764ff"])):
        yy = y + i * 34
        o.append(text(x, yy + 18, name, 16, "start", "bold", font="Segoe UI, sans-serif"))
        o.append(f'<rect x="{x+70}" y="{yy+2}" width="130" height="20" rx="6" fill="#e6e6e6" stroke="#999"/>')
        o.append(f'<rect x="{x+70}" y="{yy+2}" width="{130*v}" height="20" rx="6" fill="{col}"/>')
    o.append(text(x, y + 124, "❤️" * lives + "\U0001F90D" * (5 - lives), 20, "start",
                  font="'Segoe UI Emoji', sans-serif"))
    return "".join(o)


# ---------------------------------------------------------------- page
def page(body, bg="#fff6e0", dots="#e0a400", name="p"):
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
<defs>
 <pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse"><circle cx="8" cy="8" r="2.6" fill="{dots}" opacity="0.28"/></pattern>
</defs>
<rect width="{W}" height="{H}" fill="white"/>
<rect x="14" y="14" width="{W-28}" height="{H-28}" fill="{bg}"/>
<rect x="14" y="14" width="{W-28}" height="{H-28}" fill="url(#dots)"/>
{body}
<rect x="14" y="14" width="{W-28}" height="{H-28}" fill="none" stroke="{INK}" stroke-width="8"/>
</svg>'''
    html = ('<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;padding:0;'
            'overflow:hidden;background:white}svg{display:block}</style></head><body>' + svg + '</body></html>')
    with open(os.path.join(OUT, name + ".html"), "w", encoding="utf-8") as f:
        f.write(html)
    with open(os.path.join(OUT, name + ".svg"), "w", encoding="utf-8") as f:
        f.write(svg)


def panel_tag(n):
    return (f'<circle cx="1228" cy="672" r="26" fill="{INK}"/>' + text(1228, 682, str(n), 28, weight="bold", fill="white",
                                                                          font="Impact, sans-serif"))


# ================================================================= PANEL 0: title
def p0():
    b = []
    for i in range(36):  # sunburst
        a1, a2 = math.radians(i * 10), math.radians(i * 10 + 5)
        b.append(f'<path d="M640,400 L{640+1400*math.cos(a1):.0f},{400+1400*math.sin(a1):.0f} '
                 f'L{640+1400*math.cos(a2):.0f},{400+1400*math.sin(a2):.0f} Z" fill="#ffd23f" opacity="0.55"/>')
    house = House(700, 250, 430)
    b.append(house.draw())
    for d in range(0, 181, 10):
        b.append(house.ray(d, 22, "#ff3b30", 2, 0.25))
    b.append(house.ray(118, 17, "#ff3b30", 0, 0.35, wedge=True))
    b.append(house.rig(118))
    b.append(house.waves(118, 30))
    hx, hy = house.p(8.5, 13.5)
    b.append(hazel(hx, hy, 0.55))
    b.append(f'<g transform="rotate(-4 640 120)">'
             f'<rect x="150" y="45" width="980" height="130" fill="white" stroke="{INK}" stroke-width="6"/>'
             + text(640, 150, "HAZEL'S NIGHT OUT", 104, weight="bold", fill="#ff5a36",
                    font="Impact, 'Arial Black', sans-serif", extra=f'stroke="{INK}" stroke-width="3" letter-spacing="4"')
             + '</g>')
    b.append(f'<rect x="60" y="230" width="560" height="92" fill="{INK}"/>')
    b.append(text(340, 268, "A Distance Assay & Sonar Map comic", 28, weight="bold", fill="#ffe45c"))
    b.append(text(340, 304, "Final Project · Group 7", 24, fill="white"))
    b.append(wren(220, 690, 0.95, "happy", "point"))
    b.append(hazel(470, 680, 1.3, "happy"))
    b.append(bubble(330, 360, 300, ["Starring: Dr. Wren", "& Hazel the hedgehog"], (470, 560), 24))
    b.append(text(1240, 700, "Original characters · drawn with AI (Claude)", 16, "end", fill="#333"))
    page("".join(b), "#ffb23f", "#c0392b", "p0")


# ================================================================= PANEL 1: problem
def p1():
    b = []
    # window + moon + clock
    b.append(f'<rect x="900" y="60" width="300" height="220" fill="#0e1633" stroke="{INK}" stroke-width="6"/>')
    b.append(f'<line x1="1050" y1="60" x2="1050" y2="280" stroke="{INK}" stroke-width="6"/><line x1="900" y1="170" x2="1200" y2="170" stroke="{INK}" stroke-width="6"/>')
    b.append('<circle cx="1130" cy="115" r="34" fill="#fff6c2"/><circle cx="1146" cy="104" r="30" fill="#0e1633"/>')
    for (sx, sy) in [(940, 100), (990, 210), (1170, 230), (960, 250), (1100, 200)]:
        b.append(text(sx, sy, "✦", 18, fill="#fff6c2"))
    b.append(f'<circle cx="760" cy="130" r="60" fill="white" stroke="{INK}" stroke-width="6"/>')
    b.append(f'<line x1="760" y1="130" x2="760" y2="88" stroke="{INK}" stroke-width="6" stroke-linecap="round"/>')
    b.append(f'<line x1="760" y1="130" x2="792" y2="130" stroke="{INK}" stroke-width="6" stroke-linecap="round"/>')
    b.append(text(760, 220, "3:00 AM", 26, weight="bold", fill="#ffe45c", font="Impact, sans-serif"))
    # desk
    b.append(f'<rect x="14" y="520" width="1252" height="40" fill="#8a5a33" stroke="{INK}" stroke-width="5"/>')
    b.append(f'<rect x="14" y="560" width="1252" height="146" fill="#5e3b20"/>')
    b.append(wren(330, 700, 1.15, "tired", "mug"))
    # mug in hand + stacked mugs
    for (mx, my) in [(372, 520), (590, 520), (630, 520), (610, 488)]:
        b.append(f'<rect x="{mx-18}" y="{my-36}" width="36" height="36" rx="4" fill="#e8e8e8" stroke="{INK}" stroke-width="4"/>'
                 f'<path d="M{mx+18},{my-28} q14,0 14,10 q0,10 -14,10" fill="none" stroke="{INK}" stroke-width="4"/>')
    b.append(text(372, 450, "~ ~", 22, fill="#ccc"))
    # notebook with tally marks
    b.append(f'<g transform="rotate(-6 760 470)"><rect x="680" y="430" width="200" height="85" fill="white" stroke="{INK}" stroke-width="4"/>'
             + text(780, 462, "kitchen ||||  |||", 18) + text(780, 492, "bedroom |||| ??", 18) + '</g>')
    b.append(hazel(1050, 520, 1.2, "happy", flip=False))
    b.append(caption(36, 36, 640, "1 · THE PROBLEM",
                     ["Which rooms does Hazel visit, how often,",
                      "and how long does she stay? Watching by",
                      "eye all night = tired eyes, messy tallies."]))
    b.append(bubble(450, 200, 400, ["How often? How long?!", "I can't watch Hazel", "ALL night..."], (375, 350), 25))
    b.append(bubble(880, 310, 360, ["Then don't.", "Build a sonar!"], (1080, 430), 27, bold=True))
    b.append(panel_tag(1))
    page("".join(b), "#2b3a6b", "#9fb3ff", "p1")


# ================================================================= PANEL 2: set up
def p2():
    b = []
    b.append(f'<rect x="14" y="140" width="1252" height="566" fill="#d9b48a" opacity="0.55"/>')  # table
    house = House(60, 175, 560)
    b.append(house.draw())
    sx, sy = house.sensor()
    cx, cy = house.p(14.85, 18.4)
    b.append(f'<line x1="{sx}" y1="{sy-10}" x2="{cx}" y2="{cy+24}" stroke="{INK}" stroke-width="3" stroke-dasharray="10 7"/>')
    b.append(text(sx + 14, (sy + cy) / 2, "20 cm", 26, "start", "bold", fill="#c0392b"))
    b.append(f'<rect x="{cx-26}" y="{cy-24}" width="52" height="48" fill="#ff7a59" stroke="{INK}" stroke-width="4"/>')
    b.append(text(cx, cy + 6, "BOX", 15, weight="bold", fill="white"))
    b.append(house.waves(90, 30))
    b.append(house.rig(90))
    b.append(text(sx, sy + 58, "HC-SR04 on servo arm", 18, weight="bold"))
    # bench + laptop with cables
    b.append(bench(680, 470, 1.0, red=True, green=True, rgb="#ffffff", oled="CALIB 20cm", need=(0, 0, 0)))
    b.append(laptop(700, 160, 330, 220,
                     text(865, 250, "Ctrl+Alt+D", 30, weight="bold", font=MONO) +
                     text(865, 290, "calibrating…", 22, fill="#c0392b", font="Segoe UI, sans-serif") +
                     text(865, 330, "keep the object at 20 cm", 16, fill="#555", font="Segoe UI, sans-serif")))
    for (px, lab) in [(731, "USB"), (789, "UART")]:
        b.append(f'<path d="M{px},{636} C{px},{680} {px-90 if px < 760 else px+260},{690} {px-70 if px < 760 else px+250},{410}" '
                 f'fill="none" stroke="#333" stroke-width="7" stroke-linecap="round"/>')
    b.append(burst(640, 612, 44, "BOTH ON!", 17, "#2ecc40", 12))
    b.append(text(860, 448, "2× USB-C → laptop", 18, weight="bold"))
    b.append(wren(1150, 690, 0.88, "excited", "point", flip=True))
    b.append(caption(36, 30, 1208, "2 · SET UP",
                     ["Sonar (HC-SR04 on a servo) centred below the A4 house · both USB-C cables to the laptop · Ctrl+Alt+D.",
                      "Then a calibration object exactly 20 cm straight ahead: both LEDs on while it calibrates."], 22))
    b.append(bubble(1040, 160, 210, ["20 cm.", "Exactly.", "I measured", "twice."], (1140, 420), 23))
    b.append(panel_tag(2))
    page("".join(b), "#fff6e0", "#e0a400", "p2")


# ================================================================= PANEL 3: baseline
def p3():
    b = []
    house = House(320, 170, 640)
    b.append(house.draw())
    for d in range(0, 181, 10):
        b.append(house.ray(d, 25, "#1f8ed6", 3, 0.45))
        ex = house.sensor()[0] + (26.5 / 29.7 * 640) * math.cos(math.radians(d))
        ey = house.sensor()[1] - (26.5 / 29.7 * 640) * math.sin(math.radians(d))
    b.append(house.ray(40, 24, "#1f8ed6", 0, 0.35, wedge=True))
    b.append(house.waves(40, 30, 3, "#1f8ed6"))
    b.append(house.rig(40))
    sx, sy = house.sensor()
    b.append(f'<path d="M{sx+150},{sy-15} A150,150 0 0 0 {sx-150},{sy-15}" fill="none" stroke="{INK}" stroke-width="4" '
             f'stroke-dasharray="2 10" stroke-linecap="round"/>')
    b.append(f'<polygon points="{sx-150},{sy-5} {sx-162},{sy-28} {sx-138},{sy-28}" fill="{INK}"/>')
    b.append(text(sx + 170, sy + 4, "0°", 24, "start", "bold"))
    b.append(text(sx - 170, sy + 4, "180°", 24, "end", "bold"))
    b.append(burst(640, 360, 80, "EMPTY!", 30, "#1f8ed6", 14, 0.2))
    b.append(wren(150, 690, 0.95, "stern", "hold"))
    b.append(f'<rect x="214" y="500" width="56" height="52" fill="#ff7a59" stroke="{INK}" stroke-width="4"/>')
    b.append(text(242, 532, "BOX", 15, weight="bold", fill="white"))
    b.append(hazel(1110, 650, 1.15, "annoyed"))
    b.append(caption(36, 30, 1208, "3 · BASELINE: the empty house",
                     ["Take the object OUT. The servo sweeps the EMPTY house twice (0° → 180°, 10° steps, 5 pings per angle)",
                      "and remembers what \"nothing\" looks like. Anything closer than that later = the hedgehog."], 22))
    b.append(bubble(980, 180, 270, ["Can I go in", "yet?!"], (1120, 560), 28, bold=True))
    b.append(bubble(36, 180, 270, ["Not until the", "baseline is done!"], (150, 380), 24))
    b.append(text(1100, 690, "tap tap tap", 20, fill="#555"))
    b.append(panel_tag(3))
    page("".join(b), "#e7f4ff", "#1f8ed6", "p3")


# ================================================================= PANEL 4: run a trial
def p4():
    b = []
    house = House(50, 190, 600)
    b.append(house.draw())
    for d in range(70, 161, 10):
        b.append(house.ray(d, 24, "#ff3b30", 2, 0.25))
    hx_cm, hy_cm = 7.0, 15.0
    sxc, syc = 14.85, -1.6
    ang = math.degrees(math.atan2(hy_cm - syc, hx_cm - sxc))
    dist = math.hypot(hy_cm - syc, hx_cm - sxc)
    b.append(house.ray(ang, dist - 1, "#ff3b30", 0, 0.45, wedge=True))
    b.append(house.ray(ang, dist - 1, "#ff3b30", 5, 1))
    b.append(house.waves(ang, 30))
    b.append(house.rig(ang))
    hx, hy = house.p(hx_cm, hy_cm - 1.5)
    b.append(hazel(hx, hy, 0.62, "eat"))
    b.append(f'<g transform="translate({hx+80},{hy-24})"><circle r="16" fill="#e23b3b" stroke="{INK}" stroke-width="3"/>'
             f'<path d="M0,-16 q6,-12 14,-10" fill="none" stroke="#2a7a2a" stroke-width="4"/></g>')
    # readout tag
    b.append(f'<rect x="355" y="436" width="276" height="96" rx="10" fill="{INK}" opacity="0.88"/>')
    b.append(text(368, 464, f"angle {ang:.0f}°  ·  {dist:.0f} cm", 20, "start", font=MONO, fill="#7df9ff"))
    b.append(text(368, 492, f"→ x {hx_cm:.0f}, y {hy_cm:.0f} cm on paper", 20, "start", font=MONO, fill="#7df9ff"))
    b.append(text(368, 520, "→ room: KITCHEN", 20, "start", "bold", font=MONO, fill="#ffe45c"))
    # laptop live house
    mini = House(712, 220, 250)
    scr = mini.draw(labels=False, small=True)
    mx, my = mini.p(hx_cm, hy_cm)
    scr += f'<circle cx="{mx}" cy="{my}" r="10" fill="#7b5130" stroke="{INK}" stroke-width="3"/>'
    for i, (n, c) in enumerate([("K", "#ffd9a8"), ("P", "#c9f0c4"), ("B", "#e2d2fa"), ("W", "#c7e6ff")]):
        pass
    scr += text(837, 410, "room: kitchen · eating", 18, weight="bold", font="Segoe UI, sans-serif")
    scr += bars_widget(985, 230, (0.85, 0.5, 0.35), 4)
    b.append(laptop(690, 160, 540, 280, scr, "m5-house.html · live"))
    # bench close-up
    b.append(bench(720, 495, 0.95, red=False, green=True, rgb="#ff9d2e", oled="hog", need=(2, 1, 1)))
    b.append(text(1082, 520, "♪ nom", 30, "start", "bold", fill="#c0392b"))
    b.append(text(1100, 560, "nom ♫", 30, "start", "bold", fill="#c0392b"))
    b.append(text(1062, 610, "RGB orange = kitchen", 15, "start", fill="#333"))
    b.append(text(1062, 634, "green LED = +lives", 15, "start", fill="#333"))
    b.append(caption(36, 30, 1208, "4 · RUN A TRIAL",
                     ["Put Hazel in. Each sweep finds what changed vs. the baseline → angle + distance → x, y on the paper → room.",
                      "Once found, it only re-scans around her, so her position updates about every 2 s."], 22))
    b.append(bubble(330, 200, 250, ["Nom nom.", "For science."], (250, 290), 26, bold=True))
    b.append(panel_tag(4))
    page("".join(b), "#fff0f0", "#ff5a36", "p4")


# ================================================================= PANEL 5: read the result
def p5():
    b = []
    lines = ["# scan-20261203-135429.csv",
             "timestamp_ms,sensor,value",
             "610210,room,kitchen",
             "625710,dwell_ms,15500",
             "625710,room,bedroom",
             "643415,dwell_ms,17705",
             "643415,room,bathroom",
             "650964,dwell_ms,7549",
             "650964,room,playground",
             "…,bar_food,0.82   …,lives,5.00"]
    scr = []
    for i, ln in enumerate(lines):
        col = "#888" if ln.startswith("#") else ("#c0392b" if "dwell" in ln else ("#1f6fd6" if "room" in ln else INK))
        scr.append(text(500, 232 + i * 33, ln, 23, "start", "bold" if "room," in ln or "dwell" in ln else "normal",
                        fill=col, font=MONO))
    b.append(laptop(470, 170, 560, 380, "".join(scr), "demo-server.py · saving scan-20261203-135429.csv"))
    b.append(wren(250, 700, 1.05, "excited", "point"))
    # trash bin with the old tally notebook
    b.append(f'<path d="M1090,560 L1220,560 L1205,690 L1105,690 Z" fill="#8f9aa6" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>')
    for xx in (1125, 1155, 1185):
        b.append(f'<line x1="{xx}" y1="580" x2="{xx-2}" y2="672" stroke="{INK}" stroke-width="3"/>')
    b.append(f'<g transform="rotate(18 1150 545)"><rect x="1100" y="515" width="110" height="60" fill="white" stroke="{INK}" stroke-width="4"/>'
             + text(1155, 552, "|||| ||| ??", 18) + '</g>')
    b.append(hazel(1150, 470, 0.9, "happy", flip=True))
    b.append(caption(36, 30, 1208, "5 · READ THE RESULT",
                     ["The laptop saves every line the board sends to a CSV: each room change, the dwell time in the room",
                      "just left, lives, and the food / clean / sleep bars. Same format every time: timestamp_ms,sensor,value."], 22))
    b.append(bubble(36, 200, 400, ["Every visit,", "time-stamped!", "No more tally marks!"], (260, 395), 25))
    b.append(bubble(1000, 610, 0, [""], (0, 0)) if False else "")
    b.append(bubble(1060, 290, 190, ["Tallies?", "Obsolete."], (1150, 400), 24, bold=True))
    b.append(panel_tag(5))
    page("".join(b), "#effbea", "#2ecc40", "p5")


# ================================================================= PANEL 6: what the data shows
def p6():
    b = []
    data = [("BEDROOM", 164, 8, "#a764ff"), ("KITCHEN", 99, 7, "#ffb000"),
            ("BATHROOM", 41, 2, "#29a8ff"), ("PLAYGROUND", 33, 2, "#2ecc40")]
    x0, y0, bw = 250, 230, 380
    b.append(f'<rect x="40" y="180" width="760" height="380" rx="14" fill="white" stroke="{INK}" stroke-width="5"/>')
    b.append(text(420, 214, "Time in each room (logged dwell, s)", 24, weight="bold"))
    for i, (name, sec, vis, col) in enumerate(data):
        y = y0 + 12 + i * 76
        b.append(text(x0 - 14, y + 38, name, 22, "end", "bold", font="Impact, 'Arial Black', sans-serif"))
        b.append(f'<rect x="{x0}" y="{y}" width="{bw*sec/164:.1f}" height="54" rx="6" fill="{col}" stroke="{INK}" stroke-width="4"/>')
        b.append(text(x0 + bw * sec / 164 + 12, y + 36, f"{sec} s · {vis} visits", 22, "start", "bold"))
    b.append(f'<line x1="{x0}" y1="{y0}" x2="{x0}" y2="{y0+310}" stroke="{INK}" stroke-width="4"/>')
    b.append(text(420, 546, "one 8.3-min trial · 22 room changes · ended with 5 lives", 19, fill="#555"))
    # bed with sleeping Hazel
    b.append(f'<rect x="880" y="520" width="330" height="70" rx="12" fill="#a764ff" stroke="{INK}" stroke-width="5"/>')
    b.append(f'<rect x="880" y="470" width="30" height="170" rx="8" fill="#7b4bc9" stroke="{INK}" stroke-width="5"/>')
    b.append(f'<rect x="1180" y="500" width="30" height="140" rx="8" fill="#7b4bc9" stroke="{INK}" stroke-width="5"/>')
    b.append(f'<ellipse cx="955" cy="512" rx="44" ry="18" fill="white" stroke="{INK}" stroke-width="4"/>')
    b.append(hazel(1010, 528, 0.95, "asleep", flip=True))
    b.append(f'<path d="M930,540 Q1060,500 1180,540 L1180,560 L930,560 Z" fill="#e2d2fa" stroke="{INK}" stroke-width="4"/>')
    b.append(text(1040, 420, "Z", 36, weight="bold", fill="#7b4bc9", font="Impact, sans-serif"))
    b.append(text(1075, 385, "Z", 46, weight="bold", fill="#7b4bc9", font="Impact, sans-serif"))
    b.append(text(1118, 340, "Z", 58, weight="bold", fill="#7b4bc9", font="Impact, sans-serif"))
    b.append(caption(36, 30, 1208, "6 · WHAT THE DATA SHOWS",
                     ["Hazel spent the most time in the BEDROOM, then the KITCHEN, and kept going back to both.",
                      "Next: repeat the trial and compare nights, hedgehogs and room layouts."], 22))
    b.append(f'<rect x="40" y="590" width="760" height="92" rx="14" fill="{INK}"/>')
    b.append(text(420, 630, "CONCLUSION:", 26, weight="bold", fill="#ffe45c", font="Impact, sans-serif",
                  extra='letter-spacing="2"'))
    b.append(text(420, 666, "Hazel is a sleepy foodie.", 30, weight="bold", fill="white"))
    b.append(bubble(840, 200, 330, ["Zzz… send the", "data to peer review…"], (1010, 470), 23))
    b.append(panel_tag(6))
    page("".join(b), "#f3ecff", "#a764ff", "p6")


for f in (p0, p1, p2, p3, p4, p5, p6):
    f()
print("ok")
