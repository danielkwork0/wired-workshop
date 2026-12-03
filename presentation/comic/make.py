import math, os

W, H = 1920, 1080
OUT = os.path.dirname(os.path.abspath(__file__))
INK = "#2b2118"
FONT = "'Chalkboard SE','Comic Sans MS',sans-serif"


def hedgehog(x, y, s=1.0, flip=False, mood="happy"):
    spikes = []
    n = 26
    for i in range(n + 1):
        a = math.pi * (0.05 + 0.95 * i / n)
        r = 92 if i % 2 == 0 else 128
        spikes.append((-math.cos(a) * r * 1.05 - 10, -math.sin(a) * r * 0.85 + 10))
    pts = " ".join(f"{px:.1f},{py:.1f}" for px, py in spikes)
    if mood == "sleep":
        eye = f'<path d="M58,-12 q10,8 20,0" stroke="{INK}" stroke-width="5" fill="none" stroke-linecap="round"/>'
    elif mood == "sad":
        eye = (f'<circle cx="68" cy="-10" r="8" fill="{INK}"/>'
               f'<path d="M54,-30 l26,8" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>'
               f'<path d="M70,4 q6,14 0,22" stroke="#5aa9e6" stroke-width="6" fill="none" stroke-linecap="round"/>')
    elif mood == "dead":
        eye = (f'<path d="M58,-20 l18,18 M76,-20 l-18,18" stroke="{INK}" stroke-width="6" stroke-linecap="round"/>')
    else:
        eye = (f'<circle cx="68" cy="-12" r="9" fill="{INK}"/><circle cx="71" cy="-15" r="3" fill="#fff"/>')
    mouth = {"happy": f'<path d="M84,14 q14,10 26,-2" stroke="{INK}" stroke-width="5" fill="none" stroke-linecap="round"/>',
             "sad": f'<path d="M86,20 q12,-10 24,0" stroke="{INK}" stroke-width="5" fill="none" stroke-linecap="round"/>',
             "sleep": f'<ellipse cx="98" cy="16" rx="6" ry="4" fill="{INK}"/>',
             "dead": f'<path d="M86,18 l22,0" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>'}[mood]
    sx = -s if flip else s
    return f'''<g transform="translate({x},{y}) scale({sx},{s})">
  <ellipse cx="0" cy="62" rx="110" ry="14" fill="#000" opacity=".12"/>
  <polygon points="{pts}" fill="#6b4a33" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>
  <ellipse cx="-10" cy="10" rx="100" ry="58" fill="#7d5a40" stroke="{INK}" stroke-width="6"/>
  <path d="M30,-40 C80,-50 125,-10 128,10 C130,30 100,50 60,50 C30,50 20,20 30,-40 Z" fill="#f2d9b6" stroke="{INK}" stroke-width="6"/>
  <circle cx="128" cy="8" r="11" fill="{INK}"/>
  <ellipse cx="52" cy="16" rx="12" ry="8" fill="#f4a3a3" opacity=".8"/>
  {eye}{mouth}
  <ellipse cx="-50" cy="64" rx="20" ry="11" fill="#f2d9b6" stroke="{INK}" stroke-width="5"/>
  <ellipse cx="40" cy="64" rx="20" ry="11" fill="#f2d9b6" stroke="{INK}" stroke-width="5"/>
</g>'''


