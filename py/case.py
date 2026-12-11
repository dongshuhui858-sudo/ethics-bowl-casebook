"""Case page with three sections, switched from the dial at the bottom of the page.

Case text:  read the case, select words, mark them (key fact, tension, question), write margin notes.
Both sides: each discussion question with one side on the left and one on the right,
            ending in a dialectical view, in the manner of the Both Sides site.
Notes:      everything you marked in the text, plus your team's own thinking.
"""
import math
import re
import time
import random

from pyscript import document, window
from pyscript.ffi import create_proxy, to_js

import sync
from data import CASES
from common import (pad, esc, cover_html, load, save, add_tilt,
                    key_highlights, key_own_text, key_version, key_notes, key_official)
from importer import setup_import

TYPES = [("fact", "Key fact"), ("tension", "Tension"), ("question", "Question")]
TYPE_NAME = dict(TYPES)
COLOUR = {"fact": "var(--fact)", "tension": "var(--tension)", "question": "var(--question)"}
NOTE_FIELDS = [("stand", "Where our team lands"), ("against", "The strongest point against us"),
               ("judges", "Questions we expect from the judges")]
REDUCE = window.matchMedia("(prefers-reduced-motion: reduce)").matches

page = {"ci": 0, "tab": "text", "last_case": -1, "pending_focus": None, "selection": None, "wait": None}
proxies = []                      # keep every proxy alive for as long as the page is open


def proxy(fn):
    p = create_proxy(fn)
    proxies.append(p)
    return p


def el(id_):
    return document.getElementById(id_)


# ---------- reading the address: #c03, #c03-sides, #c03-notes ----------

def parse_hash():
    m = re.match(r"^#c(\d\d)(?:-(sides|notes))?$", window.location.hash or "")
    page["ci"] = min(15, max(1, int(m.group(1)))) - 1 if m else 0
    page["tab"] = m.group(2) if (m and m.group(2)) else "text"


# ---------- what is saved for this case ----------

def version():
    """Once the official text is imported or pasted, always show it; the retold text is only a stand-in."""
    return "own" if load(key_own_text(page["ci"]), "").strip() else "retold"


def get_marks(v):
    return load(key_highlights(page["ci"], v), [])


def set_marks(v, marks):
    return save(key_highlights(page["ci"], v), marks)


def split_paragraphs(text):
    parts = re.split(r"\r?\n\s*\r?\n", text)
    if len(parts) == 1 and text.count("\n") > 3:      # text copied from a PDF: one line per line
        parts = re.split(r'(?<=[.?!"”])\s*\r?\n', text)
    return [re.sub(r"\s+", " ", p).strip() for p in parts if p.strip()]


def paragraphs():
    if version() == "own":
        return split_paragraphs(load(key_own_text(page["ci"]), ""))
    return CASES[page["ci"]]["text"]


def count_notes():
    ci = page["ci"]
    written = [v for v in load(key_notes(ci), {}).values() if v and v.strip()]
    return len(get_marks("retold")) + len(get_marks("own")) + len(written)


def update_notes_tab():
    k = count_notes()
    el("t-notes").textContent = f"Notes ({k})" if k else "Notes"


# ---------- the page frame and the section dial ----------

