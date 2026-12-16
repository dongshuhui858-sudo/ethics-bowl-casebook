"""Case page with three sections, switched from the dial at the bottom of the page.

Case text:  read the case, select words, mark them (key fact, tension, question), write margin notes,
            or ask the AI helper to define them and save the definition as a key term.
Both sides: every side of the case on one timeline, in the order of its thinker's time: side A
            above a blue bar, side B below an orange one; or the case's thinkers grouped by school. Then
            the dialectical view. A thinker's name opens their card, where the AI helper can say how two
            thinkers relate. Select words in a side and ask the AI helper for other ways to put them;
            choose one and it replaces the words for the whole team.
Notes:      everything you marked, your team's position, the logic chain behind it, and a stress test
            in which the AI helper looks for the weak links.
"""
import asyncio
import math
import re
import time
import random
from datetime import datetime, timezone

from pyscript import document, window
from pyscript.ffi import create_proxy, to_js

import ai
import sync
import settings
import thinkers
from data import CASES
from common import (real, pad, esc, cover_html, load, save, add_tilt, key_highlights, key_own_text,
                    key_version, key_notes, key_official, key_chain, key_sides, key_stress)
from importer import setup_import

TYPES = [("fact", "Key fact"), ("tension", "Tension"), ("question", "Question")]   # marks you choose
ALL_TYPES = TYPES + [("term", "Key term")]                                          # plus saved definitions
TYPE_NAME = dict(ALL_TYPES)
COLOUR = {"fact": "var(--fact)", "tension": "var(--tension)", "question": "var(--question)", "term": "var(--term)"}
NOTE_FIELDS = [("stand", "Where our team lands"), ("against", "The strongest point against us"),
               ("judges", "Questions we expect from the judges")]
REDUCE = window.matchMedia("(prefers-reduced-motion: reduce)").matches

page = {"ci": 0, "tab": "text", "last_case": -1, "pending_focus": None, "selection": None, "wait": None,
        "pop": None, "flash": None, "instant": False}
proxies = []                      # keep every proxy alive for as long as the page is open


def proxy(fn):
    p = create_proxy(fn)
    proxies.append(p)
    return p


def el(id_):
    return real(document.getElementById(id_))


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


def get_chain():
    return load(key_chain(page["ci"]), [])


def count_notes():
    ci = page["ci"]
    written = [v for v in load(key_notes(ci), {}).values() if v and v.strip()]
    steps = [st for st in get_chain() if st.get("s", "").strip()]
    return len(get_marks("retold")) + len(get_marks("own")) + len(written) + len(steps)


def new_id():
    return f"{int(time.time() * 1000):x}{random.randint(0, 0xffff):04x}"


def now_iso():
    return datetime.now(timezone.utc).isoformat()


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
    close_pop()
    document.body.classList.remove("sides-fit")      # render_sides puts it back for the timeline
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
    legend = "".join(f'<span><i style="background:{COLOUR[k]}"></i>{name}</span>' for k, name in ALL_TYPES)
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
        mk = real(document.querySelector(f'#text mark[data-id="{target}"]'))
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
        mk = real(document.querySelector(f'#text mark[data-id="{card.dataset.id}"]'))
        want = (mk.getBoundingClientRect().top + window.scrollY - top0 - 10) if mk else prev
        top = max(want, prev)
        card.style.top = f"{top}px"
        prev = top + card.offsetHeight + 10
    box.style.height = f"{prev}px"


def focus_note(mark_id):
    for x in document.querySelectorAll(".mnote.focus, mark.focus"):
        x.classList.remove("focus")
    card = real(document.querySelector(f'.mnote[data-id="{mark_id}"]'))
    mk = real(document.querySelector(f'#text mark[data-id="{mark_id}"]'))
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
    v, mark_id = version(), real(ta.closest(".mnote")).dataset.id
    marks = get_marks(v)
    for m in marks:
        if m["id"] == mark_id:
            m["n"] = ta.value
    set_marks(v, marks)
    update_notes_tab()


flush_margin_proxy = proxy(flush_margin)


def on_margin_input(event):
    ta = real(event.target.closest("textarea"))
    if ta is None:
        return
    autosize(ta)
    layout_margin()
    pending["card"] = ta
    if pending["timer"] is not None:
        window.clearTimeout(pending["timer"])
    pending["timer"] = window.setTimeout(flush_margin_proxy, 300)


def on_margin_click(event):
    b = real(event.target.closest("[data-del]"))
    if b is None:
        return
    v = version()
    set_marks(v, [m for m in get_marks(v) if m["id"] != b.getAttribute("data-del")])
    render_text()
    update_notes_tab()


def on_mark_click(event):
    mk = real(event.target.closest("mark"))
    if mk:
        focus_note(mk.dataset.id)


def on_mark_key(event):
    mk = real(event.target.closest("mark"))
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
    """The paragraph a selection is in: a case paragraph, or on Both sides a side's text."""
    e = node if node.nodeType == 1 else node.parentElement
    if e is None:
        return None
    return real(e.closest("#text p[data-i]" if page["tab"] == "text" else "#p-sides p[data-f]"))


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


def overlaps_mark(sel):
    return any(m["p"] == sel["p"] and sel["s"] < m["e"] and sel["e"] > m["s"] for m in get_marks(version()))


DEFINE_BTN = '<button data-ai="define"><span class="spark" aria-hidden="true">&#10022;</span>Define</button>'
REWORK_BTN = '<button data-ai="rework"><span class="spark" aria-hidden="true">&#10022;</span>Rework&hellip;</button>'


def on_select(*_):
    if page["tab"] not in ("text", "sides"):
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
        show_message("Select inside one paragraph.", rect)
        return
    on_sides = page["tab"] == "sides"
    text = side_text(pa.dataset.f) if on_sides else paragraphs()[int(pa.dataset.i)]
    a, b = snap_to_words(text, offset_in(pa, r.startContainer, r.startOffset), offset_in(pa, r.endContainer, r.endOffset))
    if b - a < 2:
        hide_tool()
        return
    if on_sides:
        page["selection"] = {"f": pa.dataset.f, "s": a, "e": b, "q": text[a:b]}
        tool.innerHTML = DEFINE_BTN + REWORK_BTN
    else:
        page["selection"] = {"p": int(pa.dataset.i), "s": a, "e": b, "q": text[a:b]}
        # Words already marked can still be defined, but not marked twice.
        marks = "" if overlaps_mark(page["selection"]) else "".join(
            f'<button data-k="{k}"><i style="background:{COLOUR[k]}"></i>{name}</button>' for k, name in TYPES)
        tool.innerHTML = marks + ('<span class="sep" aria-hidden="true"></span>' if marks else "") + DEFINE_BTN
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
    b = real(event.target.closest("[data-k], [data-ai]"))
    chosen = page["selection"]
    if b is None or chosen is None:
        return
    task = b.getAttribute("data-ai")
    if task:
        window.getSelection().removeAllRanges()
        hide_tool()
        (open_define if task == "define" else open_rework)(chosen)
        return
    add_mark(chosen, b.dataset.k, "")


