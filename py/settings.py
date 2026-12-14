"""The Settings button in the header: the team, the AI helper's key, light or dark, importing cases.

The look (light, dark or automatic) is this browser's own choice: it is not shared with the team.
Light is the default.
The AI helper's key: with run.py on your own computer, the key on that computer is used and there is
nothing to set. On GitHub Pages, someone in the team adds one OpenAI API key here and the whole team
uses it. The page sends it once to the team notebook's server and never keeps or shows it again.
"""
import asyncio

from pyscript import document, window
from pyscript.ffi import create_proxy

import ai
import sync
from common import real, esc

K_THEME = "casebook-theme"
THEMES = (("light", "Light"), ("dark", "Dark"), ("auto", "Automatic"))

ICON = ('<svg viewBox="0 0 20 20" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.6" '
        'stroke-linecap="round" aria-hidden="true"><path d="M3 6h8M15 6h2M3 14h2M9 14h8"/>'
        '<circle cx="13" cy="6" r="2"/><circle cx="7" cy="14" r="2"/></svg>')

keep = []           # event handlers must stay alive while the page is open
parts = {"modal": None}


def theme():
    try:
        t = window.localStorage.getItem(K_THEME)
    except Exception:
        t = None
    return t if t in dict(THEMES) else "light"


def apply_theme(t=None):
    document.documentElement.dataset.theme = t or theme()


def set_theme(t):
    try:
        window.localStorage.setItem(K_THEME, t)
    except Exception:
        pass                        # private browsing can block saving; the choice still applies on this page
    apply_theme(t)


def team_html():
    t, name = sync.team(), sync.my_name()
    if not t:
        return ('<div class="set-group"><div class="set-row"><span>Team</span><b class="soft">Not in a team</b></div></div>'
                '<p class="set-hint">Your marks and notes are saved only in this browser. '
                'Join a team to share them with your teammates.</p>'
                '<button class="btn primary" data-act="team">Join a team</button>')
    status = {"synced": "Everything is saved for your team.",
              "saving": "Sending your changes to the team.",
              "offline": "Offline. Your changes are kept here and sent when the team notebook can be reached."}
    return (f'<div class="set-group"><div class="set-row"><span>Team code</span><b>{esc(t)}</b></div>'
            f'<div class="set-row"><span>Your name</span><b>{esc(name) or "<span class=soft>Not set</span>"}</b></div></div>'
            f'<p class="set-hint">{status.get(sync.state.get("status"), "")} Everyone who enters this code shares one notebook.</p>'
            '<button class="btn" data-act="team">Change team or name</button>')


def theme_html():
    now = theme()
    return ('<div class="seg" role="radiogroup" aria-label="Appearance">' + "".join(
        f'<button role="radio" aria-checked="{"true" if k == now else "false"}" data-theme-pick="{k}">{label}</button>'
        for k, label in THEMES) + "</div>"
        '<p class="set-hint">Automatic follows your device: light by day, dark at night if your device does that.</p>')


def render():
    parts["modal"].innerHTML = f"""<div class="sheet settings" role="dialog" aria-modal="true" aria-labelledby="setTitle">
      <h2 id="setTitle" class="disp">Settings</h2>
      <h3 class="set-label">Team</h3>{team_html()}
      <h3 class="set-label">AI helper</h3><div id="setAi"><p class="set-hint">Checking&hellip;</p></div>
      <h3 class="set-label">Appearance</h3>{theme_html()}
      <h3 class="set-label">Cases</h3>
      <p class="set-hint">Read the official case set PDF to fill in each case's official text and questions.</p>
      <button class="btn" data-act="import">Import cases</button>
      <div class="row2 end"><button class="btn primary" data-act="done">Done</button></div>
    </div>"""


# ---------- the AI helper's key ----------

def key_form(t, cancel=False):
    return (f'<label class="set-row-label" for="setKey">Your team&rsquo;s OpenAI API key</label>'
            '<input id="setKey" type="password" autocomplete="off" spellcheck="false" placeholder="sk-...">'
            f'<p class="set-hint">Everyone in team {esc(t)} will use this key, and OpenAI bills whoever owns it. '
            'It is kept encrypted on the team notebook&rsquo;s server; nobody can see it again in full, not even you. '
            'Make one at platform.openai.com, under API keys.</p>'
            '<p class="set-hint err" id="setKeyMsg" role="alert"></p>'
            '<div class="row2"><button class="btn primary" data-act="key-save">Save key</button>'
            + ('<button class="btn ghost" data-act="key-cancel">Cancel</button>' if cancel else "") + "</div>")


def key_html(info, err=""):
    t = sync.team()
    if err:
        return f'<p class="set-hint err">{esc(err)}</p>'
    if not info:
        return key_form(t)
    by = info.get("by") or "someone"
    when = sync.ago(info.get("at", ""))
    return ('<div class="set-group"><div class="set-row"><span>OpenAI key</span>'
            f'<b>&bull;&bull;&bull;&bull; {esc(info.get("last4", ""))}</b></div>'
            f'<div class="set-row"><span>Added by</span><b>{esc("you" if by == sync.my_name() else by)}'
            f'{", " + esc(when) if when else ""}</b></div></div>'
            f'<p class="set-hint">Everyone in team {esc(t)} uses this key for the AI helper.</p>'
            '<div class="row2"><button class="btn" data-act="key-replace">Replace key</button>'
            '<button class="btn ghost" data-act="key-remove">Remove</button></div>')