def render(*_):
    parse_hash()
    ci, tab = page["ci"], page["tab"]
    c = CASES[ci]
    cid = f"c{pad(ci + 1)}"
    document.title = f"{c['title']} | The Casebook"
    playoff = ", possible playoff case" if c["playoff"] else ""
    photo = c.get("photo")
    credit = (f'<div class="credit">{esc(photo["credit"])}. '
              f'<a href="{esc(photo["page"])}" target="_blank" rel="noopener">Public domain, Wikimedia Commons</a></div>') if photo else ""
    el("chead").innerHTML = (f'{cover_html(ci)}<div><div class="sc">Case {ci + 1} of 15{playoff}</div>'
                             f'<h1 class="disp">{esc(c["title"])}</h1>{credit}</div>')
    add_tilt([el("chead").querySelector(".cov")])
    el("t-text").href, el("t-sides").href, el("t-notes").href = f"#{cid}", f"#{cid}-sides", f"#{cid}-notes"
    suffix = "" if tab == "text" else f"-{tab}"
    prev_i, next_i = (ci + 14) % 15, (ci + 1) % 15
    el("prev").href = f"#c{pad(prev_i + 1)}{suffix}"
    el("next").href = f"#c{pad(next_i + 1)}{suffix}"
    el("prev").innerHTML = f'<i aria-hidden="true">&lsaquo;</i><span><small>Previous case</small><b>{esc(CASES[prev_i]["title"])}</b></span>'
    el("next").innerHTML = f'<i aria-hidden="true">&rsaquo;</i><span><small>Next case</small><b>{esc(CASES[next_i]["title"])}</b></span>'
    el("ticks").innerHTML = "".join(
        f'<a href="#c{pad(i + 1)}{suffix}" class="{"on" if i == ci else ""}" title="{esc(CASES[i]["title"])}">{pad(i + 1)}</a>'
        for i in range(15))
    for t in ("text", "sides", "notes"):
        el("t-" + t).setAttribute("aria-selected", "true" if t == tab else "false")
        el("p-" + t).hidden = t != tab
    center_track()
    update_notes_tab()
    hide_tool()
    {"text": render_text, "sides": render_sides, "notes": render_notes}[tab]()
    if ci != page["last_case"]:
        window.scrollTo(0, 0)
    else:
        y = el("chead").offsetTop + el("chead").offsetHeight - 70
        if window.scrollY > y:
            window.scrollTo(0, y)
    page["last_case"] = ci


SECTIONS = ["text", "sides", "notes"]


def center_track(*_):
    """Slide the row of sections so the current one sits in the middle, like turning a dial."""
    track = el("track")
    on = el("t-" + page["tab"])
    box = track.parentElement
    shift = box.clientWidth / 2 - (on.offsetLeft + on.offsetWidth / 2)
    track.style.transform = f"translateX({shift:.1f}px)"


def go_section(step):
    i = SECTIONS.index(page["tab"])
    j = max(0, min(len(SECTIONS) - 1, i + step))
    if j != i:
        t = SECTIONS[j]
        window.location.hash = f"c{pad(page['ci'] + 1)}" + ("" if t == "text" else f"-{t}")


wheel_state = {"last": 0}


def on_dial_wheel(event):
    event.preventDefault()
    now = window.performance.now()
    if now - wheel_state["last"] < 450:
        return
    wheel_state["last"] = now
    delta = event.deltaY if abs(event.deltaY) >= abs(event.deltaX) else event.deltaX
    go_section(1 if delta > 0 else -1)


def on_dial_key(event):
    if event.key == "ArrowRight":
        go_section(1)
    elif event.key == "ArrowLeft":
        go_section(-1)


# =====================================================================
# Tab 1: case text, with marks and margin notes
# =====================================================================

def markup(text, marks):
    out, pos = "", 0
    for m in sorted(marks, key=lambda m: m["s"]):
        out += esc(text[pos:m["s"]])
        out += f'<mark class="h-{m["k"]}" data-id="{esc(m["id"])}" tabindex="0">{esc(text[m["s"]:m["e"]])}</mark>'
        pos = m["e"]
    return out + esc(text[pos:])


def relocate(marks, ps):
    """Keep each mark on its words even if the text changed; drop the position if the words are gone."""
    changed = False
    for m in marks:
        ok = m.get("p", -1) < len(ps) and ps[m["p"]][m["s"]:m["e"]] == m["q"]
        if ok:
            continue
        m["p"] = -1
        for i, t in enumerate(ps):
            at = t.find(m["q"])
            if at >= 0:
                m["p"], m["s"], m["e"] = i, at, at + len(m["q"])
                break
        changed = True
    return changed


