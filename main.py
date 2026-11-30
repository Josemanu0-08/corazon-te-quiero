# Corazón de "Te quiero" en 20 idiomas — hecho en Python (PyScript / MicroPython)
# Las palabras se colocan rectas, en filas centradas que rellenan la forma del corazón.
import math
import random
from pyscript import document, window
from pyscript.ffi import create_proxy

CENTER_TEXT = "Te quiero tesoro ❤️"

PHRASES = [
    ("English", "I love you"),
    ("Español", "Te quiero"),
    ("Français", "Je t'aime"),
    ("Deutsch", "Ich liebe dich"),
    ("Italiano", "Ti amo"),
    ("Português", "Eu te amo"),
    ("Русский", "Я тебя люблю"),
    ("日本語", "愛してる"),
    ("中文", "我爱你"),
    ("한국어", "사랑해"),
    ("العربية", "أحبك"),
    ("हिन्दी", "मैं तुमसे प्यार करता हूँ"),
    ("Türkçe", "Seni seviyorum"),
    ("Nederlands", "Ik hou van jou"),
    ("Ελληνικά", "Σ'αγαπώ"),
    ("Polski", "Kocham cię"),
    ("Svenska", "Jag älskar dig"),
    ("עברית", "אני אוהב אותך"),
    ("Kiswahili", "Nakupenda"),
    ("Tagalog", "Mahal kita"),
]

WORD_FONT = "600 {}px system-ui, 'Segoe UI', sans-serif"
CENTER_FONT = "700 {}px Georgia, 'Times New Roman', serif"
SIZE_STEPS = (1.0, 0.62, 0.8, 0.5, 0.9, 0.56, 0.7)   # tamaños por fila (relativos)

canvas = document.getElementById("c")
ctx = canvas.getContext("2d")

W = 0
H = 0
CX = 0
CY = 0
R = 1
WORDS = []
CENTER = {"y": 0, "size": 10}
END_WORDS = 1.0
selected = -1
t0 = None


def inside(x, y):
    """Ecuación implícita del corazón: (x²+y²−1)³ − x²y³ ≤ 0."""
    a = x * x + y * y - 1
    return a * a * a - x * x * y * y * y <= 0


def segments(y_top, y_bot):
    """Tramos horizontales (en coordenadas del corazón) que caben enteros en la fila."""
    segs = []
    start = None
    x = -1.2
    step = 0.004
    while x <= 1.2:
        ok = inside(x, y_top) and inside(x, y_bot) and inside(x, (y_top + y_bot) / 2)
        if ok and start is None:
            start = x
        elif not ok and start is not None:
            segs.append((start, x - step))
            start = None
        x += step
    if start is not None:
        segs.append((start, 1.2))
    return segs


def text_width(text, size, font=WORD_FONT):
    ctx.font = font.format(size)
    return ctx.measureText(text).width


def layout():
    global WORDS, END_WORDS, CX, CY, R
    random.seed(7)
    # El corazón ocupa x ∈ [-1.14, 1.14], y ∈ [-1, 1.24]
    R = min(W * 0.47 / 1.14, (H - 110) * 0.94 / 2.24)
    CX = W / 2
    CY = (H - 60) / 2 + 0.12 * R          # centro visual del corazón
    base = max(9, R / 8.5)
    gap = base * 0.45

    # Texto central: en la parte ancha del corazón
    cy_heart = 0.15
    cw = 0
    for (a, b) in segments(cy_heart + 0.12, cy_heart - 0.12):
        cw = max(cw, b - a)
    csize = base * 2.1
    while csize > 10 and text_width(CENTER_TEXT, int(csize), CENTER_FONT) > cw * R * 0.92:
        csize -= 1
    CENTER["y"] = CY - cy_heart * R
    CENTER["size"] = int(csize)
    band_top = CENTER["y"] - csize * 0.7
    band_bot = CENTER["y"] + csize * 0.7

    # Filas desde el texto central hacia arriba y hacia abajo (sin huecos)
    rows = []
    top_limit = CY - 1.24 * R
    bottom_limit = CY + 1.0 * R
    y = band_top
    k = 0
    while True:
        size = int(base * SIZE_STEPS[k % len(SIZE_STEPS)])
        h = size * 1.3
        if y - h < top_limit:
            break
        rows.append((y - h, size, h))
        y -= h
        k += 1
    y = band_bot
    k = 1
    while True:
        size = int(base * SIZE_STEPS[k % len(SIZE_STEPS)])
        h = size * 1.3
        if y + h > bottom_limit:
            break
        rows.append((y, size, h))
        y += h
        k += 1
    rows.sort()

    words = []
    phrase_i = 0
    for (y, size, h) in rows:
        y_mid = y + h / 2
        for (a, b) in segments((CY - y) / R, (CY - y - h) / R):
            avail = (b - a) * R
            line = []
            used = 0
            tries = 0
            while tries < len(PHRASES):
                p = phrase_i % len(PHRASES)
                wdt = text_width(PHRASES[p][1], size)
                need = wdt if not line else wdt + gap
                if used + need <= avail:
                    line.append((p, wdt))
                    used += need
                    phrase_i += 1
                    tries = 0
                else:
                    phrase_i += 1
                    tries += 1
            if not line:
                continue
            x = CX + a * R + (avail - used) / 2
            for (p, wdt) in line:
                words.append({"x": x + wdt / 2, "y": y_mid, "p": p, "size": size,
                              "hue": 335 + random.random() * 25,
                              "light": 60 + int(18 * size / base)})
                x += wdt + gap

    # Orden de aparición aleatorio, como si se fuera encendiendo
    order = list(range(len(words)))
    for i in range(len(order) - 1, 0, -1):
        j = int(random.random() * (i + 1))
        order[i], order[j] = order[j], order[i]
    for k, idx in enumerate(order):
        words[idx]["delay"] = 0.2 + k * (4.5 / max(1, len(words)))
    WORDS = words
    END_WORDS = 5.0