def researcher(x, y, s=1.0, mood="think", flip=False):
    mouth = {"think": f'<path d="M-14,40 l24,-4" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>',
             "happy": f'<path d="M-20,34 q20,22 40,0" stroke="{INK}" stroke-width="5" fill="#fff" stroke-linecap="round"/>',
             "wow": f'<ellipse cx="0" cy="40" rx="10" ry="13" fill="{INK}"/>'}[mood]
    sx = -s if flip else s
    return f'''<g transform="translate({x},{y}) scale({sx},{s})">
  <path d="M-120,330 C-120,170 -80,120 0,120 C80,120 120,170 120,330 Z" fill="#fbfbf7" stroke="{INK}" stroke-width="7"/>
  <path d="M-30,124 L0,200 L30,124" fill="#7fb7e6" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>
  <rect x="40" y="200" width="44" height="54" rx="6" fill="#e9eef5" stroke="{INK}" stroke-width="5"/>
  <path d="M52,200 v-18 M70,200 v-24" stroke="#d64545" stroke-width="6" stroke-linecap="round"/>
  <rect x="-22" y="80" width="44" height="50" fill="#e8b98f" stroke="{INK}" stroke-width="6"/>
  <circle cx="0" cy="10" r="82" fill="#f0c49c" stroke="{INK}" stroke-width="7"/>
  <path d="M-84,0 C-90,-80 -30,-104 10,-98 C70,-92 96,-50 84,-4 C60,-40 20,-56 -20,-50 C-50,-46 -70,-26 -84,0 Z" fill="#3d2b5c" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>
  <circle cx="-30" cy="10" r="22" fill="#fff" stroke="{INK}" stroke-width="6"/>
  <circle cx="34" cy="10" r="22" fill="#fff" stroke="{INK}" stroke-width="6"/>
  <path d="M-8,10 h20" stroke="{INK}" stroke-width="6"/>
  <circle cx="-26" cy="12" r="7" fill="{INK}"/><circle cx="38" cy="12" r="7" fill="{INK}"/>
  {mouth}
</g>'''


def sensor(x, y, s=1.0, rot=0):
    return f'''<g transform="translate({x},{y}) scale({s}) rotate({rot})">
  <rect x="-70" y="10" width="140" height="70" rx="10" fill="#2f6fd6" stroke="{INK}" stroke-width="6"/>
  <rect x="-20" y="-6" width="40" height="22" rx="4" fill="#fff" stroke="{INK}" stroke-width="5"/>
  <rect x="-110" y="-70" width="220" height="70" rx="8" fill="#1d3f8f" stroke="{INK}" stroke-width="6"/>
  <circle cx="-58" cy="-35" r="30" fill="#cfd6df" stroke="{INK}" stroke-width="6"/>
  <circle cx="58" cy="-35" r="30" fill="#cfd6df" stroke="{INK}" stroke-width="6"/>
  <circle cx="-58" cy="-35" r="14" fill="#6c7683"/><circle cx="58" cy="-35" r="14" fill="#6c7683"/>
</g>'''


def beam(x, y, angle, length=620, spread=16, color="#fff3a6"):
    a1, a2 = math.radians(angle - spread), math.radians(angle + spread)
    p1 = (x + length * math.cos(a1), y - length * math.sin(a1))
    p2 = (x + length * math.cos(a2), y - length * math.sin(a2))
    arcs = "".join(
        f'<path d="M{x + r * math.cos(a1):.0f},{y - r * math.sin(a1):.0f} A{r},{r} 0 0 0 {x + r * math.cos(a2):.0f},{y - r * math.sin(a2):.0f}" '
        f'stroke="#e8a400" stroke-width="6" fill="none" opacity="{0.9 - i * 0.2:.2f}" stroke-linecap="round"/>'
        for i, r in enumerate((180, 260, 340)))
    return (f'<polygon points="{x},{y} {p1[0]:.0f},{p1[1]:.0f} {p2[0]:.0f},{p2[1]:.0f}" fill="{color}" opacity=".55"/>' + arcs)


def led(x, y, color, on=True, r=22):
    glow = f'<circle cx="{x}" cy="{y}" r="{r * 2.4}" fill="{color}" opacity=".35"/>' if on else ""
    fill = color if on else "#bbb"
    return f'{glow}<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{INK}" stroke-width="5"/>'


def heart(x, y, s=1.0, full=True):
    fill = "#e5484d" if full else "#fff"
    return (f'<path transform="translate({x},{y}) scale({s})" d="M0,18 C-30,-6 -24,-30 -10,-30 C-4,-30 0,-24 0,-20 '
            f'C0,-24 4,-30 10,-30 C24,-30 30,-6 0,18 Z" fill="{fill}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>')