def add_mark(chosen, kind, note):
    v = version()
    marks = get_marks(v)
    text = paragraphs()[chosen["p"]]
    mid = new_id()
    marks.append({"id": mid, "p": chosen["p"], "s": chosen["s"], "e": chosen["e"], "k": kind,
                  "q": text[chosen["s"]:chosen["e"]], "n": note, "t": int(time.time()), "by": sync.my_name()})
    if not set_marks(v, marks):
        show_message("This browser blocked saving, so marks will not be kept.", tool.getBoundingClientRect())
        return
    window.getSelection().removeAllRanges()
    hide_tool()
    render_text()
    update_notes_tab()
    focus_note(mid)


# =====================================================================
# The AI helper's card: a definition, or options for reworking a side
# =====================================================================

pop = document.createElement("div")
pop.className = "aipop"
pop.id = "aipop"
pop.hidden = True
pop.setAttribute("role", "dialog")
pop.setAttribute("aria-live", "polite")
document.body.appendChild(pop)

THINKING = '<div class="thinking" aria-label="Thinking"><i></i><i></i><i></i></div>'


def show_pop(kind, title, html, **extra):
    """Open the card. Each opening gets a new token, so a late answer for an earlier card is ignored."""
    token = new_id()
    page["pop"] = {"kind": kind, "token": token, **extra}
    pop.innerHTML = (f'<div class="ph"><span class="eyebrow"><span class="spark" aria-hidden="true">&#10022;</span>'
                     f'{esc(title)}</span><button class="x" data-pop="close" aria-label="Close">&times;</button></div>{html}')
    pop.hidden = False
    return token


def pop_body(html):
    body = real(pop.querySelector(".pbody"))
    if body is not None:
        body.innerHTML = html


def still_open(token):
    return page["pop"] is not None and page["pop"]["token"] == token and not pop.hidden


def close_pop(*_):
    page["pop"] = None
    pop.hidden = True
    pop.innerHTML = ""


def error_html(message):
    return f'<p class="aierr">{esc(message)}</p>'


# --- Define ---

def open_define(sel):
    on_sides = "f" in sel
    context = side_text(sel["f"]) if on_sides else paragraphs()[sel["p"]]
    token = show_pop("define", "Define", f'<h3 class="term">{esc(sel["q"])}</h3><div class="pbody">{THINKING}</div>',
                     sel=dict(sel), ci=page["ci"], v=None if on_sides else version())
    asyncio.ensure_future(run_define(token, sel, context))


async def run_define(token, sel, context):
    result, err = await ai.ask("define", case_title=CASES[page["ci"]]["title"], term=sel["q"], context=context)
    if not still_open(token):
        return
    if err:
        pop_body(error_html(err))
        return
    meaning, here = ai.text_of(result.get("definition")), ai.text_of(result.get("in_this_case"))
    page["pop"]["note"] = meaning + (f"\n\nIn this case: {here}" if here else "")
    can_save = "p" in sel and not overlaps_mark(sel)
    pop_body(f'<p>{esc(meaning)}</p>'
             + (f'<p class="here"><b>In this case.</b> {esc(here)}</p>' if here else "")
             + ('<div class="pact"><button class="btn primary" data-pop="save-term">Save as key term</button></div>'
                if can_save else ""))


def save_term():
    p = page["pop"]
    if p is None or p.get("ci") != page["ci"] or p.get("v") != version() or page["tab"] != "text":
        close_pop()
        return
    close_pop()
    add_mark(p["sel"], "term", p.get("note", ""))


# --- Rework a side ---

def open_rework(sel):
    show_pop("rework", "Rework", f"""<blockquote>{esc(sel["q"])}</blockquote>
      <label class="rwl" for="rwWhy">What isn't right about it?</label>
      <textarea id="rwWhy" rows="2" placeholder="Optional. For example: too vague, wrong philosopher, misses the consent issue"></textarea>
      <div class="pact"><button class="btn primary" data-pop="suggest">Suggest options</button></div>
      <div class="pbody"></div>""", sel=dict(sel), ci=page["ci"])
    el("rwWhy").focus()


async def run_rework(token, sel, complaint):
    ci = page["ci"]
    c = CASES[ci]
    if sel["f"] == "dialectic":
        question, who, label, quote = c["question"], "a dialectical view that takes something from both sides", "", None
    else:
        qi = int(re.match(r"q(\d+)-", sel["f"]).group(1))
        question, label = c["questions"][qi]["question"], side_data(sel["f"])["label"]
        who, quote = side_parts(sel["f"])
    result, err = await ai.ask("alternatives", case_title=c["title"], question=question, who=who, label=label,
                               passage=side_text(sel["f"]), selected=sel["q"], complaint=complaint,
                               quote=quote["text"] if quote else "",
                               quote_source=(quote.get("source") or "") if quote else "")
    if not still_open(token):
        return
    real(pop.querySelector("[data-pop=suggest]")).disabled = False
    if err:
        pop_body(error_html(err))
        return
    options = [o for o in ai.list_of(result.get("options")) if isinstance(o, dict) and ai.text_of(o.get("text"))][:4]
    if not options:
        pop_body(error_html("The AI helper did not suggest anything. Try again."))
        return
    page["pop"]["options"] = [option_of(o) for o in options]
    side = sel["f"] != "dialectic"
    html = ""
    for i, o in enumerate(page["pop"]["options"]):
        # Laid out like a side: the thinker, the new words, the quote, then what this option does.
        top = changed = ""
        if side:
            thinker = o["who"] or who
            changed = o["who"] and not same_thinker(o["who"], who)
            top = f'<b class="owho">{esc(thinker)}</b>'
            if changed:
                whole = "The whole side is rewritten from this view." if o["passage"] else "Only your selected words change."
                changed = f'<small class="ow">Changes the thinker from {esc(who)}. {whole}</small>'
        quote = ""
        if side and o["quote"]:
            q = o["quote"]
            by = q["by"] or o["who"] or who
            quote = (f'<small class="oq">&ldquo;{esc(q["text"])}&rdquo;'
                     f'<i>{esc(by)}{", " + esc(q["source"]) if q["source"] else ""}</i></small>')
        html += (f'<button class="opt" data-pop="use" data-n="{i}">{top}<span>{esc(o["text"])}</span>{quote}'
                 f'{changed or ""}<small>{esc(o["why"])}</small></button>')
    pop_body('<p class="pick">Choose one to replace the words you selected.</p>' + html)


def option_of(o):
    """One suggested option, cleaned up: its words, why, the thinker it argues from, and a quote or None."""
    q = o.get("quote")
    quote = None
    if isinstance(q, dict) and ai.text_of(q.get("text")):
        quote = {"text": ai.text_of(q.get("text"), 600), "by": ai.text_of(q.get("by"), 120),
                 "source": ai.text_of(q.get("source"), 200), "ai": True}
    return {"text": ai.text_of(o.get("text")), "why": ai.text_of(o.get("why"), 300),
            "who": ai.text_of(o.get("who"), 120), "passage": ai.text_of(o.get("passage"), 3000), "quote": quote}