def render_text():
    v, ps = version(), paragraphs()
    all_marks_v = get_marks(v)
    if relocate(all_marks_v, ps):
        set_marks(v, all_marks_v)
    marks = [m for m in all_marks_v if 0 <= m["p"] < len(ps)]
    source = "" if v == "own" else '<span class="sc">Retold version</span>'
    paste_label = "Edit text" if v == "own" else "Paste text"
    back = ""
    legend = "".join(f'<span><i style="background:{COLOUR[k]}"></i>{name}</span>' for k, name in TYPES)
    body = "".join(f'<p data-i="{i}">{markup(t, [m for m in marks if m["p"] == i])}</p>' for i, t in enumerate(ps))
    el("p-text").innerHTML = f"""<div class="reader">
      <div class="srcbar">{source}<button id="pasteBtn">{paste_label}</button>{back}
        <span class="legend">{legend}</span></div>
      <div class="paste" id="paste" hidden>
        <label for="pasteTa" class="sc">Case text</label>
        <textarea id="pasteTa"></textarea>
        <div style="display:flex;gap:10px;flex-wrap:wrap"><button class="btn" id="pasteSave">Use this text</button><button class="btn" id="pasteCancel">Cancel</button></div>
      </div>
      <article class="text" id="text">{body}{official_html()}</article>
      <aside class="margin" id="margin" aria-label="Margin notes"></aside>
    </div>"""
    render_margin()
    el("pasteBtn").addEventListener("click", on_paste_open)
    el("pasteCancel").addEventListener("click", on_paste_cancel)
    el("pasteSave").addEventListener("click", on_paste_save)
    el("text").addEventListener("click", on_mark_click)
    el("text").addEventListener("keydown", on_mark_key)
    if page["pending_focus"]:
        target = page["pending_focus"]
        page["pending_focus"] = None
        mk = document.querySelector(f'#text mark[data-id="{target}"]')
        if mk:
            mk.scrollIntoView(to_js({"block": "center"}))
            focus_note(target)


def official_html():
    qs = load(key_official(page["ci"]), [])
    if not qs:
        return ""
    items = "".join(f"<li>{esc(q)}</li>" for q in qs)
    return f'<section class="official"><div class="sc">Official discussion questions</div><ol>{items}</ol></section>'


def render_margin():
    v, ps = version(), paragraphs()
    marks = sorted([m for m in get_marks(v) if 0 <= m["p"] < len(ps)], key=lambda m: (m["p"], m["s"]))
    box = el("margin")
    if not marks:
        box.innerHTML = ""
        box.style.height = ""
        return
    cards = []
    for m in marks:
        snip = m["q"] if len(m["q"]) <= 70 else m["q"][:68] + "..."
        cards.append(
            f'<div class="mnote" data-id="{esc(m["id"])}" style="--c:{COLOUR[m["k"]]}"><q>{esc(snip)}</q>'
            f'<textarea aria-label="Note on: {esc(snip)}" placeholder="Your thought on this">{esc(m.get("n", ""))}</textarea>'
            f'<div class="act"><span>{TYPE_NAME[m["k"]]}{by_line(m)}</span><button data-del="{esc(m["id"])}">Remove</button></div></div>')
    box.innerHTML = "".join(cards)
    for ta in box.querySelectorAll("textarea"):
        autosize(ta)
    box.addEventListener("input", on_margin_input)
    box.addEventListener("click", on_margin_click)
    layout_margin()


def by_line(m):
    """Who made a mark, once the casebook is shared with a team."""
    return f' &middot; {esc(m["by"])}' if m.get("by") and sync.team() else ""


def autosize(ta):
    ta.style.height = "auto"
    ta.style.height = f"{max(60, ta.scrollHeight + 2)}px"


def layout_margin(*_):
    box = el("margin")
    if box is None:
        return
    cards = list(box.querySelectorAll(".mnote"))
    if window.innerWidth <= 900:
        for c in cards:
            c.style.top = ""
        box.style.height = ""
        return
    top0 = box.getBoundingClientRect().top + window.scrollY
    prev = 0
    for card in cards:
        mk = document.querySelector(f'#text mark[data-id="{card.dataset.id}"]')
        want = (mk.getBoundingClientRect().top + window.scrollY - top0 - 10) if mk else prev
        top = max(want, prev)
        card.style.top = f"{top}px"
        prev = top + card.offsetHeight + 10
    box.style.height = f"{prev}px"