PARTICLES = []
for _ in range(40):
    PARTICLES.append([random.random(), random.random(), 0.3 + random.random() * 0.7, random.random()])


def resize(*args):
    global W, H
    dpr = window.devicePixelRatio or 1
    W = window.innerWidth
    H = window.innerHeight
    canvas.width = int(W * dpr)
    canvas.height = int(H * dpr)
    canvas.style.width = str(W) + "px"
    canvas.style.height = str(H) + "px"
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
    layout()


def clamp(v):
    return 0.0 if v < 0 else (1.0 if v > 1 else v)


def draw(now):
    global t0
    if t0 is None:
        t0 = now
    t = now - t0

    # Fondo
    g = ctx.createRadialGradient(CX, CY, 0, CX, CY, max(W, H) * 0.7)
    g.addColorStop(0, "#2a0717")
    g.addColorStop(1, "#0b0208")
    ctx.fillStyle = g
    ctx.fillRect(0, 0, W, H)

    ctx.textAlign = "center"
    ctx.textBaseline = "middle"

    # Corazoncitos que suben
    for p in PARTICLES:
        p[1] -= 0.0008 * p[2]
        if p[1] < -0.05:
            p[1] = 1.05
            p[0] = random.random()
        ctx.fillStyle = "rgba(255,90,150,{})".format(0.12 + 0.2 * p[3])
        ctx.font = "{}px serif".format(int(8 + 12 * p[2]))
        ctx.fillText("♥", p[0] * W + math.sin(t + p[3] * 6) * 12, p[1] * H)

    # Latido: todo el corazón se escala desde su centro
    b1 = math.sin(t * 2 * math.pi * 1.1) ** 16
    b2 = math.sin(t * 2 * math.pi * 1.1 - 0.6) ** 16
    beat = 1 + 0.035 * b1 + 0.015 * b2
    ctx.save()
    ctx.translate(CX, CY)
    ctx.scale(beat, beat)
    ctx.translate(-CX, -CY)

    ctx.shadowColor = "rgba(255,60,130,0.7)"
    ctx.shadowBlur = 6
    for w in WORDS:
        a = clamp((t - w["delay"]) / 0.5)
        if a <= 0:
            continue
        hi = selected == w["p"]
        if selected >= 0 and not hi:
            a *= 0.22
        ctx.font = WORD_FONT.format(w["size"])
        if hi:
            ctx.fillStyle = "rgba(255,255,255,{})".format(a)
        else:
            ctx.fillStyle = "hsla({},95%,{}%,{})".format(int(w["hue"]), w["light"], a)
        ctx.fillText(PHRASES[w["p"]][1], w["x"], w["y"])

    # Texto central
    a = clamp((t - END_WORDS) / 1.2)
    if a > 0:
        ctx.shadowBlur = 22
        ctx.shadowColor = "rgba(255,80,150,1)"
        ctx.fillStyle = "rgba(255,240,246,{})".format(a)
        ctx.font = CENTER_FONT.format(CENTER["size"])
        ctx.fillText(CENTER_TEXT, CX, CENTER["y"])
    ctx.restore()
    ctx.shadowBlur = 0


def frame(ts):
    draw(ts / 1000)
    window.requestAnimationFrame(frame_proxy)


frame_proxy = create_proxy(frame)


def restart(evt):
    global t0
    t0 = None


# Botones de idiomas: "¿Encuentras el tuyo?"
langs = document.getElementById("langs")
hint = document.getElementById("hint")
buttons = []
HINT = "¿Encuentras tu idioma? · Toca el corazón para repetir"


def make_handler(i):
    def handler(evt):
        global selected
        selected = -1 if selected == i else i
        for j, b in enumerate(buttons):
            b.className = "on" if j == selected else ""
        hint.textContent = (PHRASES[i][0] + ": " + PHRASES[i][1]) if selected >= 0 else HINT
    return create_proxy(handler)


for i, (lang, text) in enumerate(PHRASES):
    b = document.createElement("button")
    b.textContent = lang
    b.title = text
    b.onclick = make_handler(i)
    langs.appendChild(b)
    buttons.append(b)

hint.textContent = HINT
canvas.onclick = create_proxy(restart)
window.onresize = create_proxy(resize)
resize()
document.getElementById("loading").remove()
window.requestAnimationFrame(frame_proxy)
