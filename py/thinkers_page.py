"""Thinkers page: every thinker the Casebook knows, as a network of who shaped whom, grouped by school,
or laid out on a timeline.

Click a thinker for their card: their key idea, when they help in a round, their words, the cases
that argue from them, and the AI helper, which can say how they relate to any other thinker.
thinkers.html#locke opens Locke's card straight away.
"""
import asyncio

from pyscript import document, window
from pyscript.ffi import create_proxy, to_js

import ai
import sync
import settings
import thinkers
from data import CASES
from common import real, pad, esc

state = {"view": "net", "school": None, "card": None, "token": 0}
keep = []


def proxy(fn):
    p = create_proxy(fn)
    keep.append(p)
    return p


def el(id_):
    return real(document.getElementById(id_))


def by_key(key):
    return next((t for t in thinkers.THINKERS if t["key"] == key), None)


def case_count(t):
    return len({ci for ci, _, _, _ in thinkers.mentions(t)})


# ---------- schools: one card per school ----------

def schools_html():
    cards = ""
    for sid, name, question, _ in thinkers.SCHOOLS:
        people = [t for t in thinkers.in_order() if t["school"] == sid]
        chips = ""
        for t in people:
            n = case_count(t)
            used = f'<small>{n} case{"s" if n != 1 else ""}</small>' if n else '<small class="new">New</small>'
            chips += (f'<button class="pchip" data-thinker="{t["key"]}"><b>{esc(t["short"])}</b>'
                      f'<span>{thinkers.year_label(t["year"])}</span>{used}</button>')
        cards += (f'<div class="scard" style="--sc:{thinkers.colour_css(sid)}"><h2>{esc(name)}</h2>'
                  f'<p>{esc(question)}</p><div class="pchips">{chips}</div></div>')
    return f'<div class="sgrid">{cards}</div>'


# ---------- timeline: everyone in order, with the eras above and the schools as colours ----------

ERA_MIN = 3        # an era with few thinkers still gets room for its name (and the gap shows time passing)


def time_slots():
    """Where each thinker sits along time, in slots: one slot each, eras at least ERA_MIN slots wide.
    Returns (thinkers in order, [(era name, first slot, width)], {key: slot of its centre}, slots in all)."""
    people = thinkers.in_order()
    groups = []                      # [(era name, [thinkers])] in order
    for t in people:
        name = thinkers.era_of(t["year"])
        if not groups or groups[-1][0] != name:
            groups.append((name, []))
        groups[-1][1].append(t)
    eras, place, at = [], {}, 0.0
    for name, g in groups:
        width = max(len(g), ERA_MIN)
        eras.append((name, at, width))
        step = width / len(g)
        for j, t in enumerate(g):
            place[t["key"]] = at + (j + 0.5) * step
        at += width
    return people, eras, place, at


def timeline_html():
    people, era_list, place, total = time_slots()
    eras = "".join(f'<div class="era" style="left:{at / total * 100:.3f}%;width:{width / total * 100:.3f}%">'
                   f'<span>{name}</span></div>' for name, at, width in era_list)
    pts = ""
    for i, t in enumerate(people):
        on = state["school"] in (None, t["school"])
        pts += (f'<button class="ttp lv{i % 3}{"" if on else " dim"}" data-thinker="{t["key"]}" '
                f'style="left:{place[t["key"]] / total * 100:.3f}%;--sc:{thinkers.colour_css(t["school"])}">'
                f'<i class="dot"></i><span class="lab"><b>{esc(t["short"])}</b>'
                f'<small>{thinkers.year_label(t["year"])}</small></span></button>')
    legend = "".join(
        f'<button class="lg{" on" if state["school"] == sid else ""}" data-school="{sid}" '
        f'style="--sc:{thinkers.colour_css(sid)}" aria-pressed="{"true" if state["school"] == sid else "false"}">'
        f'<i></i>{esc(name)}</button>' for sid, name, _, _ in thinkers.SCHOOLS)
    return (f'<div class="tl-wrap"><div class="tl"><div class="eras">{eras}</div>'
            f'<div class="tl-axis" aria-hidden="true"></div>{pts}</div></div>'
            f'<p class="tl-note">Placed in order by each thinker\'s key work. Choose a school to pick out its thinkers.</p>'
            f'<div class="legend">{legend}</div>')


# ---------- network: who shaped whom, along time, one row per school ----------