def focus_note(mark_id):
    for x in document.querySelectorAll(".mnote.focus, mark.focus"):
        x.classList.remove("focus")
    card = document.querySelector(f'.mnote[data-id="{mark_id}"]')
    mk = document.querySelector(f'#text mark[data-id="{mark_id}"]')
    if mk:
        mk.classList.add("focus")
    if card:
        card.classList.add("focus")
        wide = window.innerWidth > 900
        card.querySelector("textarea").focus(to_js({"preventScroll": wide}))
        if not wide:
            card.scrollIntoView(to_js({"block": "center"}))


# --- typing in a margin note: save a moment after the last key press ---
pending = {"timer": None, "card": None}


def flush_margin(*_):
    ta = pending["card"]
    if ta is None:
        return
    v, mark_id = version(), ta.closest(".mnote").dataset.id
    marks = get_marks(v)
    for m in marks:
        if m["id"] == mark_id:
            m["n"] = ta.value
    set_marks(v, marks)
    update_notes_tab()


flush_margin_proxy = proxy(flush_margin)


def on_margin_input(event):
    ta = event.target.closest("textarea")
    if ta is None:
        return
    autosize(ta)
    layout_margin()
    pending["card"] = ta
    if pending["timer"] is not None:
        window.clearTimeout(pending["timer"])
    pending["timer"] = window.setTimeout(flush_margin_proxy, 300)


def on_margin_click(event):
    b = event.target.closest("[data-del]")
    if b is None:
        return
    v = version()
    set_marks(v, [m for m in get_marks(v) if m["id"] != b.getAttribute("data-del")])
    render_text()
    update_notes_tab()


def on_mark_click(event):
    mk = event.target.closest("mark")
    if mk:
        focus_note(mk.dataset.id)


def on_mark_key(event):
    mk = event.target.closest("mark")
    if mk and event.key == "Enter":
        focus_note(mk.dataset.id)


def on_paste_open(event):
    el("paste").hidden = False
    el("pasteTa").value = load(key_own_text(page["ci"]), "")
    el("pasteTa").focus()


def on_paste_cancel(event):
    el("paste").hidden = True


def on_paste_save(event):
    value = el("pasteTa").value
    save(key_own_text(page["ci"]), value)
    save(key_version(page["ci"]), "own" if value.strip() else "retold")
    render_text()


def on_use_retold(event):
    save(key_version(page["ci"]), "retold")
    render_text()


# --- the small toolbar that appears over selected words ---
tool = el("tool")


def hide_tool(*_):
    tool.hidden = True
    page["selection"] = None


def paragraph_of(node):
    e = node if node.nodeType == 1 else node.parentElement
    return e.closest("#text p[data-i]") if e else None


def offset_in(par, node, offset):
    r = document.createRange()
    r.selectNodeContents(par)
    r.setEnd(node, offset)
    return len(r.toString())


def place_tool(rect):
    tool.hidden = False
    tw, th = tool.offsetWidth, tool.offsetHeight
    tool.style.left = f"{max(8, min(window.innerWidth - tw - 8, rect.left + rect.width / 2 - tw / 2))}px"
    tool.style.top = f"{(rect.bottom + 10) if rect.top - th - 10 < 110 else (rect.top - th - 10)}px"


def show_message(text, rect):
    tool.innerHTML = f'<span class="msg">{esc(text)}</span>'
    page["selection"] = None
    place_tool(rect)


def snap_to_words(text, a, b):
    """Grow a selection to whole words, then trim spaces at the ends."""
    while a > 0 and text[a - 1].isalnum() and text[a].isalnum():
        a -= 1
    while b < len(text) and b > 0 and text[b - 1].isalnum() and text[b].isalnum():
        b += 1
    while a < b and text[a].isspace():
        a += 1
    while b > a and text[b - 1].isspace():
        b -= 1
    return a, b