def bubble(x, y, w, h, text, tx, ty, size=44, think=False, fill="#fff"):
    lines = text.split("\n")
    lh = size * 1.18
    t0 = y + h / 2 - (len(lines) - 1) * lh / 2 + size * 0.35
    tspans = "".join(f'<tspan x="{x + w / 2}" y="{t0 + i * lh:.0f}">{l}</tspan>' for i, l in enumerate(lines))
    if think:
        tail = "".join(f'<circle cx="{x + w / 2 + (tx - x - w / 2) * f:.0f}" cy="{y + h + (ty - y - h) * f:.0f}" r="{18 - f * 10:.0f}" '
                       f'fill="{fill}" stroke="{INK}" stroke-width="5"/>' for f in (0.3, 0.65, 0.95))
        body = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h / 2}" fill="{fill}" stroke="{INK}" stroke-width="6"/>'
        return tail + body + f'<text font-family="{FONT}" font-size="{size}" text-anchor="middle" fill="{INK}">{tspans}</text>'
    cx = x + w / 2
    base = 60
    bx = min(max(tx, x + 60), x + w - 60 - base)
    by = y + h if ty > y + h else y
    tail = f'<path d="M{bx},{by} L{tx},{ty} L{bx + base},{by} Z" fill="{fill}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>'
    body = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="38" fill="{fill}" stroke="{INK}" stroke-width="6"/>'
    cover = f'<path d="M{bx + 6},{by} L{bx + base - 6},{by}" stroke="{fill}" stroke-width="9"/>'
    return tail + body + cover + f'<text font-family="{FONT}" font-size="{size}" text-anchor="middle" fill="{INK}">{tspans}</text>'


def caption(n, text):
    return (f'<g><rect x="40" y="36" width="{130 + len(text) * 30}" height="92" fill="#ffd84d" stroke="{INK}" stroke-width="6" transform="rotate(-1 40 36)"/>'
            f'<text x="70" y="98" font-family="{FONT}" font-weight="bold" font-size="46" fill="{INK}" transform="rotate(-1 40 36)">{n} · {text}</text></g>')


def boom(x, y, text, size=90, color="#ff6b3d", rot=-8):
    pts = []
    for i in range(24):
        a = 2 * math.pi * i / 24
        r = (size * 1.9) if i % 2 == 0 else (size * 1.25)
        pts.append(f"{x + math.cos(a) * r * 1.35:.0f},{y + math.sin(a) * r:.0f}")
    return (f'<polygon points="{" ".join(pts)}" fill="#fff6a8" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>'
            f'<text x="{x}" y="{y + size * 0.35}" font-family="{FONT}" font-weight="bold" font-size="{size}" text-anchor="middle" '
            f'fill="{color}" stroke="{INK}" stroke-width="4" transform="rotate({rot} {x} {y})">{text}</text>')


def house(x, y, w, h, active=None, labels=True):
    rooms = [("KITCHEN", 0, 0, "#ffe2b8"), ("PLAYGROUND", 1, 0, "#d4efc2"),
             ("BEDROOM", 0, 1, "#e6d6f5"), ("BATHROOM", 1, 1, "#cfe6fb")]
    out = [f'<rect x="{x - 14}" y="{y - 14}" width="{w + 28}" height="{h + 28}" fill="#fffef8" stroke="{INK}" stroke-width="5" '
           f'transform="rotate(-1 {x} {y})"/>']
    rw, rh = w / 2, h / 2
    for name, cx, cy, col in rooms:
        rx, ry = x + cx * rw, y + cy * rh
        glow = 'stroke="#ff9f1c" stroke-width="12"' if active == name else f'stroke="{INK}" stroke-width="5"'
        out.append(f'<rect x="{rx}" y="{ry}" width="{rw}" height="{rh}" fill="{col}" {glow}/>')
        if labels:
            out.append(f'<text x="{rx + rw / 2}" y="{ry + 46}" font-family="{FONT}" font-weight="bold" font-size="34" text-anchor="middle" fill="{INK}">{name}</text>')
    kx, ky = x + rw * 0.72, y + rh * 0.62
    out.append(f'<path d="M{kx - 50},{ky + 30} L{kx + 50},{ky + 30} L{kx + 30},{ky - 30} Z" fill="#ffd23f" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
               f'<circle cx="{kx + 4}" cy="{ky + 8}" r="8" fill="#e8b400"/><circle cx="{kx + 22}" cy="{ky - 8}" r="6" fill="#e8b400"/>')
    px, py = x + rw * 1.72, y + rh * 0.6
    out.append(f'<path d="M{px},{py - 50} L{px + 40},{py} L{px},{py + 50} L{px - 40},{py} Z" fill="#ff7b9c" stroke="{INK}" stroke-width="5"/>'
               f'<path d="M{px},{py + 50} q20,40 -10,70" stroke="{INK}" stroke-width="4" fill="none"/>')
    bx, by = x + rw * 0.65, y + rh * 1.62
    out.append(f'<rect x="{bx - 70}" y="{by - 10}" width="140" height="50" rx="10" fill="#9b7fd1" stroke="{INK}" stroke-width="5"/>'
               f'<rect x="{bx - 70}" y="{by - 30}" width="44" height="34" rx="8" fill="#fff" stroke="{INK}" stroke-width="5"/>')
    tx, ty = x + rw * 1.65, y + rh * 1.62
    out.append(f'<path d="M{tx - 80},{ty - 10} h160 q0,60 -80,60 q-80,0 -80,-60 Z" fill="#fff" stroke="{INK}" stroke-width="5"/>'
               f'<circle cx="{tx - 30}" cy="{ty - 22}" r="14" fill="#bfe3ff" stroke="{INK}" stroke-width="3"/><circle cx="{tx}" cy="{ty - 28}" r="10" fill="#bfe3ff" stroke="{INK}" stroke-width="3"/>')
    return "".join(out)