def suggest():
    p = page["pop"]
    if p is None:
        return
    real(pop.querySelector("[data-pop=suggest]")).disabled = True
    pop_body(THINKING)
    asyncio.ensure_future(run_rework(p["token"], p["sel"], el("rwWhy").value.strip()))


def use_option(n):
    p = page["pop"]
    if p is None or p.get("ci") != page["ci"]:
        close_pop()
        return
    sel, option = p["sel"], p["options"][n]
    f, choice = sel["f"], option["text"]
    text = side_text(f)
    s = sel["s"] if text[sel["s"]:sel["e"]] == sel["q"] else text.find(sel["q"])
    if s < 0:
        pop_body(error_html("Someone changed these words meanwhile. Select them again."))
        return
    edits = load(key_sides(page["ci"]), {})
    moved = False
    if f != "dialectic":
        # A new idea can mean a new thinker: then the old quote, by someone else, has to go too.
        who, _ = side_parts(f, edits)
        moved = bool(option["who"]) and not same_thinker(option["who"], who)
        back = moved and same_thinker(option["who"], side_data(f)["who"])
        if back:                                     # back to the case set's own thinker and quote
            edits.pop(f + ".who", None)
            edits.pop(f + ".quote", None)
        elif moved:
            edits[f + ".who"] = option["who"]
            edits[f + ".quote"] = {}
        _, current = side_parts(f, edits)
        if option["quote"] and not (current and same_quote(option["quote"]["text"], current["text"])):
            edits[f + ".quote"] = option["quote"]     # a new quote; the side's own one stays unmarked
    if moved and option["passage"]:
        # A new thinker: the whole side is rewritten so all of it argues from the new view.
        edits[f] = option["passage"]
        lit = (0, len(option["passage"]))
    else:
        edits[f] = text[:s] + choice + text[s + len(sel["q"]):]
        lit = (s, s + len(choice))
    save(key_sides(page["ci"]), edits)
    close_pop()
    page["flash"] = (f, *lit)                           # light up the new words once
    page["instant"] = True
    render_sides()


def on_pop_click(event):
    b = real(event.target.closest("[data-pop]"))
    if b is None:
        return
    action = b.getAttribute("data-pop")
    if action == "close":
        close_pop()
    elif action == "save-term":
        save_term()
    elif action == "suggest":
        suggest()
    elif action == "use":
        use_option(int(b.getAttribute("data-n")))
    elif action == "relate":
        relate()
    elif action == "goside":
        close_pop()
        go_side(b.getAttribute("data-f"))


def on_pop_key(event):
    if event.key == "Escape" and not pop.hidden:
        close_pop()
    elif event.key == "Enter" and real(event.target) is not None and event.target.id == "tkWhat":
        event.preventDefault()
        relate()


# =====================================================================
# Tab 2: both sides
# =====================================================================

def noise(i, j):
    x = math.sin(i * 12.9898 + j * 78.233) * 43758.5453
    return x - math.floor(x)


def merge_squares():
    """At the end the two colours meet in one column."""
    out = ""
    for r in range(4):
        for c in range(2):
            is_a = (r + c) % 2 == 0
            k = r * 2 + c
            x = round((-1 if is_a else 1) * (120 + noise(99, k) * 300))
            y = round((noise(55, k) - 0.7) * 300)
            d = round(noise(11, k) * 400)
            out += f'<i style="background:var(--side{"A" if is_a else "B"});--x:{x}px;--y:{y}px;--d:{d}ms;"></i>'
    return out


def original_side(f):
    """The text a side starts with: 'q0-a' is question 1's first side, 'dialectic' the dialectical view."""
    c = CASES[page["ci"]]
    if f == "dialectic":
        return c["dialectic"]
    qi, side = re.match(r"q(\d+)-(a|b)$", f).groups()
    return c["questions"][int(qi)]["side_a" if side == "a" else "side_b"]["argument"]


def side_data(f):
    """The case set's own side for 'q0-a' and the like; None for the dialectical view."""
    m = re.match(r"q(\d+)-(a|b)$", f)
    if not m:
        return None
    return CASES[page["ci"]]["questions"][int(m.group(1))]["side_a" if m.group(2) == "a" else "side_b"]


def side_parts(f, edits=None):
    """(who, quote) for a side as the team left it. A rework can change the thinker the side argues from
    and its quote ('q0-a.who', 'q0-a.quote'). quote is {'text', 'by', 'source', 'ai'} or None."""
    s = side_data(f)
    if s is None:
        return "", None
    edits = load(key_sides(page["ci"]), {}) if edits is None else edits
    who = str(edits.get(f + ".who") or "").strip() or s["who"]
    if f + ".quote" in edits:            # {} means the rework took the old quote away
        q = edits[f + ".quote"]
        quote = q if isinstance(q, dict) and str(q.get("text", "")).strip() else None
    elif s.get("quote"):
        quote = {"text": s["quote"], "by": s["who"], "source": s.get("source", ""), "ai": False}
    else:
        quote = None
    return who, quote


def same_quote(a, b):
    """The same quote, give or take punctuation, capitals or a few words cut from either end."""
    a, b = (re.sub(r"[^a-z]+", " ", str(x).lower()).strip() for x in (a, b))
    return bool(a) and bool(b) and (a == b or (min(len(a), len(b)) > 30 and (a in b or b in a)))


def same_thinker(a, b):
    """'Locke' and 'John Locke' are the same thinker; 'Locke' and 'Mill' are not."""
    a, b = (re.sub(r"[^a-z ]", "", str(x).lower()).strip() for x in (a, b))
    return bool(a) and bool(b) and (a == b or a in b or b in a)


def side_text(f, edits=None):
    """A side as the team last left it: reworked with the AI helper, or the original."""
    edits = load(key_sides(page["ci"]), {}) if edits is None else edits
    return edits[f] if str(edits.get(f, "")).strip() else original_side(f)


def side_para(f, edits):
    text = side_text(f, edits)
    fl = page["flash"]
    if fl and fl[0] == f and 0 <= fl[1] < fl[2] <= len(text):
        inner = f'{esc(text[:fl[1]])}<mark class="fresh">{esc(text[fl[1]:fl[2]])}</mark>{esc(text[fl[2]:])}'
    else:
        inner = esc(text)
    return f'<p data-f="{f}">{inner}</p>'


def edited_line(f, edits, rows):
    if not str(edits.get(f, "")).strip():
        return ""
    who = sync.who(f"{key_sides(page['ci'])}#{f}", rows)
    return (f'<div class="edited"><span>Reworked by your team{". " + esc(who) if who else ""}</span>'
            f'<button data-restore="{f}">Restore original</button></div>')