def on_select(*_):
    if page["tab"] != "text":
        return
    sel = window.getSelection()
    if sel.rangeCount == 0 or sel.isCollapsed:
        hide_tool()
        return
    r = sel.getRangeAt(0)
    pa, pb = paragraph_of(r.startContainer), paragraph_of(r.endContainer)
    if pa is None or pb is None:
        hide_tool()
        return
    rect = r.getBoundingClientRect()
    if not pa.isSameNode(pb):
        show_message("Select inside one paragraph to mark it.", rect)
        return
    p = int(pa.dataset.i)
    text = paragraphs()[p]
    a, b = snap_to_words(text, offset_in(pa, r.startContainer, r.startOffset), offset_in(pa, r.endContainer, r.endOffset))
    if b - a < 2:
        hide_tool()
        return
    if any(m["p"] == p and a < m["e"] and b > m["s"] for m in get_marks(version())):
        show_message("Part of this is already marked. Click the mark to edit its note.", rect)
        return
    page["selection"] = {"p": p, "s": a, "e": b}
    tool.innerHTML = "".join(f'<button data-k="{k}"><i style="background:{COLOUR[k]}"></i>{name}</button>'
                             for k, name in TYPES)
    place_tool(rect)


on_select_proxy = proxy(on_select)


def on_mouseup(*_):
    window.setTimeout(on_select_proxy, 0)


def on_keyup(event):
    if event.shiftKey or event.key == "Shift":
        on_select()


def on_touchend(*_):
    window.setTimeout(on_select_proxy, 250)


def on_scroll(*_):
    if not tool.hidden:
        hide_tool()


def on_tool_mousedown(event):
    event.preventDefault()          # keep the words selected while the button is pressed


def on_tool_click(event):
    b = event.target.closest("[data-k]")
    chosen = page["selection"]
    if b is None or chosen is None:
        return
    v = version()
    marks = get_marks(v)
    text = paragraphs()[chosen["p"]]
    new_id = f"{int(time.time() * 1000):x}{random.randint(0, 0xffff):04x}"
    marks.append({"id": new_id, "p": chosen["p"], "s": chosen["s"], "e": chosen["e"], "k": b.dataset.k,
                  "q": text[chosen["s"]:chosen["e"]], "n": "", "t": int(time.time()), "by": sync.my_name()})
    if not set_marks(v, marks):
        show_message("This browser blocked saving, so marks will not be kept.", tool.getBoundingClientRect())
        return
    window.getSelection().removeAllRanges()
    hide_tool()
    render_text()
    update_notes_tab()
    focus_note(new_id)


# =====================================================================
# Tab 2: both sides
# =====================================================================

def noise(i, j):
    x = math.sin(i * 12.9898 + j * 78.233) * 43758.5453
    return x - math.floor(x)


def scatter_squares(seed):
    """Two columns of squares that start scattered and gather at the spine."""
    out = ""
    for r in range(9):
        for side in ("A", "B"):
            k = r * 2 + (0 if side == "A" else 1)
            direction = -1 if side == "A" else 1
            x = round(direction * (60 + noise(seed, k) * 260))
            y = round((noise(seed + 7, k) - 0.5) * 260)
            d = round(noise(seed + 3, k) * 350)
            out += f'<i style="background:var(--side{side});--x:{x}px;--y:{y}px;--d:{d}ms;"></i>'
    return out


def merge_squares():
    """At the end the two colours meet in one column."""
    out = ""
    for r in range(10):
        for c in range(2):
            is_a = (r + c) % 2 == 0
            k = r * 2 + c
            x = round((-1 if is_a else 1) * (120 + noise(99, k) * 300))
            y = round((noise(55, k) - 0.7) * 300)
            d = round(noise(11, k) * 400)
            out += f'<i style="background:var(--side{"A" if is_a else "B"});--x:{x}px;--y:{y}px;--d:{d}ms;"></i>'
    return out


def side_html(s, cls):
    quote = ""
    if s.get("quote"):
        quote = f'<blockquote>&ldquo;{esc(s["quote"])}&rdquo;<span>{esc(s["who"])}, {esc(s["source"])}</span></blockquote>'
    return (f'<div class="side {cls}"><h3>{esc(s["label"])}</h3><div class="who">{esc(s["who"])}</div>'
            f'<p>{esc(s["argument"])}</p>{quote}</div>')


def reveal(entries, observer):
    for entry in entries:
        if entry.isIntersecting:
            entry.target.classList.add("in")
            observer.unobserve(entry.target)


reveal_proxy = proxy(reveal)


