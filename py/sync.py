"""Sharing the casebook with your team through Supabase.

Every page still reads and writes this browser's localStorage. That copy is kept in step with
the team's rows in Supabase:
- a page draws itself from the copy straight away, then fetches what changed and redraws if needed;
- every save becomes small changes ("put this row", "remove that row") in a queue that is sent in the
  background; without internet the queue waits and is sent later;
- marks and logic-chain steps are one row each, and notes and reworked sides one row per field,
  so two people working at once add to each other's work instead of overwriting it.
Joining gives this browser its own member key (supabase/members.sql). It travels in a request header, and
the rules in Supabase only show a member their own team's rows, so someone the team leader removes loses
access at once. Whoever creates a team leads it; the leader's controls are in Settings (settings.py).
"""
import asyncio
import json
import re
import time
from datetime import datetime, timezone
from urllib.parse import quote

try:  # inside the browser (PyScript)
    from pyscript import document, window
    from pyscript.ffi import create_proxy
    from pyodide.http import pyfetch
except ImportError:  # plain Python: only the merging rules below can run
    document = window = create_proxy = pyfetch = None

API = "https://eevypngghnbnuklcuutj.supabase.co/rest/v1/casebook_items"
RPC = "https://eevypngghnbnuklcuutj.supabase.co/rest/v1/rpc/"
# A publishable key is meant to sit in a web page; what it may do is limited by the rules in supabase/setup.sql.
PUBLIC_KEY = "sb_publishable__M7n3Sp88Q5pfCyn8UPRaA_SR0l7a4M"

K_TEAM, K_NAME, K_ASKED = "casebook-team", "casebook-name", "casebook-team-asked"
K_BASE, K_QUEUE = "casebook-sync-base", "casebook-sync-queue"
K_BACKUP = "casebook-backup-before-team"
K_MEMBER, K_ME = "casebook-member", "casebook-me"     # this browser's member key, and what the team said about us

SHARED = re.compile(r"^casebook-\d\d-(highlights-(retold|own)|own-text|notes|official-questions|chain|sides|stress)$")
PER_ITEM = re.compile(r"^casebook-\d\d-(highlights-(retold|own)|chain)$")   # lists: one row per item id
PER_FIELD = re.compile(r"^casebook-\d\d-(notes|sides)$")    # dicts: one row per field
TEAM_CODE = re.compile(r"^[a-z0-9_-]{6,40}$")
PAGE = 1000                     # Supabase sends at most 1000 rows per request
POLL_MS = 20000                 # look for teammates' changes this often while the page is visible
REJECTED = (400, 409, 413, 422)  # the table refused these rows for good: do not send them again


# =====================================================================
# Rows: how one saved value is split up, and put back together
# =====================================================================

def is_shared(key):
    return bool(key) and SHARED.match(key) is not None


def to_rows(key, value):
    """The rows one saved value is stored as, by row key."""
    if value is None:
        return {}
    if PER_ITEM.match(key):
        if not isinstance(value, list):
            return {}
        return {f"{key}#{m['id']}": m for m in value if isinstance(m, dict) and m.get("id")}
    if PER_FIELD.match(key):
        return {f"{key}#{k}": v for k, v in value.items()} if isinstance(value, dict) else {}
    return {key: value}


def assemble(rows):
    """Put rows back together into the values the pages read."""
    out = {}
    for rk in sorted(rows):
        key, _, part = rk.partition("#")
        if PER_ITEM.match(key):
            out.setdefault(key, []).append(rows[rk])
        elif PER_FIELD.match(key):
            out.setdefault(key, {})[part] = rows[rk]
        else:
            out[key] = rows[rk]
    for key, v in out.items():
        # Only the lists put together from one row per item are sorted. Other values can be lists too
        # (an imported case's official questions are a list of strings) and stay as they are.
        if PER_ITEM.match(key):
            v.sort(key=lambda m: (m.get("o", m.get("t", 0)), m.get("id", "")) if isinstance(m, dict) else (0, ""))
    return out