def quote_html(quote, who):
    if not quote:
        return ""
    by, src = quote.get("by") or who, quote.get("source") or ""
    check = ('<em class="aiq">Suggested by the AI helper. Check the exact words and the source before '
             'you quote it in a round.</em>' if quote.get("ai") else "")
    return (f'<blockquote>&ldquo;{esc(quote["text"])}&rdquo;<span>{esc(by)}{", " + esc(src) if src else ""}</span>'
            f'{check}</blockquote>')


def who_html(who):
    """The side's thinker. A thinker the Casebook knows opens their card."""
    t = thinkers.find(who)
    if t is None:
        return f'<div class="who">{esc(who)}</div>'
    return (f'<button class="who" data-thinker="{t["key"]}">{esc(who)}'
            f'<span aria-hidden="true"> &rsaquo;</span></button>')


def side_html(s, cls, f, edits, rows):
    who, quote = side_parts(f, edits)
    return (f'<div class="side {cls}"><h3>{esc(s["label"])}</h3>{who_html(who)}'
            f'{side_para(f, edits)}{edited_line(f, edits, rows)}{quote_html(quote, who)}</div>')


# ---------- the sides on a timeline: side A above the bar, side B below, in the order of their thinkers' time ----------

def case_thinkers(edits):
    """The thinkers on this case's sides, as the team left them (a rework can change a side's thinker).
    [{'t': thinker or None, 'who': name, 'key': id, 'at': [(question index, 'a' or 'b', label)]}]"""
    found = {}
    for qi, q in enumerate(CASES[page["ci"]]["questions"]):
        for side in ("a", "b"):
            who, _ = side_parts(f"q{qi}-{side}", edits)
            t = thinkers.find(who)
            key = t["key"] if t else "?" + re.sub(r"[^a-z]+", "-", who.lower()).strip("-")
            entry = found.setdefault(key, {"t": t, "who": t["short"] if t else who, "key": key, "at": []})
            entry["at"].append((qi, side, q["side_" + side]["label"]))
    return list(found.values())


def at_tags(at):
    return "".join(f'<em class="{side}">Q{qi + 1} {side.upper()}</em>' for qi, side, _ in at)


def strip_schools(entries):
    groups = {}
    for e in entries:
        groups.setdefault(e["t"]["school"] if e["t"] else "", []).append(e)
    order = [s[0] for s in thinkers.SCHOOLS] + [""]
    html = ""
    for sid in order:
        if sid not in groups:
            continue
        name = thinkers.SCHOOL[sid]["name"] if sid else "Other thinkers"
        style = f'--sc:{thinkers.colour_css(sid)}' if sid else "--sc:var(--soft)"
        people = "".join(f'<button class="tchip" data-thinker="{esc(e["key"])}">{esc(e["who"])}'
                         f'<span class="tags">{at_tags(e["at"])}</span></button>' for e in groups[sid])
        html += f'<div class="tsch" style="{style}"><span class="tsn">{esc(name)}</span><div>{people}</div></div>'
    return f'<div class="tschools">{html}</div>'


def side_slots(edits):
    """Every side of the case in the order of its thinker's time, and the column where its card starts.
    A card is two columns wide. Two cards on the same row start at least two columns apart, so they do not
    overlap; each next card starts at least one column further on, so the marks on the bar keep the order
    of time. Returns (sides, number of columns); a side is {f, qi, side, label, who, t, col}."""
    items = []
    for qi, q in enumerate(CASES[page["ci"]]["questions"]):
        for side in ("a", "b"):
            f = f"q{qi}-{side}"
            who, _ = side_parts(f, edits)
            items.append({"f": f, "qi": qi, "side": side, "label": q["side_" + side]["label"], "who": who,
                          "t": thinkers.find(who)})
    items.sort(key=lambda s: (s["t"] is None, s["t"]["year"] if s["t"] else 0, s["qi"], s["side"]))
    last, last_on = -1, {"a": -2, "b": -2}
    for s in items:
        s["col"] = max(last + 1, last_on[s["side"]] + 2)
        last = last_on[s["side"]] = s["col"]
    return items, last + 2


def side_card(s, edits, rows):
    f, t = s["f"], s["t"]
    _, quote = side_parts(f, edits)
    year = f'<span class="yr">{thinkers.year_label(t["year"])}</span>' if t else ""
    hl = page.get("hlq")
    dim = " dim" if hl is not None and hl != s["qi"] else ""
    return (f'<article class="side tcard {s["side"]}{dim}" data-side="{f}" style="grid-column:{s["col"] + 1} / span 2">'
            f'<div class="tch"><button class="qt" data-hlq="{s["qi"]}" aria-label="Question {s["qi"] + 1}">'
            f'Q{s["qi"] + 1}</button><h3>{esc(s["label"])}</h3></div>'
            f'<div class="twho">{who_html(s["who"])}{year}</div>'
            f'{side_para(f, edits)}{edited_line(f, edits, rows)}{card_quote(quote, s["who"])}</article>')


def card_quote(quote, who):
    """A side's quote on the timeline: two lines and its source, the whole quote once clicked."""
    if not quote:
        return ""
    by, src = quote.get("by") or who, quote.get("source") or ""
    check = ('<em class="aiq">Suggested by the AI helper. Check the exact words and the source before '
             'you quote it in a round.</em>' if quote.get("ai") else "")
    return (f'<blockquote class="cq" title="Show the whole quote"><span class="qtx">&ldquo;{esc(quote["text"])}&rdquo;</span>'
            f'<span class="src">{esc(by)}{", " + esc(src) if src else ""}</span>{check}</blockquote>')


def dialectic_card(edits, rows, cols):
    """The dialectical view, where the bar ends and the two colours meet."""
    return (f'<article class="tdl" id="tdl" style="grid-column:{cols + 1}"><span class="sc">Where both sides meet</span>'
            f'<h3>A dialectical view</h3>{side_para("dialectic", edits)}{edited_line("dialectic", edits, rows)}</article>')


def bar_html(cols, items, seed):
    """The bar the sides hang from: a row of side A's colour over a row of side B's. Its squares start
    scattered, A's above and B's below, and gather into the bar from left to right."""
    n = cols * 7

    def row(side, sign):
        out = ""
        for k in range(n):
            x = round((noise(seed + sign, k) - 0.5) * 160)
            y = round(sign * (24 + noise(seed + 7 + sign, k) * 120))
            d = round(k / n * 600 + noise(seed + 3, k + sign) * 250)
            out += f'<i style="--x:{x}px;--y:{y}px;--d:{d}ms"></i>'
        return f'<div class="trow {side}">{out}</div>'

    marks = "".join(f'<b class="mk {s["side"]}" style="grid-column:{s["col"] + 1} / span 2"></b>' for s in items)
    return (f'<div class="tbar" aria-hidden="true" style="grid-column:1 / {cols + 1}">{row("a", -1)}{row("b", 1)}</div>'
            f'{marks}')


def question_key():
    hl = page.get("hlq")
    return '<div class="qkey">' + "".join(
        f'<button class="qk{" on" if hl == i else ""}" data-hlq="{i}" aria-pressed="{"true" if hl == i else "false"}" '
        f'title="{esc(q["question"])}">'
        f'<b>Q{i + 1}</b><span>{esc(q["question"])}</span></button>'
        for i, q in enumerate(CASES[page["ci"]]["questions"])) + (
        '<button class="qk syn" data-go="tdl"><b aria-hidden="true">&#10022;</b><span>A dialectical view</span></button></div>')


