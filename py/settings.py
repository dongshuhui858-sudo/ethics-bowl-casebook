"""The Settings button in the header: the team, the AI helper's key, light or dark, importing cases.

The look (light, dark or automatic) is this browser's own choice: it is not shared with the team.
Light is the default.
The team: everyone sees who is in it and who leads it. The leader (whoever started the team) also sees
each member's AI use, and can set how many AI requests each member may make a day, remove a member,
hand the lead to someone else, close the team to new members and change the code people join with.
The rules for all of this are kept by the team notebook's server (supabase/members.sql), not the page.
The AI helper's key: with run.py on your own computer, the key on that computer is used and there is
nothing to set. On GitHub Pages, the team leader adds one OpenAI API key here and the whole team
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
MEMBER_LIMITS = (None, 0, 5, 10, 20, 50, 100, 300)     # AI requests a day; None: the team's default
TEAM_LIMITS = (None, 5, 10, 20, 50, 100)                # the team's default; None: no limit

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


def leader_name():
    m = sync.me()
    if m.get("leader"):
        return "You"
    return m.get("leader_name") or "Not known yet"


def team_html():
    t, name = sync.code(), sync.my_name()
    if not sync.team():
        return ('<div class="set-group"><div class="set-row"><span>Team</span><b class="soft">Not in a team</b></div></div>'
                '<p class="set-hint">Your marks and notes are saved only in this browser. '
                'Join a team to share them with your teammates.</p>'
                '<button class="btn primary" data-act="team">Join a team</button>')
    status = {"synced": "Everything is saved for your team.",
              "saving": "Sending your changes to the team.",
              "offline": "Offline. Your changes are kept here and sent when the team notebook can be reached."}
    return (f'<div class="set-group"><div class="set-row"><span>Team code</span><b>{esc(t)}</b></div>'
            f'<div class="set-row"><span>Your name</span><b>{esc(name) or "<span class=soft>Not set</span>"}</b></div>'
            f'<div class="set-row"><span>Team leader</span><b>{esc(leader_name())}</b></div></div>'
            f'<p class="set-hint">{status.get(sync.state.get("status"), "")} Everyone who joins with this code shares one notebook.</p>'
            '<button class="btn" data-act="team">Change team or name</button>')


# ---------- the team's members, and the leader's controls ----------

def limit_text(n, default=None):
    if n is None:
        return f"team default ({limit_text(default)})" if default is not None else "no limit"
    return "AI off" if n == 0 else f"{n} a day"


def limit_select(attr, current, choices, default=None):
    if current not in choices:
        choices = tuple(sorted(set(c for c in choices if c is not None) | {current}))
        choices = (None,) + choices
    opts = []
    for c in choices:
        if c is None:
            label = ("No limit" if not attr.startswith("data-limit")
                     else "Team default" + (f" ({'off' if default == 0 else default})" if default is not None else ""))
        else:
            label = "Off" if c == 0 else f"{c} a day"
        opts.append(f'<option value="{"" if c is None else c}"{" selected" if c == current else ""}>{label}</option>')
    return f'<select {attr} aria-label="AI requests a day">{"".join(opts)}</select>'


def member_html(m, leading, default):
    name = esc(m.get("name") or "Someone")
    tags = ('<em class="tag">Leader</em>' if m.get("leader") else "") + ('<em class="tag soft">You</em>' if m.get("you") else "")
    out = f'<div class="mem"><div class="mtop"><b>{name}</b>{tags}</div>'
    if m.get("today") is not None:
        seen = sync.ago(m.get("seen") or "")
        bits = [f"AI today {m['today']}", f"last 30 days {m.get('month') or 0}"]
        if not leading:
            bits.append(f"limit {limit_text(m.get('ai_limit'), default)}")
        elif not m.get("you") and seen:
            bits.append(f"last here {seen}")
        out += f'<div class="msub">{" &middot; ".join(bits)}</div>'
    if leading:
        mid = esc(m.get("id", ""))
        attr = 'data-limit="' + mid + '"'
        out += f'<div class="mctl"><span>AI a day</span>{limit_select(attr, m.get("ai_limit"), MEMBER_LIMITS, default)}'
        if not m.get("you"):
            out += (f'<button class="link" data-act="m-lead" data-id="{mid}" data-name="{name}">Make leader</button>'
                    f'<button class="link warn" data-act="m-remove" data-id="{mid}" data-name="{name}">Remove</button>')
        out += "</div>"
    return out + "</div>"


def members_html(members):
    m = sync.me()
    leading, default = bool(m.get("leader")), m.get("ai_default")
    out = f'<div class="set-group members">{"".join(member_html(x, leading, default) for x in members)}</div>'
    if not leading:
        return out + (f'<p class="set-hint">Your team leader, {esc(m.get("leader_name") or "the person who started the team")}, '
                      'can remove members and decide how many AI requests each person may make a day.</p>')
    is_open = m.get("open", True)
    return out + f"""<p class="set-hint err" id="setMemErr" role="alert"></p>
      <h3 class="set-label">Leader settings</h3>
      <div class="set-group">
        <div class="set-row"><span>AI requests per person a day</span>{limit_select("data-default", default, TEAM_LIMITS)}</div>
        <div class="set-row"><span>New people can join</span><div class="seg" role="radiogroup" aria-label="New people can join">
          <button role="radio" aria-checked="{"true" if is_open else "false"}" data-open="1">Yes</button>
          <button role="radio" aria-checked="{"false" if is_open else "true"}" data-open="0">No</button></div></div>
        <div class="set-row" id="setCodeRow"><span>Join code</span><span class="rowend"><b>{esc(sync.code())}</b>
          <button class="link" data-act="t-code">Change</button></span></div>
      </div>
      <p class="set-hint">Each Define, Stress-test or Suggest options is one AI request. A limit you set for one person
      above comes first; the whole team can make at most 300 a day. OpenAI bills whoever owns the team&rsquo;s key:
      to cap the spending in dollars too, set a monthly budget for that key at platform.openai.com.</p>
      <p class="set-hint">Someone you remove can join again with the code they know. To keep them out, change the
      code or set <i>New people can join</i> to No (once everyone else is in the list above).</p>"""


def members_box():
    return real(document.getElementById("setMembers"))


def team_box():
    return real(document.getElementById("setTeam"))


async def fill_team():
    """Ask the team notebook who we are and who is in the team, then draw both."""
    if not sync.token():
        return
    ok = await sync.check_me()
    if ok is False:                     # the leader removed us
        close_settings()
        asyncio.ensure_future(sync.refresh())
        return
    box = team_box()
    if box is not None:
        box.innerHTML = team_html()
    status, members = await sync.rpc("casebook_team_members")
    box = members_box()
    if box is None:
        return
    if status != 200 or not isinstance(members, list):
        box.innerHTML = f'<p class="set-hint err">{esc(sync.server_error(status, members))}</p>'
        return
    box.innerHTML = members_html(members)


def member_err(text):
    box = real(document.getElementById("setMemErr"))
    if box is not None:
        box.textContent = text


async def leader_call(name, args, then_all=False):
    """One of the leader's changes. Redraws the team (and the AI part too when who leads has changed)."""
    for b in parts["modal"].querySelectorAll("#setMembers button, #setMembers select"):
        b.disabled = True
    status, data = await sync.rpc(name, args)
    if status != 200:
        await fill_team()
        member_err(sync.server_error(status, data))
        return False
    await fill_team()
    if then_all:
        asyncio.ensure_future(fill_ai())
    return True