NET_LEFT, NET_SLOT, NET_TOP, NET_ROW = 156, 46, 34, 50     # pixels


def network_html():
    people, era_list, place, total = time_slots()
    row = {sid: i for i, (sid, _, _, _) in enumerate(thinkers.SCHOOLS)}
    width = round(NET_LEFT + total * NET_SLOT + 24)
    height = NET_TOP + len(thinkers.SCHOOLS) * NET_ROW + 6

    def xy(key):
        t = by_key(key)
        return NET_LEFT + place[key] * NET_SLOT, NET_TOP + row[t["school"]] * NET_ROW + NET_ROW / 2 - 7

    eras = "".join(f'<div class="nera" style="left:{NET_LEFT + at * NET_SLOT:.1f}px;width:{w * NET_SLOT:.1f}px">'
                   f'<span>{name}</span></div>' for name, at, w in era_list)
    rows = "".join(f'<div class="nrow{" alt" if i % 2 else ""}" style="top:{NET_TOP + i * NET_ROW}px;height:{NET_ROW}px;'
                   f'--sc:{thinkers.colour_css(sid)}"><span>{esc(name)}</span></div>'
                   for i, (sid, name, _, _) in enumerate(thinkers.SCHOOLS))
    lines = ""
    for a, b, kind, note in thinkers.INFLUENCES:
        (x1, y1), (x2, y2) = xy(a), xy(b)
        if abs(y1 - y2) < 1:          # the same school: arch over the thinkers between
            d = f"M{x1:.1f} {y1:.1f}Q{(x1 + x2) / 2:.1f} {y1 - max(16, (x2 - x1) * 0.22):.1f} {x2:.1f} {y2:.1f}"
        else:
            c = max(24, (x2 - x1) * 0.5)
            d = f"M{x1:.1f} {y1:.1f}C{x1 + c:.1f} {y1:.1f} {x2 - c:.1f} {y2:.1f} {x2:.1f} {y2:.1f}"
        verb = {"built": "built on", "against": "argued against", "with": "worked with"}[kind]
        lines += (f'<path class="ed {kind}" data-a="{a}" data-b="{b}" d="{d}" '
                  f'style="--sc:{thinkers.colour_css(by_key(a)["school"])}">'
                  f'<title>{esc(by_key(b)["short"])} {verb} {esc(by_key(a)["short"])}. {esc(note)}</title></path>')
    nodes = ""
    for t in people:
        x, y = xy(t["key"])
        used = case_count(t) > 0
        nodes += (f'<g class="nd{"" if used else " new"}" data-thinker="{t["key"]}" transform="translate({x:.1f} {y:.1f})" '
                  f'style="--sc:{thinkers.colour_css(t["school"])}" tabindex="0" role="button" '
                  f'aria-label="{esc(t["name"])}, {thinkers.year_label(t["year"])}">'
                  f'<circle r="7"></circle><text y="22">{esc(t["short"])}</text></g>')
    return (f'<div class="net-wrap"><div class="net" style="width:{width}px;height:{height}px">{eras}{rows}'
            f'<svg width="{width}" height="{height}" aria-label="Who shaped whom">{lines}{nodes}</svg></div></div>'
            f'<div class="nkey"><span><i class="k built"></i>Built on</span><span><i class="k against"></i>Argued against</span>'
            f'<span><i class="k with"></i>Worked together</span><span><i class="dotk"></i>Argues a side in this year\'s cases</span>'
            f'<span><i class="dotk new"></i>Not in a case yet</span></div>'
            f'<p class="tl-note">Lines run forward in time, from a thinker to the ones who took up or argued with their ideas. '
            f'Point at a thinker to follow their lines; choose one for their card.</p>')


def light_up(key):
    """In the network, pick out one thinker, the thinkers they are linked to, and the lines between."""
    net = real(document.querySelector(".net"))
    if net is None:
        return
    near = thinkers.neighbours(key) | {key} if key else set()
    net.classList.toggle("focus", bool(key))
    for n in net.querySelectorAll(".nd"):
        n.classList.toggle("on", n.getAttribute("data-thinker") in near)
    for e in net.querySelectorAll(".ed"):
        e.classList.toggle("on", key in (e.getAttribute("data-a"), e.getAttribute("data-b")))


def on_net_over(event):
    n = real(event.target.closest(".nd"))
    card = state["card"]
    light_up(n.getAttribute("data-thinker") if n is not None else (card["key"] if card else None))