def render_sides():
    ci = page["ci"]
    if page.get("sides_case") != ci:                   # a new case: no question picked out, timeline at the start
        page["sides_case"], page["hlq"] = ci, None
        keep_x = 0
    else:
        old = real(el("p-sides").querySelector(".tl-scroll"))
        keep_x = old.scrollLeft if old is not None else 0
    edits, rows = load(key_sides(ci), {}), sync.base()
    mode = page.get("strip", "time")
    if mode == "time":
        items, cols = side_slots(edits)
        body = (f'{question_key()}<div class="tl-scroll"><div class="tl2" style="--cols:{cols}">'
                f'{"".join(side_card(s, edits, rows) for s in items)}{bar_html(cols, items, ci * 10)}'
                f'{dialectic_card(edits, rows, cols)}</div></div>'
                f'<p class="tl-hint">Select any words in a side to define them, or to ask for other ways to put them. '
                f'Click a quote to read all of it.</p>')
        below = ""
        heading = (f'<h2 class="disp bs-h"><small>Case {ci + 1}</small><span class="nm">{esc(CASES[ci]["title"])}</span>'
                   f'<span class="bsn">Both sides</span></h2>')      # the case's name: its header is hidden here
        legend = ('<span class="bs-legend"><i class="a"></i>Side A<span class="wide">above</span>'
                  '<i class="b"></i>Side B<span class="wide">below</span></span>'
                  '<span class="tl-move"><button data-tl="-1" aria-label="Earlier">&lsaquo;</button>'
                  '<button data-tl="1" aria-label="Later">&rsaquo;</button></span>')
    else:
        body = f'<div class="tstrip">{strip_schools(case_thinkers(edits))}</div>'
        legend = '<span class="bs-legend">The thinkers this case argues from, by school</span>'
        heading = '<h2 class="disp">Both sides</h2>'
        below = f"""<section class="dl qblock"><div class="merge" aria-hidden="true">{merge_squares()}</div>
        <div class="box"><h3>A dialectical view</h3>{side_para("dialectic", edits)}{edited_line("dialectic", edits, rows)}</div>
      </section>"""
    el("p-sides").innerHTML = f"""<div class="bs">
      <div class="bs-tools">{heading}<div class="seg" role="group" aria-label="Show the sides">
          <button data-strip="time" aria-pressed="{"true" if mode == "time" else "false"}">Timeline</button>
          <button data-strip="school" aria-pressed="{"true" if mode == "school" else "false"}">Schools</button></div>
        {legend}<a class="tall" href="thinkers.html">All thinkers &rsaquo;</a></div>
      <section class="qblock tview">{body}</section>
      {below}
    </div>"""
    page["flash"] = None
    # The timeline fills the screen between the header and the dial, so the page itself does not scroll;
    # on a phone (the CSS checks the width) it is one column that scrolls as usual.
    document.body.classList.toggle("sides-fit", mode == "time")
    scroller = real(el("p-sides").querySelector(".tl-scroll"))
    if scroller is not None and keep_x:
        scroller.scrollLeft = keep_x
    sections = el("p-sides").querySelectorAll(".qblock")
    if REDUCE or page["instant"]:
        page["instant"] = False
        for s in sections:
            s.classList.add("in")
            s.classList.add("still")           # a redraw in place: no entrance
        return
    window.setTimeout(reveal_proxy, 30)


def reveal(*_):
    for s in el("p-sides").querySelectorAll(".qblock"):
        s.classList.add("in")


reveal_proxy = proxy(reveal)


def show_lit():
    """With one question picked out, bring its first side into view if the timeline has moved past it."""
    sc = real(el("p-sides").querySelector(".tl-scroll"))
    card = real(el("p-sides").querySelector(".tcard:not(.dim)"))
    if sc is None or card is None or page.get("hlq") is None:
        return
    gap = card.getBoundingClientRect().left - sc.getBoundingClientRect().left - 24
    if gap < 0 or gap > sc.clientWidth * 0.5:
        sc.scrollBy(to_js({"left": gap, "behavior": "auto" if REDUCE else "smooth"}))


def go_side(f):
    """Show one side's card on the timeline and light it up."""
    page["strip"] = "time"
    page["hlq"] = None
    page["instant"] = True
    hide_tool()
    render_sides()
    card = real(el("p-sides").querySelector(f'.tcard[data-side="{f}"]'))
    if card is not None:
        card.scrollIntoView(to_js({"block": "center", "inline": "center", "behavior": "auto" if REDUCE else "smooth"}))
        card.classList.add("flash")


# ---------- a thinker's card, and asking the AI helper how two thinkers relate ----------

def entry_for(key):
    edits = load(key_sides(page["ci"]), {})
    for e in case_thinkers(edits):
        if e["key"] == key:
            return e
    t = next((t for t in thinkers.THINKERS if t["key"] == key), None)
    return {"t": t, "who": t["short"], "key": key, "at": []} if t else None


def case_quotes_of(e):
    """The quotes this case's sides use for this thinker, as the team left them."""
    out = []
    edits = load(key_sides(page["ci"]), {})
    for qi, side, _ in e["at"]:
        _, quote = side_parts(f"q{qi}-{side}", edits)
        if quote and not any(same_quote(quote["text"], o["text"]) for o in out):
            out.append(quote)
    return out


