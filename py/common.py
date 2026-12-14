"""Shared helpers for both pages: covers, escaping, and saving notes (in this browser, and for the team)."""
import json

import sync
from data import CASES

try:  # inside the browser (PyScript)
    from pyscript import window
except ImportError:  # plain Python, e.g. when testing on your own computer
    window = None


def real(node):
    """A DOM lookup's result, or None when nothing was found.
    Pyodide turns a JavaScript null into JsNull, which is not None, so 'is None' alone would miss it."""
    return None if node is None or type(node).__name__ == "JsNull" else node


def pad(n):
    return str(n).zfill(2)


def esc(s):
    """Make text safe to put inside HTML."""
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&#39;"))


# ---------- covers ----------

def cover_html(i):
    """A case cover: the archival photo, mounted like a print. If the photo cannot load, the colour shows."""
    c = CASES[i]
    bg = c["cover"][0]
    photo = c.get("photo")
    img = (f'<img src="{esc(photo["url"])}" alt="" loading="lazy" referrerpolicy="no-referrer" '
           f'onerror="this.remove()">') if photo else ""
    return (f'<div class="cov tilt" style="--c:{bg}">{img}'
            f'<span class="cn"><small>No.</small>{pad(i + 1)}</span></div>')


# ---------- covers lean toward the mouse, like a print you pick up ----------

def _tilt_move(event):
    card = event.currentTarget.querySelector(".tilt") if not event.currentTarget.classList.contains("tilt") else event.currentTarget
    if card is None:
        return
    r = card.getBoundingClientRect()
    x = (event.clientX - r.left) / max(1, r.width)
    y = (event.clientY - r.top) / max(1, r.height)
    card.classList.add("on")
    card.style.setProperty("--ry", f"{(x - 0.5) * 18:.1f}deg")
    card.style.setProperty("--rx", f"{(0.5 - y) * 14:.1f}deg")
    card.style.setProperty("--gx", f"{x * 100:.0f}%")
    card.style.setProperty("--gy", f"{y * 100:.0f}%")


def _tilt_leave(event):
    card = event.currentTarget.querySelector(".tilt") if not event.currentTarget.classList.contains("tilt") else event.currentTarget
    if card is None:
        return
    card.classList.remove("on")
    card.style.setProperty("--ry", "0deg")
    card.style.setProperty("--rx", "0deg")


_tilt_proxies = []


def add_tilt(elements):
    """Attach the lean effect to each element (or to the .tilt cover inside it)."""
    from pyscript.ffi import create_proxy
    if not _tilt_proxies:
        _tilt_proxies.extend([create_proxy(_tilt_move), create_proxy(_tilt_leave)])
    move, leave = _tilt_proxies
    for el in elements:
        el.addEventListener("pointermove", move)
        el.addEventListener("pointerleave", leave)


# ---------- notes are saved in this browser (localStorage); sync.py shares them with the team ----------

def load(key, default):
    try:
        raw = window.localStorage.getItem(key)
        return default if raw is None else json.loads(raw)
    except Exception:
        return default


def save(key, value):
    shared = sync.watching(key)
    old = load(key, None) if shared else None
    try:
        window.localStorage.setItem(key, json.dumps(value))
    except Exception:
        return False
    if shared:
        sync.record(key, old, value)     # queue the change for the team
    return True


def key_highlights(i, version):
    return f"casebook-{pad(i + 1)}-highlights-{version}"


def key_own_text(i):
    return f"casebook-{pad(i + 1)}-own-text"


def key_version(i):
    return f"casebook-{pad(i + 1)}-version"


def key_notes(i):
    return f"casebook-{pad(i + 1)}-notes"


def key_official(i):
    return f"casebook-{pad(i + 1)}-official-questions"


def key_chain(i):
    """The logic chain: a list of steps {id, o (order), s (text), by}."""
    return f"casebook-{pad(i + 1)}-chain"


def key_sides(i):
    """Sides the team reworked with the AI helper: {field: new text}, field like 'q0-a' or 'dialectic'."""
    return f"casebook-{pad(i + 1)}-sides"


def key_stress(i):
    """The last stress test of the team's argument: {result, by, at}."""
    return f"casebook-{pad(i + 1)}-stress"


def note_count(i):
    marks = len(load(key_highlights(i, "retold"), [])) + len(load(key_highlights(i, "own"), []))
    written = [v for v in load(key_notes(i), {}).values() if v and v.strip()]
    steps = [st for st in load(key_chain(i), []) if st.get("s", "").strip()]
    return marks + len(written) + len(steps)