def render():
    view = state["view"]
    el("thkBody").innerHTML = (schools_html() if view == "schools" else timeline_html() if view == "time"
                               else network_html())
    for b in document.querySelectorAll(".thk-head .seg button"):
        b.setAttribute("aria-pressed", "true" if b.getAttribute("data-view") == view else "false")
    if view == "net" and state["card"]:
        light_up(state["card"]["key"])


# ---------- a thinker's card ----------

pop = document.createElement("div")
pop.className = "aipop"
pop.hidden = True
pop.setAttribute("role", "dialog")
pop.setAttribute("aria-live", "polite")
document.body.appendChild(pop)
THINKING = '<div class="thinking" aria-label="Thinking"><i></i><i></i><i></i></div>'


def quote_html(q, who):
    return (f'<blockquote>&ldquo;{esc(q["text"])}&rdquo;<span>{esc(who)}'
            f'{", " + esc(q["source"]) if q.get("source") else ""}</span></blockquote>')


def open_card(key, push=True):
    t = by_key(key)
    if t is None:
        return
    state["token"] += 1
    state["card"] = {"key": key, "token": state["token"]}
    school = thinkers.SCHOOL[t["school"]]
    # The cases that argue from this thinker, one line per case.
    rows, order = {}, []
    for ci, qi, side, label in thinkers.mentions(t):
        if ci not in rows:
            rows[ci] = []
            order.append(ci)
        rows[ci].append(f'<em class="{side}">Q{qi + 1} {side.upper()}</em>')
    cases = "".join(f'<a class="tcase" href="case.html#c{pad(ci + 1)}-sides"><span>{esc(CASES[ci]["title"])}</span>'
                    f'<span class="tags">{"".join(rows[ci])}</span></a>' for ci in order)
    cases = (f'<div class="tksec">In the cases</div><div class="tcases">{cases}</div>' if cases else
             '<div class="tksec">In the cases</div><p class="here">No case argues from them yet. Your team can '
             'bring them in with Rework on Both sides.</p>')
    quotes = thinkers.all_quotes(t)
    shown = "".join(quote_html(q, t["short"]) for q in quotes[:2])
    more = ""
    if len(quotes) > 2:
        rest = "".join(quote_html(q, t["short"]) for q in quotes[2:])
        more = (f'<div class="more" hidden>{rest}</div>'
                f'<button class="linkish" data-act="more">Show all {len(quotes)} quotes</button>')
    linked = thinkers.links_of(key)
    links = ""
    for heading, items in linked:
        merged = []                                   # one line for thinkers that share a note
        for other, note in items:
            if merged and merged[-1][1] == note:
                merged[-1][0].append(other)
            else:
                merged.append(([other], note))
        links += f'<div class="lkh">{heading}</div>' + "".join(
            '<p class="lk">' + ", ".join(f'<button class="linkish" data-thinker="{o}">{esc(by_key(o)["short"])}</button>'
                                         for o in others) + f'<span>{esc(note)}</span></p>' for others, note in merged)
    links = f'<div class="tksec">Who shaped whom</div><div class="tklinks">{links}</div>' if links else ""
    pick = linked[0][1][0][0] if linked else None          # ask about a linked thinker first
    opts = "".join(f'<option value="{x["key"]}"{" selected" if x["key"] == pick else ""}>{esc(x["short"])}</option>'
                   for x in thinkers.in_order() if x["key"] != key)
    pop.innerHTML = f"""<div class="ph"><span class="eyebrow">Thinker</span>
        <button class="x" data-act="close" aria-label="Close">&times;</button></div>
      <div class="tk">
        <div class="tkschool" style="--sc:{thinkers.colour_css(t["school"])}"><i></i>{esc(school["name"])}</div>
        <h3 class="term">{esc(t["name"])}</h3>
        <div class="tkmeta">{thinkers.years(t)}. Key work: <i>{esc(t["work"])}</i> ({thinkers.year_label(t["year"])})</div>
        <p>{esc(t["idea"])}</p>
        <p class="here"><b>Useful for.</b> {esc(t["use"])}</p>
        {shown}{more}
        {links}
        {cases}
        <div class="tksec"><span class="spark" aria-hidden="true">&#10022;</span>Ask the AI helper</div>
        <div class="tkask"><label for="tkWith">How does {esc(t["short"])} relate to</label>
          <select id="tkWith">{opts}</select>
          <input id="tkWhat" type="text" maxlength="300" placeholder="Anything in particular? (optional)">
          <button class="btn primary" data-act="relate">Ask</button></div>
        <div class="pbody"></div>
      </div>"""
    pop.hidden = False
    pop.scrollTop = 0
    light_up(key)
    if push and window.location.hash != f"#{key}":
        window.history.replaceState(None, "", f"#{key}")