def open_thinker(key, qi=None):
    """A thinker's card. qi is the question of the side it was opened from, if any: the AI helper's
    answer is about that question."""
    e = entry_for(key)
    if e is None:
        return
    t = e["t"]
    qs = CASES[page["ci"]]["questions"]
    at = "".join(f'<button class="tat {side}" data-pop="goside" data-f="q{q_i}-{side}"><b>Question {q_i + 1}, side {side.upper()}</b>'
                 f'<span>{esc(label)}</span></button>' for q_i, side, label in e["at"])
    quotes = case_quotes_of(e)
    if t:
        quotes += [dict(q, by=t["short"]) for q in thinkers.all_quotes(t)
                   if not any(same_quote(q["text"], o["text"]) for o in quotes)][:max(0, 2 - len(quotes))]
    quote_block = "".join(quote_html(q, e["who"]) for q in quotes)
    if t:
        school = thinkers.SCHOOL[t["school"]]
        head = (f'<div class="tkschool" style="--sc:{thinkers.colour_css(t["school"])}"><i></i>{esc(school["name"])}</div>'
                f'<h3 class="term">{esc(t["name"])}</h3>'
                f'<div class="tkmeta">{thinkers.years(t)}. Key work: <i>{esc(t["work"])}</i> ({thinkers.year_label(t["year"])})</div>'
                f'<p>{esc(t["idea"])}</p><p class="here"><b>Useful for.</b> {esc(t["use"])} '
                f'<a class="tkmore" href="thinkers.html#{t["key"]}">More on {esc(t["short"])} &rsaquo;</a></p>')
        others = [(ci, qi, side, label) for ci, qi, side, label in thinkers.mentions(t) if ci != page["ci"]]
        seen, links = set(), ""
        for ci, qi, side, label in others:
            if ci in seen:
                continue
            seen.add(ci)
            links += f'<a href="case.html#c{pad(ci + 1)}-sides">{esc(CASES[ci]["title"])}</a>'
        also = f'<div class="tksec">Also in</div><div class="tkalso">{links}</div>' if links else ""
    else:
        head = (f'<h3 class="term">{esc(e["who"])}</h3>'
                f'<p class="here">Your team chose this thinker in a rework. The Casebook has no card for them yet.</p>')
        also = ""
    mine = [x for x in case_thinkers(load(key_sides(page["ci"]), {})) if x["key"] != key]
    rest = [x for x in thinkers.in_order() if x["key"] != key and all(m["key"] != x["key"] for m in mine)]
    opts = ""
    if mine:
        opts += '<optgroup label="In this case">' + "".join(
            f'<option value="{esc(m["key"])}">{esc(m["who"])}</option>' for m in mine) + "</optgroup>"
    opts += '<optgroup label="All thinkers">' + "".join(
        f'<option value="{x["key"]}">{esc(x["short"])}</option>' for x in rest) + "</optgroup>"
    on_screen = qi if qi is not None else (e["at"][0][0] if e["at"] else 0)
    ask = (f'<div class="tksec"><span class="spark" aria-hidden="true">&#10022;</span>Ask the AI helper</div>'
           f'<div class="tkask"><label for="tkWith">How does {esc(e["who"])} relate to</label>'
           f'<select id="tkWith">{opts}</select>'
           f'<input id="tkWhat" type="text" maxlength="300" placeholder="Anything in particular? (optional)">'
           f'<button class="btn primary" data-pop="relate">Ask</button></div>'
           f'<p class="tknote">On Question {on_screen + 1} of this case.</p><div class="pbody"></div>')
    in_case = (f'<div class="tksec">In this case</div><div class="tkat">{at}</div>' if at else "")
    show_pop("thinker", "Thinker", f'<div class="tk">{head}{in_case}{quote_block}{also}{ask}</div>',
             key=key, ci=page["ci"], qi=on_screen)


def thinker_brief(e, qi):
    """What the AI helper is told about one thinker: who they are and, if they are on a side, that side."""
    t = e["t"]
    brief = {"name": t["name"] if t else e["who"], "idea": t["idea"] if t else "", "side": ""}
    for q_i, side, label in e.get("at", []):
        if q_i == qi:
            brief["side"] = f'{label}: {side_text(f"q{qi}-{side}")}'
            break
    return brief


def relate():
    p = page["pop"]
    if p is None or p.get("ci") != page["ci"]:
        close_pop()
        return
    a, b = entry_for(p["key"]), entry_for(el("tkWith").value)
    if a is None or b is None:
        return
    real(pop.querySelector("[data-pop=relate]")).disabled = True
    pop_body(THINKING)
    asyncio.ensure_future(run_relate(p["token"], a, b, p["qi"], el("tkWhat").value.strip()))


async def run_relate(token, a, b, qi, what):
    c = CASES[page["ci"]]
    question = c["questions"][qi]["question"] if qi < len(c["questions"]) else c["question"]
    result, err = await ai.ask("relate", case_title=c["title"], question=question,
                               a=thinker_brief(a, qi), b=thinker_brief(b, qi), ask=what)
    if not still_open(token):
        return
    real(pop.querySelector("[data-pop=relate]")).disabled = False
    if err:
        pop_body(error_html(err))
        return
    pop_body(relate_html(result, a["who"], b["who"], what))


def relate_html(result, a, b, what):
    parts = [("How they connect", result.get("connection")), ("Where they agree", result.get("agree")),
             ("Where they split", result.get("disagree")), ("On this question", result.get("in_this_case")),
             (f"How {a} might answer {b}", result.get("reply")),
             ("Your question", result.get("answer") if what else None)]
    html = "".join(f'<p class="rel"><b>{esc(h)}.</b> {esc(ai.text_of(v))}</p>' for h, v in parts if ai.text_of(v))
    return html or error_html("The AI helper did not answer. Try again.")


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
    for k, name in ALL_TYPES:
        hs = sorted([m for m in marks if m["k"] == k], key=lambda m: (m["p"], m["s"]))
        if not hs:
            continue
        groups += f'<h3><i style="background:{COLOUR[k]}"></i>{name}s <span class="count">{len(hs)}</span></h3>'
        for m in hs:
            note = f'<p>{esc(m["n"])}</p>' if m.get("n", "").strip() else '<p class="soft">No note yet.</p>'
            where = "<span>From the official text</span>" if m["v"] == "own" else ""
            if m.get("p", 0) < 0:
                where += "<span>These words are no longer in the text</span>"
            groups += (f'<div class="nitem" style="--c:{COLOUR[k]}"><q>{esc(m["q"])}</q>{note}'
                       f'<div class="act"><button data-show="{esc(m["id"])}" data-v="{m["v"]}">Show in the text</button>{where}</div></div>')
    if not groups:
        groups = '<p class="empty-m">Nothing marked yet. Select words in the case text to mark them.</p>'
    rows = sync.base()

    def field(k, label, hint):
        return (f'<div class="field"><label for="f-{k}">{label}</label><p class="hint">{hint}</p>'
                f'<small class="who">{esc(sync.who(key_notes(ci) + "#" + k, rows))}</small>'
                f'<textarea id="f-{k}" data-k="{k}">{esc(saved.get(k, ""))}</textarea></div>')

    el("p-notes").innerHTML = f"""<div class="notes">
      <h2 class="disp">Notes</h2>
      <section class="ncard">{groups}</section>
      <h2 class="disp sub">Your team's argument</h2>
      <section class="ncard">
        {field("stand", "Where our team lands", "Your answer to the case, in one or two sentences.")}
        {chain_html(saved.get("stand", ""))}
        {field("against", "The strongest point against us", "The best objection you have to answer.")}
        {field("judges", "Questions we expect from the judges", "")}
      </section>
      <section class="ncard stress" id="stress">{stress_html()}</section>
      <div class="nfoot"><span id="nStat"></span><button class="btn" id="copyAll">Copy all notes</button></div>
    </div>"""
    for ta in el("p-notes").querySelectorAll("#chainList textarea"):
        autosize_step(ta)


# ---------- the logic chain: the steps from the facts to where the team lands ----------