def render_sides():
    ci = page["ci"]
    c = CASES[ci]
    qs = c["questions"]
    spine = "".join(f'<i style="background:var(--sideA);opacity:{1 - r * 0.058:.2f}"></i>'
                    f'<i style="background:var(--sideB);opacity:{1 - r * 0.058:.2f}"></i>' for r in range(16))
    blocks = "".join(f"""<section class="qblock">
        <div class="qbox"><div class="sc">Question {i + 1} of {len(qs)}</div><p>{esc(q["question"])}</p></div>
        <div class="pair">{side_html(q["side_a"], "a")}<div class="dots" aria-hidden="true">{scatter_squares(ci * 10 + i)}</div>{side_html(q["side_b"], "b")}</div>
      </section>""" for i, q in enumerate(qs))
    el("p-sides").innerHTML = f"""<div class="bs">
      <div class="bs-head"><div class="l"></div>
        <div class="spine" aria-hidden="true">{spine}</div><h2 class="disp">Both sides</h2></div>
      {blocks}
      <section class="dl qblock"><div class="merge" aria-hidden="true">{merge_squares()}</div>
        <div class="box"><h3>A dialectical view</h3><p>{esc(c["dialectic"])}</p></div>
      </section>
    </div>"""
    sections = el("p-sides").querySelectorAll(".qblock")
    if REDUCE:
        for s in sections:
            s.classList.add("in")
        return
    observer = window.IntersectionObserver.new(reveal_proxy, to_js({"threshold": 0.3}))
    for s in sections:
        observer.observe(s)


# =====================================================================
# Tab 3: all notes for this case
# =====================================================================

def all_marks():
    out = []
    for v in ("retold", "own"):
        for m in get_marks(v):
            m["v"] = v
            out.append(m)
    return out


def render_notes():
    ci = page["ci"]
    marks = all_marks()
    saved = load(key_notes(ci), {})
    groups = ""
    for k, name in TYPES:
        hs = sorted([m for m in marks if m["k"] == k], key=lambda m: (m["p"], m["s"]))
        if not hs:
            continue
        groups += f'<h3><i style="background:{COLOUR[k]}"></i>{name}s ({len(hs)})</h3>'
        for m in hs:
            note = f'<p>{esc(m["n"])}</p>' if m.get("n", "").strip() else '<p style="color:var(--soft)">No note yet.</p>'
            where = "<span>From the official text</span>" if m["v"] == "own" else ""
            if m.get("p", 0) < 0:
                where += "<span>These words are no longer in the text</span>"
            groups += (f'<div class="nitem" style="--c:{COLOUR[k]}"><q>{esc(m["q"])}</q>{note}'
                       f'<div class="act"><button data-show="{esc(m["id"])}" data-v="{m["v"]}">Show in the text</button>{where}</div></div>')
    if not groups:
        groups = '<p class="empty-m" style="margin-top:24px">Nothing marked yet.</p>'
    rows = sync.base()
    fields = "".join(f'<div class="field"><label for="f-{k}">{name}</label>'
                     f'<small class="who">{esc(sync.who(key_notes(ci) + "#" + k, rows))}</small>'
                     f'<textarea id="f-{k}" data-k="{k}">{esc(saved.get(k, ""))}</textarea></div>' for k, name in NOTE_FIELDS)
    el("p-notes").innerHTML = f"""<div class="notes">
      <h2 class="disp">Notes</h2>
      {groups}
      <h3>Your team's thinking</h3>
      {fields}
      <div class="nfoot"><span id="nStat"></span><button class="btn" id="copyAll">Copy all notes</button></div>
    </div>"""
    el("copyAll").addEventListener("click", on_copy_all)


notes_timer = {"id": None, "typed": set()}


def flush_notes(*_):
    # Save only the fields typed in, so a field a teammate changed meanwhile is not put back.
    values = load(key_notes(page["ci"]), {})
    for k in notes_timer["typed"]:
        if el(f"f-{k}") is not None:
            values[k] = el(f"f-{k}").value
    notes_timer["typed"].clear()
    ok = save(key_notes(page["ci"]), values)
    where = "Saved for your team." if sync.team() else "Saved in this browser."
    el("nStat").textContent = where if ok else "This browser blocked saving. Copy your notes before you leave."
    update_notes_tab()


