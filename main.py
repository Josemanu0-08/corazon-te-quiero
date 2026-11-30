# Corazón de "Te quiero" en 20 idiomas — hecho en Python (PyScript / MicroPython)
# Las palabras se colocan rectas, en filas centradas que rellenan la forma del corazón.
import json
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
    top = document.getElementById("title").offsetHeight + 14
    avail = H - top - (240 if W < 700 else 80)   # sitio para el texto y el reproductor
    R = min(W * 0.47 / 1.14, avail * 0.96 / 2.24)
    CX = W / 2
    CY = top + (avail - 2.24 * R) / 2 + 1.24 * R   # centro del corazón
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

    # Orden de aparición: en espiral, desde fuera hasta el centro
    turns = 3.0
    rmax = 0.001
    for w in words:
        dx = (w["x"] - CX) / R
        dy = (w["y"] - CENTER["y"]) / R
        w["r"] = math.sqrt(dx * dx + dy * dy)
        w["a"] = ((math.atan2(dy, dx) + math.pi / 2) / (2 * math.pi)) % 1.0  # 0 = arriba
        rmax = max(rmax, w["r"])
    for w in words:
        s = (1 - w["r"] / rmax) * turns           # posición aproximada en la espiral
        k = int(math.floor(s - w["a"] + 0.5))      # vuelta de la espiral más cercana
        w["key"] = k + w["a"]
    words.sort(key=lambda w: w["key"])
    total = 7.0
    for i, w in enumerate(words):
        w["delay"] = 0.4 + i * (total / max(1, len(words)))
    WORDS = words
    END_WORDS = total + 0.8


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
    if not started:
        t = -1.0
    else:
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


# ---------- Texto sincronizado con la canción (archivo lyrics.lrc) ----------
def load_lrc(path):
    """Lee líneas con formato [mm:ss.xx] texto y las devuelve ordenadas por tiempo."""
    lines = []
    try:
        with open(path) as f:
            for raw in f.read().split("\n"):
                raw = raw.strip()
                while raw.startswith("[") and "]" in raw:
                    tag = raw[1:raw.index("]")]
                    raw_rest = raw[raw.index("]") + 1:]
                    try:
                        mm, ss = tag.split(":")
                        lines.append([int(mm) * 60 + float(ss), raw_rest.strip()])
                    except Exception:
                        pass
                    raw = raw_rest.strip() if raw_rest.strip().startswith("[") else ""
    except Exception:
        pass
    lines.sort(key=lambda x: x[0])
    return lines


LYRICS = load_lrc("lyrics.lrc")
lyric_el = document.getElementById("lyric")
song = {"time": 0.0, "stamp": 0.0, "playing": False, "got": False, "asked": -10.0}
current_line = -1


def on_message(evt):
    """El reproductor de YouTube nos dice por qué segundo de la canción va."""
    try:
        if "youtube.com" not in str(evt.origin):
            return
        data = json.loads(evt.data)
    except Exception:
        return
    info = data.get("info") if isinstance(data, dict) else None
    if not isinstance(info, dict):
        return
    song["got"] = True
    if "playerState" in info:
        song["playing"] = info["playerState"] == 1
        card = document.getElementById("card")
        if song["playing"]:
            card.classList.add("playing")
        else:
            card.classList.remove("playing")
    if "currentTime" in info:
        song["time"] = float(info["currentTime"])
        song["stamp"] = window.performance.now() / 1000


window.addEventListener("message", create_proxy(on_message))


def update_lyrics(now):
    global current_line
    if not started:
        return
    music = document.getElementById("music")
    if not song["got"] and now - song["asked"] > 1:
        song["asked"] = now
        music.contentWindow.postMessage('{"event":"listening","id":1,"channel":"widget"}', "*")
    pos = song["time"] + ((now - song["stamp"]) if song["playing"] else 0)
    idx = -1
    for i, (tm, _) in enumerate(LYRICS):
        if tm <= pos:
            idx = i
        else:
            break
    if idx != current_line:
        current_line = idx
        text = LYRICS[idx][1] if idx >= 0 else ""
        lyric_el.classList.remove("in")
        lyric_el.offsetWidth  # reinicia la animación de entrada
        lyric_el.textContent = text
        if text:
            lyric_el.classList.add("in")


def frame(ts):
    draw(ts / 1000)
    update_lyrics(ts / 1000)
    window.requestAnimationFrame(frame_proxy)


frame_proxy = create_proxy(frame)


started = False


def start(evt):
    """Al tocar: empieza la canción y la animación (los navegadores exigen un toque para el sonido)."""
    global started, t0
    if started:
        return
    started = True
    t0 = None
    music = document.getElementById("music")
    music.contentWindow.postMessage('{"event":"command","func":"playVideo","args":""}', "*")
    document.getElementById("start").classList.add("hide")
    document.getElementById("title").classList.add("show")


document.getElementById("start").onclick = create_proxy(start)
document.getElementById("start-text").textContent = "Toca para abrir ❤️"
window.onresize = create_proxy(resize)
resize()
window.requestAnimationFrame(frame_proxy)