def chain_html(stand):
    steps = get_chain()
    items = "".join(
        f'<li data-id="{esc(st["id"])}"><span class="n">{i + 1}</span>'
        f'<textarea data-step="{esc(st["id"])}" rows="1" aria-label="Step {i + 1}" '
        f'placeholder="A fact, a principle, or what follows from the steps before">{esc(st.get("s", ""))}</textarea>'
        f'<span class="sact"><button data-move="-1" data-id="{esc(st["id"])}" aria-label="Move step {i + 1} up">&uarr;</button>'
        f'<button data-move="1" data-id="{esc(st["id"])}" aria-label="Move step {i + 1} down">&darr;</button>'
        f'<button data-rm="{esc(st["id"])}" aria-label="Remove step {i + 1}">&times;</button></span></li>'
        for i, st in enumerate(steps))
    end = esc(stand.strip()) if stand.strip() else '<span class="soft">Where our team lands</span>'
    return f"""<div class="chain">
      <label>The logic chain</label>
      <p class="hint">How you get from the facts of the case to where you land, one step at a time.
        Each step should follow from the ones before it. This is what the judges will test.</p>
      <ol id="chainList">{items}</ol>
      <button class="addstep" id="addStep">+ Add a step</button>
      <div class="therefore"><span class="tf" aria-label="Therefore">&there4;</span><span id="chainEnd">{end}</span></div>
    </div>"""


def autosize_step(ta):
    ta.style.height = "auto"
    ta.style.height = f"{ta.scrollHeight + 2}px"


chain_timer = {"id": None, "typed": set()}


def flush_chain(*_):
    # Save only the steps typed in, so steps a teammate changed meanwhile are not put back.
    chain_timer["id"] = None
    steps = get_chain()
    for st in steps:
        if st["id"] in chain_timer["typed"]:
            ta = real(document.querySelector(f'#chainList textarea[data-step="{st["id"]}"]'))
            if ta is not None:
                st["s"] = ta.value
    chain_timer["typed"].clear()
    save(key_chain(page["ci"]), steps)
    el("nStat").textContent = "Saved for your team." if sync.team() else "Saved in this browser."
    update_notes_tab()


flush_chain_proxy = proxy(flush_chain)


def flush_typing():
    """Save anything still waiting to be saved, before the notes are read or redrawn."""
    if chain_timer["id"] is not None:
        window.clearTimeout(chain_timer["id"])
        flush_chain()
    if notes_timer["id"] is not None:
        window.clearTimeout(notes_timer["id"])
        flush_notes()


def redraw_notes(focus_step=None):
    y = window.scrollY
    render_notes()
    update_notes_tab()
    window.scrollTo(0, y)
    if focus_step:
        ta = real(document.querySelector(f'#chainList textarea[data-step="{focus_step}"]'))
        if ta is not None:
            ta.focus()


def add_step():
    flush_typing()
    steps = get_chain()
    sid = new_id()
    steps.append({"id": sid, "o": max([st.get("o", 0) for st in steps], default=0) + 1, "s": "", "by": sync.my_name()})
    save(key_chain(page["ci"]), steps)
    redraw_notes(focus_step=sid)


def move_step(sid, step):
    flush_typing()
    steps = get_chain()
    i = next((n for n, st in enumerate(steps) if st["id"] == sid), None)
    j = None if i is None else i + step
    if j is None or not 0 <= j < len(steps):
        return
    # Renumber in the new order, so the order is clear even if two steps had the same number.
    steps[i], steps[j] = steps[j], steps[i]
    for n, st in enumerate(steps):
        st["o"] = n + 1
    save(key_chain(page["ci"]), steps)
    redraw_notes()


def remove_step(sid):
    flush_typing()
    steps = get_chain()
    gone = next((st for st in steps if st["id"] == sid), None)
    if gone and gone.get("s", "").strip() and not window.confirm("Remove this step of the logic chain?"):
        return
    save(key_chain(page["ci"]), [st for st in steps if st["id"] != sid])
    redraw_notes()


# ---------- the stress test ----------

def stress_html():
    saved = load(key_stress(page["ci"]), None)
    return ('<div class="stress-top"><div><h3>Stress test</h3>'
            '<p class="hint">The AI helper plays a sharp opposing team. It checks each step of your logic chain, '
            'finds the weak links and asks what the judges might ask.</p></div>'
            '<button class="btn primary" id="stressBtn"><span class="spark" aria-hidden="true">&#10022;</span>'
            'Stress-test our argument</button></div>'
            f'<div id="stressOut">{stress_result_html(saved) if isinstance(saved, dict) else ""}</div>')


def stress_result_html(saved):
    r = saved.get("result") if isinstance(saved.get("result"), dict) else {}
    out = f'<p class="verdict">{esc(ai.text_of(r.get("verdict")))}</p>' if r.get("verdict") else ""
    weak = [w for w in ai.list_of(r.get("weak_links")) if isinstance(w, dict)]
    if weak:
        out += "<h4>Weak links</h4><ol class=\"weak\">" + "".join(
            f'<li><span class="step">{"Step " + esc(ai.text_of(w.get("step"))) if str(w.get("step", "0")) not in ("0", "") else "Overall"}</span>'
            f'<p>{esc(ai.text_of(w.get("problem")))}</p>'
            + (f'<p class="fix"><b>Fix.</b> {esc(ai.text_of(w.get("fix")))}</p>' if w.get("fix") else "") + "</li>"
            for w in weak) + "</ol>"
    objections = [o for o in ai.list_of(r.get("objections")) if isinstance(o, dict)]
    if objections:
        out += "<h4>Objections</h4><ul class=\"obj\">" + "".join(
            f'<li><p>{esc(ai.text_of(o.get("objection")))}'
            + (f' <span class="view">{esc(ai.text_of(o.get("view"), 120))}</span>' if o.get("view") else "") + "</p>"
            + (f'<p class="fix"><b>How to answer.</b> {esc(ai.text_of(o.get("answer")))}</p>' if o.get("answer") else "")
            + "</li>" for o in objections) + "</ul>"
    questions = [ai.text_of(q) for q in ai.list_of(r.get("judge_questions")) if ai.text_of(q)]
    if questions:
        out += "<h4>Questions a judge may ask</h4><ul class=\"jq\">" + "".join(f"<li>{esc(q)}</li>" for q in questions) + "</ul>"
    by = saved.get("by") or "someone"
    when = sync.ago(saved.get("at", ""))
    return out + f'<p class="who">Tested by {esc("you" if by == sync.my_name() else by)}{", " + when if when else ""}. Change your chain and test it again.</p>'


stress_state = {"busy": False}


async def run_stress():
    flush_typing()
    ci = page["ci"]
    saved = load(key_notes(ci), {})
    chain = [st["s"].strip() for st in get_chain() if st.get("s", "").strip()]
    if not saved.get("stand", "").strip() and not chain:
        el("stressOut").innerHTML = error_html("Write where your team lands and a few steps of the logic chain first.")
        return
    stress_state["busy"] = True
    el("stressBtn").disabled = True
    el("stressOut").innerHTML = THINKING + '<p class="soft">Testing your argument. This takes a few seconds.</p>'
    result, err = await ai.ask("stress", case_title=CASES[ci]["title"], case_text="\n\n".join(paragraphs()),
                               position=saved.get("stand", ""), chain=chain, against=saved.get("against", ""))
    stress_state["busy"] = False
    if not err:
        save(key_stress(ci), {"result": result, "by": sync.my_name(), "at": now_iso()})
    if page["ci"] != ci or page["tab"] != "notes" or el("stressOut") is None:
        return
    el("stressBtn").disabled = False
    el("stressOut").innerHTML = error_html(err) if err else stress_result_html(load(key_stress(ci), {}))