def close_card(*_):
    state["card"] = None
    light_up(None)
    pop.hidden = True
    pop.innerHTML = ""
    if window.location.hash:
        window.history.replaceState(None, "", window.location.pathname)


def brief(t):
    return {"name": t["name"], "idea": t["idea"], "side": ""}


def relate():
    card = state["card"]
    if card is None:
        return
    a, b = by_key(card["key"]), by_key(el("tkWith").value)
    if a is None or b is None:
        return
    real(pop.querySelector("[data-act=relate]")).disabled = True
    body = real(pop.querySelector(".pbody"))
    body.innerHTML = THINKING
    asyncio.ensure_future(run_relate(card["token"], a, b, el("tkWhat").value.strip()))


async def run_relate(token, a, b, what):
    result, err = await ai.ask("relate", a=brief(a), b=brief(b), ask=what)
    card = state["card"]
    if card is None or card["token"] != token:
        return
    real(pop.querySelector("[data-act=relate]")).disabled = False
    body = real(pop.querySelector(".pbody"))
    if err:
        body.innerHTML = f'<p class="aierr">{esc(err)}</p>'
        return
    parts = [("How they connect", result.get("connection")), ("Where they agree", result.get("agree")),
             ("Where they split", result.get("disagree")),
             (f"How {a['short']} might answer {b['short']}", result.get("reply")),
             ("Your question", result.get("answer") if what else None)]
    html = "".join(f'<p class="rel"><b>{esc(h)}.</b> {esc(ai.text_of(v))}</p>' for h, v in parts if ai.text_of(v))
    body.innerHTML = html or '<p class="aierr">The AI helper did not answer. Try again.</p>'


# ---------- clicks and keys ----------

def on_click(event):
    b = real(event.target.closest("[data-view], [data-thinker], [data-school]"))
    if b is None:
        return
    if b.hasAttribute("data-view"):
        state["view"] = b.getAttribute("data-view")
        render()
    elif b.hasAttribute("data-school"):
        sid = b.getAttribute("data-school")
        state["school"] = None if state["school"] == sid else sid
        render()
    else:
        open_card(b.getAttribute("data-thinker"))


def on_pop_click(event):
    b = real(event.target.closest("[data-act], [data-thinker]"))
    if b is None:
        return
    if b.hasAttribute("data-thinker"):            # a thinker linked to this one: their card instead
        open_card(b.getAttribute("data-thinker"))
        return
    act = b.getAttribute("data-act")
    if act == "close":
        close_card()
    elif act == "relate":
        relate()
    elif act == "more":
        real(pop.querySelector(".more")).hidden = False
        b.remove()


def on_key(event):
    target = real(event.target)
    node = real(target.closest(".nd")) if target is not None and target.nodeType == 1 else None
    if event.key == "Escape" and not pop.hidden:
        close_card()
    elif event.key in ("Enter", " ") and node is not None:
        event.preventDefault()
        open_card(node.getAttribute("data-thinker"))
    elif event.key == "Enter" and real(event.target) is not None and event.target.id == "tkWhat":
        event.preventDefault()
        relate()


def from_hash(*_):
    key = (window.location.hash or "").lstrip("#").lower()
    if by_key(key):
        open_card(key, push=False)


known = sum(1 for t in thinkers.THINKERS if thinkers.mentions(t))
el("thkLead").textContent = (f"{len(thinkers.THINKERS)} thinkers from Plato to Judith Butler, in "
                             f"{len(thinkers.SCHOOLS)} schools, and who shaped whom. {known} of them argue sides in "
                             f"this year's cases. Choose one to see their key idea, their words, and the cases that use them.")
render()
document.querySelector("main.thk").addEventListener("click", proxy(on_click))
for kind in ("pointerover", "focusin"):
    el("thkBody").addEventListener(kind, proxy(on_net_over))
pop.addEventListener("click", proxy(on_pop_click))
document.addEventListener("keydown", proxy(on_key))
window.addEventListener("hashchange", proxy(from_hash))
from_hash()
document.body.classList.add("ready")

settings.setup()
await sync.start(None)