def changes(key, old, new):
    """The row changes that turn the old value into the new one."""
    a, b = to_rows(key, old), to_rows(key, new)
    ops = [("put", rk, v) for rk, v in b.items() if rk not in a or a[rk] != v]
    return ops + [("del", rk, None) for rk in a if rk not in b]


def add_to_queue(queue, ops, seq):
    """Queue the changes. A newer change to a row replaces an older one that is still waiting."""
    for op, rk, v in ops:
        queue[:] = [x for x in queue if x["k"] != rk]
        seq += 1
        queue.append({"n": seq, "op": op, "k": rk, "v": v})
    return seq


def apply_queue(rows, queue):
    """The team's rows as they will be once our waiting changes arrive."""
    for x in queue:
        if x["op"] == "put":
            rows[x["k"]] = x["v"]
        else:
            rows.pop(x["k"], None)
    return rows


def clean_code(text):
    return re.sub(r"\s+", "-", (text or "").strip().lower())


MARK_ROW = re.compile(r"^casebook-\d\d-highlights-(retold|own)#")
NOTE_ROW = re.compile(r"^casebook-\d\d-(notes|chain)#")


def joined_text(code, keys, created=False, leader=False):
    """The notice after joining: a new team, or what the team already has."""
    if created:
        return f"Created team {code}. You are its leader. Send this code to your teammates so they can join."
    marks = sum(1 for k in keys if MARK_ROW.match(k))
    notes = sum(1 for k in keys if NOTE_ROW.match(k))
    have = " and ".join(f"{n} {word}{'' if n == 1 else 's'}" for n, word in ((marks, "mark"), (notes, "note")) if n)
    return (f"Joined team {code}." + (f" Your team has {have} so far." if have else "")
            + (" You are its leader: see Settings." if leader else ""))


SERVER_SAYS = {
    "closed": "This team is closed to new members. Ask its leader to open it in Settings.",
    "bad_code": "Use 6 to 40 letters, numbers or dashes, with no spaces.",
    "bad_name": "Add your name (up to 40 characters), so your team can see who wrote what.",
    "not_leader": "Only the team leader can do that.",
    "not_member": "You are no longer in this team.",
    "leader_has_team": "You lead this team. Hand the lead to a teammate first (Settings, Team members).",
    "not_yourself": "You cannot remove yourself. Hand the lead to someone else, then leave the team.",
    "no_member": "That person is no longer in the team.",
    "bad_limit": "Choose a limit from 0 to 300 requests a day.",
    "code_taken": "Another team already uses that code. Choose a different one.",
}


def server_error(status, data):
    """What to tell the person when a team request failed."""
    msg = data.get("message") if isinstance(data, dict) else None
    if msg in SERVER_SAYS:
        return SERVER_SAYS[msg]
    if status == 404:
        return "The team notebook is not set up yet. Run supabase/members.sql in Supabase first."
    return _reach_error(status)