def code_form():
    return ('<div class="codeform"><label class="set-row-label" for="setCode">New join code</label>'
            '<input id="setCode" maxlength="40" autocomplete="off" autocapitalize="none" spellcheck="false" '
            f'value="{esc(sync.code())}"><p class="set-hint">Everyone already in the team stays in it. The old code '
            'stops working, so send the new one to anyone who still needs to join.</p>'
            '<div class="row2"><button class="btn primary" data-act="t-code-save">Save code</button>'
            '<button class="btn ghost" data-act="t-code-cancel">Cancel</button></div></div>')


async def save_code():
    field = real(document.getElementById("setCode"))
    if field is None:
        return
    new = sync.clean_code(field.value)
    if not sync.TEAM_CODE.match(new):
        member_err(sync.SERVER_SAYS["bad_code"])
        return
    if new == sync.code():
        await fill_team()
        return
    if await leader_call("casebook_set_code", {"p_code": new}):
        sync.show_toast(f"Your team's join code is now {new}.")


def team_action(act):
    # getAttribute, not dataset: from Python a missing dataset entry raises instead of giving nothing
    what, mid, name = act.getAttribute("data-act"), act.getAttribute("data-id"), act.getAttribute("data-name")
    if what == "m-remove":
        if window.confirm(f"Remove {name} from team {sync.code()}? They lose access to the team's notes at once. "
                          "What they wrote stays with the team."):
            asyncio.ensure_future(leader_call("casebook_remove_member", {"p_member": mid}))
    elif what == "m-lead":
        if window.confirm(f"Make {name} the team leader? You become a regular member and can no longer "
                          "change these settings or the team's OpenAI key."):
            asyncio.ensure_future(leader_call("casebook_make_leader", {"p_member": mid}, then_all=True))
    elif what == "t-code":
        row = real(document.getElementById("setCodeRow"))
        if row is not None:
            row.outerHTML = f'<div class="set-row codeedit" id="setCodeRow">{code_form()}</div>'
            field = real(document.getElementById("setCode"))
            field.focus()
            field.select()
    elif what == "t-code-save":
        asyncio.ensure_future(save_code())
    elif what == "t-code-cancel":
        asyncio.ensure_future(fill_team())