def table(y=760, color="#d9a066"):
    return (f'<rect x="0" y="{y}" width="{W}" height="{H - y}" fill="{color}"/>'
            f'<path d="M0,{y} H{W}" stroke="{INK}" stroke-width="7"/>'
            + "".join(f'<path d="M{i},{y + 40 + (i % 7) * 20} q120,10 240,0" stroke="#c48b54" stroke-width="5" fill="none"/>'
                      for i in range(0, W, 300)))


def wall(color="#bfe0f2"):
    dots = "".join(f'<circle cx="{(i * 137) % W}" cy="{(i * 71) % 720}" r="5" fill="#fff" opacity=".45"/>' for i in range(60))
    return f'<rect width="{W}" height="{H}" fill="{color}"/>{dots}'


def svg(body, name):
    doc = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
           f'<rect width="{W}" height="{H}" fill="#fff"/>{body}'
           f'<rect x="10" y="10" width="{W - 20}" height="{H - 20}" fill="none" stroke="{INK}" stroke-width="14"/></svg>')
    with open(os.path.join(OUT, name + ".svg"), "w") as f:
        f.write(doc)


# 1 · the problem -------------------------------------------------------------
cage = (f'<rect x="1150" y="470" width="420" height="290" rx="14" fill="#fff8e8" stroke="{INK}" stroke-width="6"/>'
        + "".join(f'<path d="M{1170 + i * 40},470 v290" stroke="{INK}" stroke-width="4"/>' for i in range(10))
        + f'<path d="M1150,470 q210,-120 420,0" fill="none" stroke="{INK}" stroke-width="6"/>')
svg(wall() + table() + researcher(520, 470, 1.05, "think")
    + f'<rect x="230" y="700" width="200" height="16" fill="#555"/><rect x="250" y="610" width="160" height="96" rx="8" fill="#333" stroke="{INK}" stroke-width="5"/>'
    + f'<rect x="760" y="660" width="70" height="100" rx="10" fill="#c97b4a" stroke="{INK}" stroke-width="5"/><path d="M780,640 q10,-20 0,-40 M805,640 q10,-20 0,-40" stroke="#999" stroke-width="5" fill="none"/>'
    + cage + hedgehog(1360, 690, 0.95, flip=True) + boom(1560, 330, "?", 60, "#2f6fd6", 6)
    + bubble(80, 160, 860, 200, "Does our hedgehog prefer\nfood, sleep or play?", 430, 420)
    + bubble(700, 430, 440, 130, "...I can't watch\nit all day!", 610, 470, 38, think=True)
    + caption(1, "THE PROBLEM"), "p1")