def ago(iso, now=None):
    try:
        t = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except Exception:
        return ""
    s = max(0, ((now or datetime.now(timezone.utc)) - t).total_seconds())
    if s < 60:
        return "just now"
    if s < 3600:
        return f"{int(s // 60)} min ago"
    if s < 86400:
        h = int(s // 3600)
        return f"{h} hour{'s' if h > 1 else ''} ago"
    return f"on {t:%b} {t.day}"


# =====================================================================
# This browser's copy
# =====================================================================

def _get(key, default=None):
    try:
        raw = window.localStorage.getItem(key)
        return default if raw is None else json.loads(raw)
    except Exception:
        return default


def _set(key, value):
    try:
        window.localStorage.setItem(key, json.dumps(value))
        return True
    except Exception:
        return False


def _remove(key):
    try:
        window.localStorage.removeItem(key)
    except Exception:
        pass


def team():
    """The team this browser's rows belong to ('' when it is in none)."""
    return _get(K_TEAM, "") or ""


def token():
    return _get(K_MEMBER, "") or ""


def me():
    """What the team notebook last said about this member: name, leader, code, open, leader_name..."""
    m = _get(K_ME, {})
    return m if isinstance(m, dict) else {}


def code():
    """The code people type to join this browser's team (the leader can change it)."""
    return me().get("code") or team()


def is_leader():
    return bool(team() and me().get("leader"))


def my_name():
    return _get(K_NAME, "") or ""


def local_values():
    out, ls = {}, window.localStorage
    for k in [ls.key(i) for i in range(ls.length)]:
        if is_shared(k):
            out[k] = _get(k)
    return out


def _forget():
    """Drop this browser's copy of a team's notebook (the team keeps it)."""
    for k in local_values():
        _remove(k)
    _remove(K_QUEUE)
    _remove(K_BASE)


def _rebuild():
    """Rewrite this browser's copy as the team's rows plus our changes not yet sent. True if anything changed."""
    rows = apply_queue({k: b["v"] for k, b in _get(K_BASE, {}).items()}, _get(K_QUEUE, []))
    new, old = assemble(rows), local_values()
    changed = False
    for k in set(old) | set(new):
        if to_rows(k, old.get(k)) != to_rows(k, new.get(k)):
            changed = True
            if k in new:
                _set(k, new[k])
            else:
                _remove(k)
    return changed


state = {"seq": int(time.time() * 1000), "status": "local", "code": 0, "on_change": None,
         "timer": None, "chip": None, "dialog": None, "first": None, "proxies": [],
         "new_ok": None, "toast": None, "toast_timer": None, "removed": False}
lock = asyncio.Lock()


def watching(key):
    return is_shared(key) and bool(team())


def record(key, old, new):
    """common.save calls this after it wrote a shared value to this browser."""
    ops = changes(key, old, new)
    if not ops:
        return
    q = _get(K_QUEUE, [])
    state["seq"] = add_to_queue(q, ops, state["seq"])
    _set(K_QUEUE, q)
    set_status("saving")
    kick()


def base():
    return _get(K_BASE, {})


def who(row_key, rows=None):
    """'Last changed by Mia, 5 min ago' for one row of the team's notebook, or ''."""
    if not team():
        return ""
    b = (rows if rows is not None else base()).get(row_key)
    if not b or not b.get("at"):
        return ""
    by = b.get("by") or "someone"
    if by == my_name():
        by = "you"
    return f"Last changed by {by}, {ago(b['at'])}"


# =====================================================================
# Talking to Supabase
# =====================================================================

async def _fetch(url, method, body=None, prefer=None, key=None):
    """One request to the team notebook, as this member. Returns (status, data); status 0 means no answer came."""
    headers = {"apikey": PUBLIC_KEY, "Accept": "application/json"}
    key = token() if key is None else key
    if key:
        headers["x-casebook-member"] = key
    options = {"method": method, "headers": headers}
    if body is not None:
        headers["Content-Type"] = "application/json"
        options["body"] = json.dumps(body)
    if prefer:
        headers["Prefer"] = prefer
    try:
        resp = await asyncio.wait_for(pyfetch(url, **options), 15)
        text = await resp.text()
        return resp.status, (json.loads(text) if text else None)
    except Exception as err:
        return 0, str(err)


async def _call(t, method, query, body=None, prefer=None):
    """One request to the team's table."""
    return await _fetch(f"{API}?{query}", method, body, prefer)


async def rpc(name, args=None, key=None):
    """Call one of the team functions in supabase/members.sql. Returns (status, data)."""
    return await _fetch(RPC + name, "POST", args or {}, key=key)


def set_me(m):
    """Keep what the team notebook said about this member, and redraw the chip."""
    if isinstance(m, dict) and m.get("id"):
        _set(K_ME, m)
        if m.get("name"):
            _set(K_NAME, m["name"])
        _draw_chip()


async def check_me():
    """Ask the team notebook who this browser is. True: still a member (and what we know is updated);
    False: no longer a member (the leader removed us); None: could not ask."""
    if not token():
        return None
    status, data = await rpc("casebook_me")
    if status != 200:
        return None
    if data is None:
        state["removed"] = True
        return False
    set_me(data)
    return True


async def _rows(t, select, extra="", key=None):
    """All of a team's rows (only the columns asked for). (None, status) if the table could not be read."""
    out, offset = [], 0
    while True:
        status, data = await _fetch(f"{API}?team=eq.{quote(t)}&select={select}&order=key"
                                    f"&limit={PAGE}&offset={offset}{extra}", "GET", key=key)
        if status != 200 or not isinstance(data, list):
            return None, status
        out += data
        if len(data) < PAGE:
            return out, 200
        offset += PAGE


async def _push(t):
    """Send the waiting changes. True once nothing is left waiting."""
    while True:
        q = _get(K_QUEUE, [])
        if not q:
            return True
        puts = [x for x in q if x["op"] == "put"][:100]
        dels = [x for x in q if x["op"] == "del"][:25]
        rows, done = base(), set()
        if puts:
            body = [{"team": t, "key": x["k"], "value": x["v"], "updated_by": my_name()} for x in puts]
            status, data = await _call(t, "POST", "on_conflict=team,key&select=key,updated_by,updated_at", body,
                                       "resolution=merge-duplicates,return=representation")
            if status in (200, 201):
                meta = {r["key"]: r for r in data or []}
                for x in puts:
                    m = meta.get(x["k"], {})
                    rows[x["k"]] = {"v": x["v"], "by": m.get("updated_by", my_name()), "at": m.get("updated_at", "")}
                done |= {x["n"] for x in puts}
            elif status in REJECTED:
                window.console.warn(f"The team notebook refused {len(puts)} changes: {data}")
                done |= {x["n"] for x in puts}
            else:
                state["code"] = status
                if status in (401, 403):
                    await check_me()        # refused: were we removed from the team?
                return False
        for x in dels:
            status, data = await _call(t, "DELETE", f"team=eq.{quote(t)}&key=eq.{quote(x['k'], safe='')}")
            if status in (200, 204) or status in REJECTED:
                rows.pop(x["k"], None)
                done.add(x["n"])
            else:
                state["code"] = status
                break
        _set(K_BASE, rows)
        _set(K_QUEUE, [x for x in _get(K_QUEUE, []) if x["n"] not in done])
        if len(done) < len(puts) + len(dels):
            return False


async def _pull(t):
    """Fetch only what changed on the team's side, then rebuild this browser's copy.
    True if the copy changed, False if not, None if the notebook could not be reached."""
    listing, status = await _rows(t, "key,updated_at")
    if listing is None:
        state["code"] = status
        return None
    rows = base()
    if not listing and rows and await check_me() is not True:
        # Suddenly nothing: either we were removed from the team (it shows us no rows), or the team really
        # emptied its notebook. Only the second may empty this browser's copy.
        state["code"] = 0
        return None
    stamps = {r["key"]: r["updated_at"] for r in listing}
    need = [k for k, at in stamps.items() if k not in rows or rows[k].get("at") != at]
    if need:
        extra = "" if len(need) > 40 else "&key=in.(" + ",".join(quote(f'"{k}"', safe="") for k in need) + ")"
        fetched, status = await _rows(t, "key,value,updated_by,updated_at", extra)
        if fetched is None:
            state["code"] = status
            return None
        for r in fetched:
            rows[r["key"]] = {"v": r["value"], "by": r.get("updated_by", ""), "at": r.get("updated_at", "")}
    for k in [k for k in rows if k not in stamps]:
        del rows[k]
    _set(K_BASE, rows)
    return _rebuild()


def _after(sent, reached):
    if not sent or not reached:
        set_status("offline")
    else:
        set_status("saving" if _get(K_QUEUE, []) else "synced")


async def refresh(notify=True):
    """Send our changes, then fetch the team's. Tells the page if what it shows has changed."""
    t = team()
    if not t or lock.locked():
        return
    if not token() and not await _migrate():
        return
    t = team()
    async with lock:
        sent = await _push(t)
        changed = await _pull(t) if not state["removed"] else None
    if state["removed"]:
        _was_removed()
        return
    if team() != t:
        return
    _after(sent, changed is not None)
    if changed and notify and state["on_change"]:
        state["on_change"]()


async def flush():
    t = team()
    if not t or not token():
        return
    if lock.locked():
        kick(1500)
        return
    async with lock:
        sent = await _push(t)
    if state["removed"]:
        _was_removed()
    elif team() == t:
        _after(sent, True)


def _kicked(*_):
    state["timer"] = None
    asyncio.ensure_future(flush())


def kick(delay=600):
    """Send the queue soon; saves that come close together go out in one request."""
    if window is None or state["timer"] is not None:
        return
    if "kicked" not in state:
        state["kicked"] = _proxy(_kicked)
    state["timer"] = window.setTimeout(state["kicked"], delay)


def _reach_error(status):
    if status == 404:
        return "The team notebook is not set up yet. Run supabase/setup.sql in Supabase first."
    if status in (401, 403):
        return "Supabase refused this site's key. Check the key in py/sync.py."
    if status == 0:
        return "Could not reach the team notebook. Check the internet connection and try again."
    return f"The team notebook answered with an error ({status}). Try again in a moment."


async def _migrate():
    """This browser joined its team before teams had members and a leader. Become a member of it now:
    the first teammate to do so leads it. True once this browser has a member key."""
    t, name = team(), my_name() or "Teammate"
    for _ in range(2):                  # two teammates at the same moment: one of them tries again
        status, data = await rpc("casebook_join", {"p_code": t, "p_name": name}, key="")
        if status == 200:
            break
    if status != 200 or not isinstance(data, dict):
        if isinstance(data, dict) and data.get("message") == "closed":
            _drop_team(f"Team {t} has a leader now, who closed it to new members. Ask them to open it in "
                       "Settings, then join again.")
        else:
            state["code"] = status
            set_status("offline")       # try again later; until then nothing is sent or fetched
        return False
    if not data.get("exists"):
        _drop_team(f"Team {t} now has a different code. Ask your team for it, then join again.")
        return False
    _set(K_MEMBER, data["token"])
    _set(K_TEAM, data["team"])
    _set(K_ME, _me_from(data, name))
    await check_me()
    if data.get("leader"):
        show_toast(f"You are now the leader of team {data['code']}. Open Settings to see who is in it.")
    return True


def _me_from(joined, name):
    """What we know about ourselves straight after joining, until the team notebook tells us more."""
    return {"id": joined.get("id"), "name": name, "leader": bool(joined.get("leader")), "team": joined.get("team"),
            "code": joined.get("code"), "open": True, "leader_name": name if joined.get("leader") else ""}


def _drop_team(why):
    """This browser can no longer reach its team: keep what is here as this browser's own notes, and say why."""
    for k in (K_TEAM, K_MEMBER, K_ME, K_BASE, K_QUEUE):
        _remove(k)
    set_status("local")
    if state["dialog"] is not None:
        open_dialog(note=why)


def _was_removed():
    """The leader removed this member. The team's notes stay with the team; this browser forgets them."""
    state["removed"] = False
    c = code()
    _forget()
    for k in (K_TEAM, K_MEMBER, K_ME):
        _remove(k)
    set_status("local")
    if state["on_change"]:
        state["on_change"]()
    if state["dialog"] is not None:
        open_dialog(note=f"The leader of team {c} removed you from the team, so this browser no longer shows "
                         f"the team's notes. Join another team, or use only this browser.")


async def join(code_, name, create=False):
    """Join the team with this code, or create it. Returns (error message or '', the team's row keys, the
    team's answer)."""
    if token() and code_ == code():                 # same team: perhaps a new name
        if name != me().get("name"):
            status, data = await rpc("casebook_set_name", {"p_name": name})
            if status != 200:
                return server_error(status, data), [], {}
            set_me(data)
        _set(K_ASKED, True)
        return "", None, {}
    prev, old_key = team(), token()
    if prev and old_key:
        status, data = await rpc("casebook_me")
        if status == 200 and data and data.get("leader") and data.get("members", 1) > 1:
            return SERVER_SAYS["leader_has_team"], [], {}
    async with lock:
        if prev:
            # Moving to another team: finish sending to the old one first.
            if not await _push(prev) and _get(K_QUEUE, []) and not window.confirm(
                    f"Some changes have not reached team {code()} yet. Switch anyway and lose them?"):
                return "Still in team " + code() + ".", [], {}
        status, joined = await rpc("casebook_join", {"p_code": code_, "p_name": name, "p_create": bool(create)}, key="")
        if status != 200 or not isinstance(joined, dict):
            return server_error(status, joined), [], {}
        if not joined.get("exists"):
            return f"No team uses {code_} any more. Check the code with your team.", [], {}
        listing, status = await _rows(joined["team"], "key", key=joined["token"])
        if listing is None:
            await rpc("casebook_leave", key=joined["token"])        # undo, and stay where we were
            return _reach_error(status), [], {}
        if prev:
            if old_key:
                await rpc("casebook_leave", key=old_key)
            _forget()
        else:
            # This browser's first team: add what is already here, but where both have something, keep the team's.
            here = local_values()
            if here:
                _set(K_BACKUP, here)
            have = {r["key"] for r in listing}
            ops = [("put", rk, v) for k, val in here.items() for rk, v in to_rows(k, val).items() if rk not in have]
            q = []
            state["seq"] = add_to_queue(q, ops, state["seq"])
            _set(K_QUEUE, q)
            _set(K_BASE, {})
        _set(K_MEMBER, joined["token"])
        _set(K_TEAM, joined["team"])
        _set(K_ME, _me_from(joined, name))
        _set(K_ASKED, True)
    await check_me()
    set_status("saving")
    await refresh(notify=True)
    return "", [r["key"] for r in listing], joined


async def leave():
    """Work in this browser only. Returns '' when done, or why not."""
    prev = team()
    if prev:
        if token():
            status, data = await rpc("casebook_me")
            if status == 200 and data and data.get("leader") and data.get("members", 1) > 1:
                return SERVER_SAYS["leader_has_team"]
        if not window.confirm(f"Leave team {code()}? This browser forgets the team's notes; they stay saved for the "
                              "team. To come back, join with the team's code again."):
            return "stay"
        async with lock:
            if not await _push(prev) and _get(K_QUEUE, []) and not window.confirm(
                    f"Some changes have not reached team {code()} yet. Leave anyway and lose them?"):
                return "stay"
            if token():
                status, data = await rpc("casebook_leave")
                if status not in (200, 204):
                    return server_error(status, data)
            _forget()
            for k in (K_TEAM, K_MEMBER, K_ME):
                _remove(k)
    _set(K_ASKED, True)
    set_status("local")
    if prev and state["on_change"]:
        state["on_change"]()
    return ""


# =====================================================================
# The team chip in the header, and the team dialog
# =====================================================================

def _proxy(fn):
    p = create_proxy(fn)
    state["proxies"].append(p)
    return p


def set_status(s):
    state["status"] = s
    _draw_chip()


def _draw_chip():
    chip = state["chip"]
    if chip is None:
        return
    t, s = code(), state["status"]
    if not team():
        s, text, tip = "local", "Join a team", "Notes are saved only in this browser. Click to work with your team."
    elif s == "offline":
        text = "Offline"
        tip = (f"{_reach_error(state['code'])} Your changes are kept in this browser and sent to team {t} "
               f"when the notebook can be reached.")
    elif s == "saving":
        text, tip = t, f"Sending your changes to team {t}."
    else:
        text, tip = t, f"Saved for team {t}{' (you lead it)' if is_leader() else ''}. Click to change team or your name."
    chip.dataset.s = s
    chip.querySelector("span").textContent = text
    chip.title = tip
    chip.setAttribute("aria-label", f"Team notebook: {tip}")


DIALOG = """<div class="sheet" role="dialog" aria-modal="true" aria-labelledby="teamTitle">
  <h2 id="teamTitle" class="disp">Work with your team</h2>
  <p>Everyone who joins with the same team code shares one set of marks and notes. To start a team, choose a
  code that is hard to guess, such as <i>maple-owl-42</i>, and give it only to your team. Whoever starts a
  team leads it.</p>
  <form id="teamForm" novalidate>
    <div class="field"><label for="teamCode">Team code</label>
      <input id="teamCode" maxlength="40" autocomplete="off" autocapitalize="none" spellcheck="false"></div>
    <div class="field"><label for="teamName">Your name</label>
      <input id="teamName" maxlength="40" autocomplete="nickname" placeholder="Shown to your team, next to what you write"></div>
    <p class="tnote" id="teamNote"></p>
    <p class="tnew" id="teamNew" role="status" hidden></p>
    <p class="terr" id="teamErr" role="alert"></p>
    <div class="row2"><button class="btn" type="submit" id="teamJoin">Join team</button>
      <button class="btn ghost" type="button" id="teamLocal">Use only this browser</button>
      <button class="btn ghost" type="button" id="teamClose">Close</button></div>
  </form>
</div>"""


def _el(id_):
    return document.getElementById(id_)


def open_dialog(first=False, note=None):
    """Show the team dialog. Returns a future that is done when it closes."""
    t = code() if team() else ""
    _el("teamCode").value = t
    _el("teamName").value = my_name()
    _el("teamErr").textContent = ""
    if note:
        pass
    elif t:
        note = (f"This browser is in team {t}. Joining another team makes this browser forget {t}'s notes; "
                f"they stay saved for {t}.")
    elif local_values():
        note = "The marks and notes already in this browser will be added to the team."
    else:
        note = ""
    _el("teamNote").textContent = note
    _el("teamNote").hidden = not note
    _el("teamJoin").textContent = "Save" if t else "Join team"
    _el("teamLocal").textContent = "Leave team" if t else "Use only this browser"
    _el("teamClose").hidden = first
    _reset_new()
    state["first"] = asyncio.get_event_loop().create_future()
    state["dialog"].hidden = False
    _el("teamCode").focus()
    return state["first"]


def close_dialog(*_):
    state["dialog"].hidden = True
    if state["first"] is not None and not state["first"].done():
        state["first"].set_result(True)


def _busy(on):
    for id_ in ("teamJoin", "teamLocal", "teamClose"):
        _el(id_).disabled = on


def _reset_new():
    """Forget an unconfirmed new team code: hide the question and put the button back."""
    state["new_ok"] = None
    _el("teamNew").hidden = True
    _el("teamJoin").textContent = "Save" if team() else "Join team"


def _ask_new(code):
    # No row has this code: it may be a new team, or a teammate's code typed wrong. Ask before creating it.
    state["new_ok"] = code
    _el("teamErr").textContent = ""
    box = _el("teamNew")
    box.innerHTML = (f"<b>No team uses &ldquo;{code}&rdquo; yet.</b> Click <b>Create team</b> to start a new team "
                     "with this code; you will be its leader. If a teammate sent you a code, check that you typed "
                     "it exactly.")
    box.hidden = False
    _el("teamJoin").textContent = "Create team"


async def _on_join():
    new, name = clean_code(_el("teamCode").value), _el("teamName").value.strip()[:40]
    if not TEAM_CODE.match(new):
        _el("teamErr").textContent = SERVER_SAYS["bad_code"]
        return
    if not name:
        _el("teamErr").textContent = SERVER_SAYS["bad_name"]
        _el("teamName").focus()
        return
    _busy(True)
    _el("teamErr").textContent = "Connecting..."
    create = False
    try:
        if not (token() and new == code()):
            status, info = await rpc("casebook_code_info", {"p_code": new}, key="")
            if status != 200 or not isinstance(info, dict):
                _el("teamErr").textContent = server_error(status, info)
                return
            if info.get("exists") and not info.get("open"):
                _el("teamErr").textContent = (f"Team {new} is closed to new members. "
                                              "Ask its leader to open it in Settings.")
                return
            if not info.get("exists") and state["new_ok"] != new:
                _ask_new(new)
                return
            create = not info.get("exists")
        msg, found, joined = await join(new, name, create)
    finally:
        _busy(False)
    _el("teamErr").textContent = msg
    if not msg:
        close_dialog()
        if found is not None:
            show_toast(joined_text(new, found, joined.get("created"), joined.get("leader")))


def _code_input(event):
    if state["new_ok"] and clean_code(_el("teamCode").value) != state["new_ok"]:
        _reset_new()


def _hide_toast(*_):
    state["toast"].hidden = True


def show_toast(text):
    """A short notice at the bottom of the page, gone after a few seconds."""
    box = state["toast"]
    box.textContent = text
    box.hidden = False
    if state["toast_timer"] is not None:
        window.clearTimeout(state["toast_timer"])
    state["toast_timer"] = window.setTimeout(state["toast_hide"], 6000)


async def _on_local():
    _busy(True)
    try:
        msg = await leave()
    finally:
        _busy(False)
    if not msg:
        close_dialog()
    elif msg != "stay":
        _el("teamErr").textContent = msg


def _submit(event):
    event.preventDefault()          # before any await, or the browser reloads the page
    asyncio.ensure_future(_on_join())


def _local(event):
    asyncio.ensure_future(_on_local())


def _backdrop(event):
    if event.target.isSameNode(state["dialog"]) and _el("teamClose").hidden is False:
        close_dialog()


def _key(event):
    if event.key == "Escape" and not state["dialog"].hidden and not _el("teamClose").hidden:
        close_dialog()


def _chip_click(event):
    open_dialog()


def _wake(*_):
    if document.visibilityState == "visible":
        asyncio.ensure_future(refresh())


def _build():
    nav = document.querySelector("header.top nav")
    chip = document.createElement("button")
    chip.className = "sync"
    chip.id = "syncChip"
    chip.innerHTML = '<i aria-hidden="true"></i><span></span>'
    nav.insertBefore(chip, _el("impOpen"))
    state["chip"] = chip
    dialog = document.createElement("div")
    dialog.className = "modal"
    dialog.id = "teamModal"
    dialog.hidden = True
    dialog.innerHTML = DIALOG
    document.body.appendChild(dialog)
    state["dialog"] = dialog
    toast = document.createElement("div")
    toast.className = "toast"
    toast.setAttribute("role", "status")
    toast.hidden = True
    document.body.appendChild(toast)
    state["toast"] = toast
    state["toast_hide"] = _proxy(_hide_toast)
    for target, name, fn in ((chip, "click", _chip_click), (_el("teamForm"), "submit", _submit), (_el("teamCode"), "input", _code_input),
                             (_el("teamLocal"), "click", _local), (_el("teamClose"), "click", close_dialog),
                             (dialog, "click", _backdrop), (document, "keydown", _key),
                             (document, "visibilitychange", _wake), (window, "online", _wake)):
        target.addEventListener(name, _proxy(fn))
    window.setInterval(_proxy(_wake), POLL_MS)


async def start(on_change=None):
    """Call once a page has drawn itself from this browser's copy. on_change() redraws it after the team's changes."""
    if window is None:
        return
    state["on_change"] = on_change
    _build()
    if team():
        set_status("saving")
        await refresh()
        if token():
            asyncio.ensure_future(check_me())       # the leader may have changed the code, or handed us the lead
    else:
        set_status("local")
        if not _get(K_ASKED, False):
            document.body.classList.add("ready")      # lift the loading screen so the dialog can be seen
            await open_dialog(first=True)