def on_change(event):
    """A leader's limit menus."""
    t = event.target
    if t.matches("select[data-limit]"):
        value = t.value
        asyncio.ensure_future(leader_call("casebook_set_ai_limit",
                                          {"p_member": t.dataset.limit, "p_limit": int(value) if value else None}))
    elif t.matches("select[data-default]"):
        value = t.value
        asyncio.ensure_future(leader_call("casebook_set_ai_default", {"p_limit": int(value) if value else None}))


def theme_html():
    now = theme()
    return ('<div class="seg" role="radiogroup" aria-label="Appearance">' + "".join(
        f'<button role="radio" aria-checked="{"true" if k == now else "false"}" data-theme-pick="{k}">{label}</button>'
        for k, label in THEMES) + "</div>"
        '<p class="set-hint">Automatic follows your device: light by day, dark at night if your device does that.</p>')


def render():
    parts["modal"].innerHTML = f"""<div class="sheet settings" role="dialog" aria-modal="true" aria-labelledby="setTitle">
      <h2 id="setTitle" class="disp">Settings</h2>
      <h3 class="set-label">Team</h3><div id="setTeam">{team_html()}</div>
      {'<h3 class="set-label">Team members</h3><div id="setMembers"><p class="set-hint">Loading&hellip;</p></div>'
       if sync.token() else ''}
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
    t, leading = sync.code(), sync.is_leader()
    who = esc(sync.me().get("leader_name") or "the person who started the team")
    if err:
        return f'<p class="set-hint err">{esc(err)}</p>'
    if not info:
        if leading:
            return key_form(t)
        return (f'<p class="set-hint">Your team has no OpenAI API key yet. Your team leader, {who}, adds one here '
                'in Settings; then everyone in the team can use the AI helper.</p>')
    by = info.get("by") or "someone"
    when = sync.ago(info.get("at", ""))
    out = ('<div class="set-group"><div class="set-row"><span>OpenAI key</span>'
           f'<b>&bull;&bull;&bull;&bull; {esc(info.get("last4", ""))}</b></div>'
           f'<div class="set-row"><span>Added by</span><b>{esc("you" if by == sync.my_name() else by)}'
           f'{", " + esc(when) if when else ""}</b></div></div>')
    if not leading:
        return out + (f'<p class="set-hint">Everyone in team {esc(t)} uses this key for the AI helper. '
                      f'Only your team leader, {who}, can replace or remove it.</p>')
    return out + (f'<p class="set-hint">Everyone in team {esc(t)} uses this key for the AI helper. '
                  'As the team leader, only you can replace or remove it.</p>'
                  '<div class="row2"><button class="btn" data-act="key-replace">Replace key</button>'
                  '<button class="btn ghost" data-act="key-remove">Remove</button></div>')


def ai_box():
    return real(document.getElementById("setAi"))


async def fill_ai():
    if await ai.is_local():
        html = ('<div class="set-group"><div class="set-row"><span>OpenAI key</span><b>On this computer</b></div></div>'
                '<p class="set-hint">run.py answers the AI helper with the OPENAI_API_KEY on this computer. '
                'The key never reaches the page.</p>')
    elif not sync.token():
        html = ('<p class="set-hint">Join a team first. Each team&rsquo;s leader adds one OpenAI API key in Settings, '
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
    if not window.confirm(f"Remove team {sync.code()}'s OpenAI key? The AI helper will stop working for "
                          "everyone in the team until you add a key again."):
        return
    info, err = await ai.team_key("key_clear")
    parts["key"] = None
    box = ai_box()
    if box is not None:
        box.innerHTML = key_html(None, err) if err else key_form(sync.code())


def key_action(what):
    if what == "key-save":
        asyncio.ensure_future(save_key())
    elif what == "key-remove":
        asyncio.ensure_future(remove_key())
    elif what == "key-replace":
        ai_box().innerHTML = key_form(sync.code(), cancel=True)
        real(document.getElementById("setKey")).focus()
    elif what == "key-cancel":
        ai_box().innerHTML = key_html(parts.get("key"))


async def sync_open(is_open):
    await leader_call("casebook_set_open", {"p_open": is_open})


def open_settings(*_):
    render()
    parts["modal"].hidden = False
    asyncio.ensure_future(fill_ai())
    asyncio.ensure_future(fill_team())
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
    opener = real(t.closest("[data-open]"))
    if opener is not None:
        if opener.getAttribute("aria-checked") != "true":
            asyncio.ensure_future(sync_open(opener.dataset.open == "1"))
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
    if what.startswith(("m-", "t-")):
        team_action(act)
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
    elif event.key == "Enter" and event.target.id == "setCode":
        event.preventDefault()
        asyncio.ensure_future(save_code())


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
    for target, name, fn in ((btn, "click", open_settings), (modal, "click", on_click), (modal, "change", on_change),
                             (document, "keydown", on_key)):
        p = create_proxy(fn)
        keep.append(p)
        target.addEventListener(name, p)


apply_theme()       # as soon as this file loads, before the loading screen lifts