# 2 · set up ------------------------------------------------------------------
svg(wall("#cde7d8") + table(640) + house(560, 690, 900, 330, labels=False)
    + sensor(1010, 1000, 0.9)
    + f'<rect x="980" y="660" width="70" height="130" fill="#f08a4b" stroke="{INK}" stroke-width="6"/>'
    + f'<path d="M1010,935 V800" stroke="{INK}" stroke-width="6" stroke-dasharray="14 12"/>'
    + f'<rect x="1080" y="800" width="160" height="66" rx="10" fill="#fff" stroke="{INK}" stroke-width="5"/>'
    + f'<text x="1160" y="846" font-family="{FONT}" font-weight="bold" font-size="40" text-anchor="middle" fill="{INK}">20 cm</text>'
    + led(1560, 930, "#e5484d") + led(1640, 930, "#3ccf6a")
    + f'<text x="1600" y="1010" font-family="{FONT}" font-size="30" text-anchor="middle" fill="{INK}">both on</text>'
    + researcher(250, 470, 0.95, "happy")
    + bubble(420, 170, 760, 180, "Step 1: block at 20 cm\n→ calibrate", 330, 400, 44)
    + bubble(1220, 230, 640, 230, "Step 2: take it out!\nEmpty house =\n2 baseline sweeps", 1330, 690, 40)
    + caption(2, "SET UP"), "p2")

# 3 · run a trial -------------------------------------------------------------
svg(wall("#fde9c8") + house(240, 180, 1280, 660, active="KITCHEN")
    + beam(880, 990, 122, 740, 13) + sensor(880, 990, 0.8)
    + hedgehog(560, 380, 0.85)
    + bubble(80, 470, 330, 120, "nom nom", 420, 400, 46)
    + boom(1320, 950, "BEEP!", 50, "#2f6fd6", 6)
    + heart(1640, 300, 1.4) + heart(1730, 300, 1.4) + heart(1820, 300, 1.4)
    + f'<text x="1730" y="420" font-family="{FONT}" font-weight="bold" font-size="54" text-anchor="middle" fill="#2c9a4a">+ ♥</text>'
    + led(1730, 620, "#3ccf6a", r=26) + f'<text x="1730" y="720" font-family="{FONT}" font-size="32" text-anchor="middle" fill="{INK}">green LED:</text><text x="1730" y="760" font-family="{FONT}" font-size="32" text-anchor="middle" fill="{INK}">gaining</text>'
    + caption(3, "RUN A TRIAL"), "p3")

# 4 · drama -------------------------------------------------------------------
left = (f'<clipPath id="L"><polygon points="20,20 1010,20 900,1060 20,1060"/></clipPath>'
        f'<g clip-path="url(#L)"><rect width="{W}" height="{H}" fill="#d4efc2"/>'
        + "".join(f'<path d="M{i},20 V1060" stroke="#c2e6ab" stroke-width="60"/>' for i in range(60, 1000, 160))
        + f'<path d="M640,250 L740,350 L640,450 L540,350 Z" fill="#ff7b9c" stroke="{INK}" stroke-width="6"/><path d="M640,450 q40,90 -20,180 q-40,60 10,120" stroke="{INK}" stroke-width="5" fill="none"/>'
        + hedgehog(380, 760, 0.95, mood="dead")
        + heart(160, 230, 1.3, False) + heart(250, 230, 1.3, False) + heart(340, 230, 1.3, False)
        + led(800, 900, "#e5484d", r=26)
        + boom(520, 560, "GAME OVER", 64, "#e5484d", -6) + '</g>'
        + f'<polygon points="20,20 1010,20 900,1060 20,1060" fill="none" stroke="{INK}" stroke-width="10"/>')
right = (f'<clipPath id="R"><polygon points="1040,20 1900,20 1900,1060 930,1060"/></clipPath>'
         f'<g clip-path="url(#R)"><rect width="{W}" height="{H}" fill="#3b2f63"/>'
         + "".join(f'<circle cx="{1100 + (i * 173) % 800}" cy="{60 + (i * 97) % 380}" r="5" fill="#fff6a8"/>' for i in range(18))
         + f'<circle cx="1760" cy="140" r="60" fill="#fff6a8"/><circle cx="1790" cy="120" r="58" fill="#3b2f63"/>'
         + f'<rect x="1150" y="700" width="560" height="140" rx="24" fill="#9b7fd1" stroke="{INK}" stroke-width="6"/>'
         + f'<rect x="1160" y="640" width="160" height="80" rx="20" fill="#fff" stroke="{INK}" stroke-width="6"/>'
         + hedgehog(1440, 650, 0.8, mood="sleep")
         + f'<text x="1660" y="480" font-family="{FONT}" font-weight="bold" font-size="90" fill="#fff6a8">Z</text>'
         + f'<text x="1740" y="410" font-family="{FONT}" font-weight="bold" font-size="66" fill="#fff6a8">z</text>'
         + f'<text x="1800" y="360" font-family="{FONT}" font-weight="bold" font-size="46" fill="#fff6a8">z</text>'
         + boom(1460, 960, "REVIVED!", 54, "#2c9a4a", -4)
         + heart(1650, 560, 1.3) + '</g>'
         + f'<polygon points="1040,20 1900,20 1900,1060 930,1060" fill="none" stroke="{INK}" stroke-width="10"/>')