notes_timer = {"id": None, "typed": set()}


def flush_notes(*_):
    # Save only the fields typed in, so a field a teammate changed meanwhile is not put back.
    notes_timer["id"] = None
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
    step = real(event.target.closest("textarea[data-step]"))
    if step is not None:
        autosize_step(step)
        chain_timer["typed"].add(step.dataset.step)
        if chain_timer["id"] is not None:
            window.clearTimeout(chain_timer["id"])
        chain_timer["id"] = window.setTimeout(flush_chain_proxy, 350)
        return
    ta = real(event.target.closest("textarea[data-k]"))
    if ta is None:
        return
    if ta.dataset.k == "stand":       # the end of the chain is the team's position
        el("chainEnd").innerHTML = esc(ta.value.strip()) or '<span class="soft">Where our team lands</span>'
    notes_timer["typed"].add(ta.dataset.k)
    if notes_timer["id"] is not None:
        window.clearTimeout(notes_timer["id"])
    notes_timer["id"] = window.setTimeout(flush_notes_proxy, 350)


def on_notes_click(event):
    t = event.target
    if real(t.closest("#addStep")) is not None:
        add_step()
        return
    b = real(t.closest("[data-move]"))
    if b is not None:
        move_step(b.dataset.id, int(b.dataset.move))
        return
    b = real(t.closest("[data-rm]"))
    if b is not None:
        remove_step(b.dataset.rm)
        return
    if real(t.closest("#copyAll")) is not None:
        on_copy_all(event)
        return
    if real(t.closest("#stressBtn")) is not None:
        if not stress_state["busy"]:
            asyncio.ensure_future(run_stress())
        return
    b = real(t.closest("[data-show]"))
    if b is None:
        return
    save(key_version(page["ci"]), b.dataset.v)
    page["pending_focus"] = b.dataset.show
    window.location.hash = f"c{pad(page['ci'] + 1)}"


def on_sides_click(event):
    q = real(event.target.closest(".tcard blockquote.cq"))
    if q is not None and window.getSelection().isCollapsed:   # not when words in it were just selected
        q.classList.toggle("open")
        return
    b = real(event.target.closest("[data-hlq], [data-strip], [data-thinker], [data-tl], [data-go]"))
    if b is not None:
        if b.hasAttribute("data-go"):                  # the dialectical view, at the end of the timeline
            card = real(el("tdl"))
            sc = real(el("p-sides").querySelector(".tl-scroll"))
            if card is not None and sc is not None:
                if window.innerWidth > 760:
                    sc.scrollTo(to_js({"left": sc.scrollWidth, "behavior": "auto" if REDUCE else "smooth"}))
                else:
                    card.scrollIntoView(to_js({"block": "start", "behavior": "auto" if REDUCE else "smooth"}))
                card.classList.remove("flash")
                card.offsetWidth                       # restart the highlight
                card.classList.add("flash")
        elif b.hasAttribute("data-tl"):                  # move along the timeline, most of a screen at a time
            sc = real(el("p-sides").querySelector(".tl-scroll"))
            if sc is not None:
                sc.scrollBy(to_js({"left": int(b.getAttribute("data-tl")) * sc.clientWidth * 0.75,
                                   "behavior": "auto" if REDUCE else "smooth"}))
        elif b.hasAttribute("data-hlq"):                 # pick out one question's two sides, or show all again
            qi = int(b.getAttribute("data-hlq"))
            page["hlq"] = None if page.get("hlq") == qi else qi
            page["instant"] = True
            render_sides()
            show_lit()
        elif b.hasAttribute("data-strip"):
            page["strip"] = b.getAttribute("data-strip")
            hide_tool()
            render_sides()
        else:
            card = real(b.closest(".tcard"))
            qi = int(re.match(r"q(\d+)", card.getAttribute("data-side")).group(1)) if card is not None else None
            open_thinker(b.getAttribute("data-thinker"), qi)
        return
    b = real(event.target.closest("[data-restore]"))
    if b is None or not window.confirm("Put back the original text of this side, with its own thinker and quote?"):
        return
    edits = load(key_sides(page["ci"]), {})
    f = b.dataset.restore
    for k in (f, f + ".who", f + ".quote"):
        edits.pop(k, None)
    save(key_sides(page["ci"]), edits)
    y = window.scrollY
    page["instant"] = True
    render_sides()
    window.scrollTo(0, y)


def notes_as_text():
    ci = page["ci"]
    marks = all_marks()
    saved = load(key_notes(ci), {})
    txt = f"Case {ci + 1}: {CASES[ci]['title']}\n"
    for k, name in ALL_TYPES:
        hs = [m for m in marks if m["k"] == k]
        if hs:
            txt += f"\n{name}s\n"
            for m in hs:
                txt += f'- "{m["q"]}"' + (f"\n  {m['n']}" if m.get("n") else "") + "\n"
    txt += f"\nWhere our team lands\n{saved.get('stand') or '(empty)'}\n"
    steps = [st["s"].strip() for st in get_chain() if st.get("s", "").strip()]
    if steps:
        txt += "\nThe logic chain\n" + "".join(f"{i + 1}. {s}\n" for i, s in enumerate(steps))
        txt += f"Therefore: {saved.get('stand') or '(where our team lands)'}\n"
    for k, name in NOTE_FIELDS[1:]:
        txt += f"\n{name}\n{saved.get(k) or '(empty)'}\n"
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
    a = real(document.activeElement)
    if a is not None and a.matches("#p-text textarea, #p-notes textarea"):
        return True
    paste = el("paste")
    return (not tool.hidden or not pop.hidden or stress_state["busy"]
            or (paste is not None and not paste.hidden))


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
    else:
        page["instant"] = True
        render_sides()
    update_notes_tab()
    window.scrollTo(0, y)


on_team_change_proxy = proxy(on_team_change)


def team_changed():
    if page["wait"] is None:
        on_team_change()


# ---------- wire everything up once ----------
for name, fn in (("mouseup", on_mouseup), ("keyup", on_keyup), ("touchend", on_touchend)):
    document.addEventListener(name, proxy(fn))
document.addEventListener("scroll", proxy(on_scroll), to_js({"passive": True, "capture": True}))   # the timeline too
tool.addEventListener("mousedown", proxy(on_tool_mousedown))
tool.addEventListener("click", proxy(on_tool_click))
el("p-notes").addEventListener("input", proxy(on_notes_input))
el("p-notes").addEventListener("click", proxy(on_notes_click))
el("p-sides").addEventListener("click", proxy(on_sides_click))
pop.addEventListener("click", proxy(on_pop_click))
document.addEventListener("keydown", proxy(on_pop_key))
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
settings.setup()
await sync.start(team_changed)