flush_notes_proxy = proxy(flush_notes)


def on_notes_input(event):
    ta = event.target.closest("textarea[data-k]")
    if ta is None:
        return
    notes_timer["typed"].add(ta.dataset.k)
    if notes_timer["id"] is not None:
        window.clearTimeout(notes_timer["id"])
    notes_timer["id"] = window.setTimeout(flush_notes_proxy, 350)


def on_notes_click(event):
    b = event.target.closest("[data-show]")
    if b is None:
        return
    save(key_version(page["ci"]), b.dataset.v)
    page["pending_focus"] = b.dataset.show
    window.location.hash = f"c{pad(page['ci'] + 1)}"


def notes_as_text():
    ci = page["ci"]
    marks = all_marks()
    txt = f"Case {ci + 1}: {CASES[ci]['title']}\n"
    for k, name in TYPES:
        hs = [m for m in marks if m["k"] == k]
        if hs:
            txt += f"\n{name}s\n"
            for m in hs:
                txt += f'- "{m["q"]}"' + (f"\n  {m['n']}" if m.get("n") else "") + "\n"
    for k, name in NOTE_FIELDS:
        txt += f"\n{name}\n{el('f-' + k).value or '(empty)'}\n"
    return txt


def copied(*_):
    el("nStat").textContent = "Copied to the clipboard."


def not_copied(*_):
    el("nStat").textContent = "Copy was blocked. Select the text and copy it by hand."


copied_proxy, not_copied_proxy = proxy(copied), proxy(not_copied)


def on_copy_all(event):
    try:
        window.navigator.clipboard.writeText(notes_as_text()).then(copied_proxy, not_copied_proxy)
    except Exception:
        not_copied()


# =====================================================================
# A teammate changed something
# =====================================================================

def editing():
    """True while someone is typing, selecting words or pasting text: do not redraw under them."""
    a = document.activeElement
    if a is not None and a.matches("#p-text textarea, #p-notes textarea"):
        return True
    paste = el("paste")
    return not tool.hidden or (paste is not None and not paste.hidden)


def on_team_change(*_):
    """Redraw the open section with the team's changes, keeping the reader where they are."""
    page["wait"] = None
    if editing():
        page["wait"] = window.setTimeout(on_team_change_proxy, 1500)    # try again in a moment
        return
    y = window.scrollY
    if page["tab"] == "text":
        render_text()
    elif page["tab"] == "notes":
        render_notes()
    update_notes_tab()
    window.scrollTo(0, y)


on_team_change_proxy = proxy(on_team_change)


def team_changed():
    if page["wait"] is None:
        on_team_change()


# ---------- wire everything up once ----------
for name, fn in (("mouseup", on_mouseup), ("keyup", on_keyup), ("touchend", on_touchend)):
    document.addEventListener(name, proxy(fn))
document.addEventListener("scroll", proxy(on_scroll), to_js({"passive": True}))
tool.addEventListener("mousedown", proxy(on_tool_mousedown))
tool.addEventListener("click", proxy(on_tool_click))
el("p-notes").addEventListener("input", proxy(on_notes_input))
el("p-notes").addEventListener("click", proxy(on_notes_click))
window.addEventListener("resize", proxy(lambda *_: layout_margin() if page["tab"] == "text" else None))
window.addEventListener("hashchange", proxy(render))
el("dial").addEventListener("wheel", proxy(on_dial_wheel), to_js({"passive": False}))
el("dial").addEventListener("keydown", proxy(on_dial_key))
window.addEventListener("resize", proxy(center_track))

# The handlers that render_text attaches again on each render must be proxies too.
on_paste_open = proxy(on_paste_open)
on_paste_cancel = proxy(on_paste_cancel)
on_paste_save = proxy(on_paste_save)
on_use_retold = proxy(on_use_retold)
on_mark_click = proxy(on_mark_click)
on_mark_key = proxy(on_mark_key)
on_margin_input = proxy(on_margin_input)
on_margin_click = proxy(on_margin_click)

import_proxies = setup_import(render)
render()
document.body.classList.add("ready")

# Then bring in the team's changes.
await sync.start(team_changed)