svg(left + right
    + bubble(1070, 150, 560, 150, "10 s nap in the\nbedroom...", 1380, 560, 42)
    + caption(4, "TOO MUCH PLAY!"), "p4")

# 5 · read the result ---------------------------------------------------------
log = ["128630,room,bedroom", "138692,revive,1", "139211,dwell_ms,519", "149908,room,bedroom", "159853,room,playground"]
screen = (f'<rect x="760" y="250" width="980" height="560" rx="20" fill="#1e1e1e" stroke="{INK}" stroke-width="8"/>'
          f'<path d="M640,810 H1860 L1800,880 H700 Z" fill="#9aa3ad" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>'
          + house(800, 290, 420, 250, active="BEDROOM", labels=False)
          + hedgehog(890, 500, 0.32, mood="sleep")
          + "".join(f'<text x="1270" y="{320 + i * 56}" font-family="Menlo,monospace" font-size="30" fill="#9cdcfe">{l}</text>' for i, l in enumerate(log))
          + heart(860, 620, 1.0) + heart(920, 620, 1.0) + heart(980, 620, 1.0, False)
          + f'<text x="1050" y="640" font-family="{FONT}" font-size="34" fill="#fff">time in each room: logged</text>')
svg(wall("#e3dcf3") + table(880, "#c9925c") + screen + researcher(340, 540, 1.0, "wow")
    + bubble(60, 140, 780, 200, "Every room change has\na timestamp + dwell!", 330, 450)
    + caption(5, "READ THE RESULT"), "p5")

# 6 · what the data shows -----------------------------------------------------
data = [("kitchen", 255, "#ffb45c"), ("bathroom", 111, "#7cc0f5"), ("playground", 87, "#8fd16f"), ("bedroom", 69, "#b494e6")]
bx0, by0, bh = 260, 900, 480
bars = [f'<rect x="200" y="260" width="1050" height="740" rx="24" fill="#fff" stroke="{INK}" stroke-width="7"/>',
        f'<text x="725" y="330" font-family="{FONT}" font-weight="bold" font-size="44" text-anchor="middle" fill="{INK}">seconds in each room (640 s run)</text>',
        f'<path d="M{bx0},{by0} H1210" stroke="{INK}" stroke-width="6"/>']
for i, (name, v, col) in enumerate(data):
    h = bh * v / 255
    x = bx0 + 30 + i * 235
    bars.append(f'<rect x="{x}" y="{by0 - h:.0f}" width="170" height="{h:.0f}" fill="{col}" stroke="{INK}" stroke-width="6"/>'
                f'<text x="{x + 85}" y="{by0 - h - 18:.0f}" font-family="{FONT}" font-weight="bold" font-size="46" text-anchor="middle" fill="{INK}">{v}</text>'
                f'<text x="{x + 85}" y="{by0 + 54}" font-family="{FONT}" font-size="36" text-anchor="middle" fill="{INK}">{name}</text>')
hat = (f'<g transform="translate(1640,690) scale(.62)"><rect x="-60" y="-40" width="120" height="50" fill="#fff" stroke="{INK}" stroke-width="6"/>'
       f'<circle cx="-40" cy="-60" r="40" fill="#fff" stroke="{INK}" stroke-width="6"/><circle cx="40" cy="-60" r="40" fill="#fff" stroke="{INK}" stroke-width="6"/>'
       f'<circle cx="0" cy="-80" r="46" fill="#fff" stroke="{INK}" stroke-width="6"/></g>')
svg(wall("#fde9c8") + "".join(bars) + hedgehog(1560, 760, 1.15) + hat
    + boom(1560, 280, "FOODIE!", 70, "#e07b00", -6)
    + bubble(1290, 900, 590, 130, "Next: a real animal,\nsame house.", 1450, 860, 36)
    + caption(6, "WHAT THE DATA SHOWS"), "p6")