def ai_box():
    return real(document.getElementById("setAi"))


async def fill_ai():
    if await ai.is_local():
        html = ('<div class="set-group"><div class="set-row"><span>OpenAI key</span><b>On this computer</b></div></div>'
                '<p class="set-hint">run.py answers the AI helper with the OPENAI_API_KEY on this computer. '
                'The key never reaches the page.</p>')
    elif not sync.team():
        html = ('<p class="set-hint">Join a team first. Each team adds one OpenAI API key in Settings, '
                'and everyone in the team uses it.</p>')
    else:
        info, err = await ai.team_key("key_info")
        parts["key"] = info
        html = key_html(info, err)
    box = ai_box()
    if box is not None:                     # Settings may have been closed meanwhile
        box.innerHTML = html


async def save_key():
    field = real(document.getElementById("setKey"))
    if field is None:
        return
    key = field.value.strip()
    field.value = ""                        # do not leave the key in the page
    msg = real(document.getElementById("setKeyMsg"))
    if not key:
        msg.textContent = "Paste the key first."
        return
    for b in parts["modal"].querySelectorAll("[data-act^=key-]"):
        b.disabled = True
    msg.textContent = "Checking the key with OpenAI..."
    info, err = await ai.team_key("key_set", key=key, by=sync.my_name())
    box = ai_box()
    if box is None:
        return
    if err or not info:
        msg = real(document.getElementById("setKeyMsg"))
        if msg is not None:
            msg.textContent = err or "Could not save the key. Try again."
        for b in parts["modal"].querySelectorAll("[data-act^=key-]"):
            b.disabled = False
        return
    parts["key"] = info
    box.innerHTML = key_html(info)


async def remove_key():
    if not window.confirm(f"Remove team {sync.team()}'s OpenAI key? The AI helper will stop working for "
                          "everyone in the team until someone adds a key again."):
        return
    info, err = await ai.team_key("key_clear")
    parts["key"] = None
    box = ai_box()
    if box is not None:
        box.innerHTML = key_html(None, err) if err else key_form(sync.team())


def key_action(what):
    if what == "key-save":
        asyncio.ensure_future(save_key())
    elif what == "key-remove":
        asyncio.ensure_future(remove_key())
    elif what == "key-replace":
        ai_box().innerHTML = key_form(sync.team(), cancel=True)
        real(document.getElementById("setKey")).focus()
    elif what == "key-cancel":
        ai_box().innerHTML = key_html(parts.get("key"))


def open_settings(*_):
    render()
    parts["modal"].hidden = False
    asyncio.ensure_future(fill_ai())
    first = real(parts["modal"].querySelector("[aria-checked=true]"))
    if first is not None:
        first.focus()


def close_settings(*_):
    parts["modal"].hidden = True
    real(document.getElementById("setOpen")).focus()


def on_click(event):
    t = event.target
    if t.isSameNode(parts["modal"]):            # a click on the dimmed background
        close_settings()
        return
    pick = real(t.closest("[data-theme-pick]"))
    if pick is not None:
        set_theme(pick.dataset.themePick)
        for b in parts["modal"].querySelectorAll("[data-theme-pick]"):
            b.setAttribute("aria-checked", "true" if b.isSameNode(pick) else "false")
        return
    act = real(t.closest("[data-act]"))
    if act is None:
        return
    what = act.dataset.act
    if what.startswith("key-"):
        key_action(what)
        return
    parts["modal"].hidden = True
    if what == "team":
        sync.open_dialog()
    elif what == "import":
        real(document.getElementById("impOpen")).click()
    else:
        close_settings()


def on_key(event):
    if parts["modal"] is None or parts["modal"].hidden:
        return
    if event.key == "Escape":
        close_settings()
    elif event.key == "Enter" and event.target.id == "setKey":
        event.preventDefault()
        asyncio.ensure_future(save_key())


def setup():
    """Add the Settings button to the header and its sheet to the page. Call once per page."""
    btn = document.createElement("button")
    btn.className = "setbtn"
    btn.id = "setOpen"
    btn.title = "Settings"
    btn.setAttribute("aria-label", "Settings")
    btn.innerHTML = f"{ICON}<span>Settings</span>"
    document.querySelector("header.top nav").appendChild(btn)
    modal = document.createElement("div")
    modal.className = "modal"
    modal.id = "setModal"
    modal.hidden = True
    document.body.appendChild(modal)
    parts["modal"] = modal
    for target, name, fn in ((btn, "click", open_settings), (modal, "click", on_click), (document, "keydown", on_key)):
        p = create_proxy(fn)
        keep.append(p)
        target.addEventListener(name, p)


apply_theme()       # as soon as this file loads, before the loading screen lifts
