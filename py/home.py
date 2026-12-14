"""Home page: fifteen photographs hang in a slow 3D carousel around the centre text.
They fly out of a pile when the page opens. Front prints are near and bright; back prints are far and faded,
like Elliot Eriksson's home page. Moving the mouse leans the whole carousel a little."""
import math

from pyscript import document, window
from pyscript.ffi import create_proxy

import sync
import settings
from data import CASES
from common import pad, esc, cover_html, note_count, add_tilt
from importer import setup_import

stage = document.getElementById("stage")
ring = document.getElementById("ring")
label = document.getElementById("label")
REDUCE = window.matchMedia("(prefers-reduced-motion: reduce)").matches
N = len(CASES)
TILT = math.radians(33)          # how far the carousel leans toward us
TURN_MS = 120000                 # one full turn takes two minutes

ring.innerHTML = "".join(
    f'<a href="case.html#c{pad(i + 1)}" data-i="{i}" aria-label="Case {i + 1}: {esc(c["title"])}">{cover_html(i)}</a>'
    for i, c in enumerate(CASES))
cards = [ring.children.item(i) for i in range(N)]

# Each print starts a little off-centre and turned, like a messy pile on a table.
pile = [(((i * 53) % 21 - 10) * 1.6, ((i * 29) % 13 - 6) * 1.6, ((i * 37) % 17 - 8) * 1.6) for i in range(N)]

size = {"Rx": 500, "Rz": 400, "cw": 120, "ch": 150}
state = {"base": math.pi / 2, "paused": False, "hovered": None,
         "start": window.performance.now(), "last": window.performance.now()}
INTRO_MS = 0 if REDUCE else 1600


def measure(*_):
    W, H = stage.clientWidth, stage.clientHeight
    narrow = W < 700
    cw = max(58, W * 0.16) if narrow else min(140, max(96, W * 0.088))
    ch = cw * 1.25
    P = 1600 if narrow else 2600                     # same as the CSS perspective
    Rx = min(W * (0.44 if narrow else 0.40), 640)    # how wide the carousel is
    Rz = 640                                         # how deep: shrink until the front print fits
    while Rz > 120:
        s = P / (P - Rz * math.cos(TILT))
        if H / 2 + (Rz * math.sin(TILT) + ch / 2) * s <= H - 14:
            break
        Rz -= 10
    size.update(Rx=Rx, Rz=Rz, cw=cw, ch=ch)
    ring.style.setProperty("--cw", f"{cw}px")


def ease(t):
    return 1 - (1 - t) ** 3


def place_label(card):
    r, s = card.getBoundingClientRect(), stage.getBoundingClientRect()
    lw, lh = label.offsetWidth, label.offsetHeight
    left = max(8, min(stage.clientWidth - lw - 8, r.left - s.left + r.width / 2 - lw / 2))
    top = (r.bottom - s.top + 10) if (r.top - s.top < 90) else (r.top - s.top - lh - 10)
    label.style.left = f"{left}px"
    label.style.top = f"{top}px"


def frame(now):
    dt = min(64, now - state["last"])
    state["last"] = now
    if not state["paused"] and not REDUCE:
        state["base"] += dt * (2 * math.pi / TURN_MS)
    p = 1 if INTRO_MS == 0 else ease(max(0, min(1, (now - state["start"] - 200) / INTRO_MS)))
    Rx, Rz, cw, ch = size["Rx"], size["Rz"], size["cw"], size["ch"]
    hovered = state["hovered"]
    for i, card in enumerate(cards):
        a = state["base"] + i * 2 * math.pi / N
        x, z0 = Rx * math.cos(a), Rz * math.sin(a)             # an oval on the floor
        y, z = z0 * math.sin(TILT), z0 * math.cos(TILT)         # leaned toward us
        depth = (math.sin(a) + 1) / 2                           # 0 at the back, 1 at the front
        k = max(0, min(1, p * 1.2 - (i / N) * 0.2))
        px, py, pr = pile[i]
        x, y, z = px + (x - px) * k, py + (y - py) * k, z * k
        yaw = -math.cos(a) * 24 * k                             # side prints turn toward the middle
        lift = 1.07 if (hovered is not None and int(hovered.dataset.i) == i) else 1
        card.style.transform = (f"translate3d({x - cw / 2:.1f}px, {y - ch / 2:.1f}px, {z:.1f}px) "
                                f"rotateY({yaw:.1f}deg) rotateZ({pr * (1 - k):.1f}deg) scale({lift})")
        card.style.filter = f"saturate({0.72 + 0.28 * depth:.2f}) brightness({0.86 + 0.14 * depth:.2f})"
    if hovered is not None:
        place_label(hovered)
    window.requestAnimationFrame(frame_proxy)


def show(event):
    card = event.currentTarget
    i = int(card.dataset.i)
    state["hovered"], state["paused"] = card, True
    label.textContent = f"No. {i + 1}  {CASES[i]['title']}"
    label.style.opacity = 1


def hide(event):
    state["hovered"], state["paused"] = None, False
    label.style.opacity = 0


def lean(event):
    """Lean the whole carousel a little toward the mouse."""
    r = stage.getBoundingClientRect()
    mx = (event.clientX - r.left) / max(1, r.width) - 0.5
    my = (event.clientY - r.top) / max(1, r.height) - 0.5
    ring.style.transform = f"rotateX({-my * 7:.2f}deg) rotateY({mx * 10:.2f}deg)"


def unlean(event):
    ring.style.transform = "rotateX(0deg) rotateY(0deg)"


frame_proxy = create_proxy(frame)
proxies = [create_proxy(f) for f in (show, hide, measure, lean, unlean)]
show_p, hide_p, measure_p, lean_p, unlean_p = proxies
for card in cards:
    for name, handler in (("pointerenter", show_p), ("focus", show_p), ("pointerleave", hide_p), ("blur", hide_p)):
        card.addEventListener(name, handler)
add_tilt(cards)
if not REDUCE:
    stage.addEventListener("pointermove", lean_p)
    stage.addEventListener("pointerleave", unlean_p)
measure()
window.ResizeObserver.new(measure_p).observe(stage)


def render_index(*_):
    rows = []
    for i, c in enumerate(CASES):
        k = note_count(i)
        tag = f"{k} note{'s' if k > 1 else ''}" if k else ("Playoff case" if c["playoff"] else "")
        rows.append(f'<a class="row" href="case.html#c{pad(i + 1)}">{cover_html(i)}'
                    f'<div><b>{esc(c["title"])}</b><span>{esc(c["question"])}</span></div><em>{tag}</em></a>')
    document.getElementById("rows").innerHTML = "".join(rows)


render_index()
import_proxies = setup_import(render_index)

# Python is ready: lift the loading screen and start the carousel.
document.body.classList.add("ready")
state["start"] = state["last"] = window.performance.now()
window.requestAnimationFrame(frame_proxy)

# Then bring in the team's changes (the list of cases redraws if any arrive).
settings.setup()
await sync.start(render_index)
