"""Asking the AI helper from the page.

Two ways, decided once per page:
- On your own computer, run.py answers at ai/ with the OpenAI key on that computer (local_ai.py).
  The page asks ai/status first; if run.py has a key, every request goes there and no team is needed.
- On GitHub Pages there is no run.py, so requests go to the Supabase function
  (supabase/functions/casebook-ai) with this browser's member key. It uses the OpenAI key that the team
  leader added in Settings (the key is kept on the server and never comes back to the page), and counts
  each request against the daily limit the leader set for this member.
Either way the instructions to the model live on the server side, so the page only says which
task it wants and sends the text that task needs.
"""
import asyncio
import json

import sync

try:  # inside the browser (PyScript)
    from pyodide.http import pyfetch
    from pyscript import window
except ImportError:
    pyfetch = window = None

FUNCTION = "https://eevypngghnbnuklcuutj.supabase.co/functions/v1/casebook-ai"
WAIT_SECONDS = 90
NO_TEAM = "Join a team (Settings, at the top right) to use the AI helper."

state = {"local": None}         # None until checked: does run.py on this computer answer with its own key?


async def is_local():
    """True when the site runs with run.py on a computer that has an OpenAI key."""
    if state["local"] is None and window.location.hostname not in ("localhost", "127.0.0.1"):
        state["local"] = False               # GitHub Pages: there is no run.py to ask
    if state["local"] is None:
        try:
            resp = await asyncio.wait_for(pyfetch("ai/status"), 5)
            data = json.loads(await resp.text()) if resp.status == 200 else {}
            state["local"] = isinstance(data, dict) and bool(data.get("local"))
        except Exception:
            state["local"] = False           # GitHub Pages, or a server without the AI helper
    return state["local"]


async def _post(url, headers, payload):
    """Returns (status, reply dict, error message). status is 0 when there was no answer."""
    try:
        resp = await asyncio.wait_for(pyfetch(url, method="POST", headers={"Content-Type": "application/json", **headers},
                                              body=json.dumps(payload)), WAIT_SECONDS)
        text = await resp.text()
        data = json.loads(text) if text else {}
    except asyncio.TimeoutError:
        return 0, {}, "The AI helper took too long to answer. Try again."
    except Exception:
        return 0, {}, "Could not reach the AI helper. Check the internet connection and try again."
    if not isinstance(data, dict):
        data = {}
    if resp.status != 200:
        return resp.status, data, data.get("error") or f"The AI helper answered with an error ({resp.status})."
    return 200, data, ""


def _team_headers():
    return {"apikey": sync.PUBLIC_KEY, "x-casebook-member": sync.token()}


def _not_member(data):
    """The function says this browser is no longer in its team: let sync find out and tell the person."""
    if data.get("not_member"):
        asyncio.ensure_future(sync.refresh())


async def ask(task, **fields):
    """Run one task ('define', 'stress', 'alternatives' or 'relate'). Returns (result, error message)."""
    payload = {"task": task, **fields}
    if await is_local():
        status, data, err = await _post("ai", {}, payload)
    elif not sync.token():
        return None, NO_TEAM
    else:
        status, data, err = await _post(FUNCTION, _team_headers(), payload)
        _not_member(data)
    if err:
        return None, err
    if not isinstance(data.get("result"), dict):
        return None, "The AI answer was not readable. Try again."
    return data["result"], ""


async def team_key(task, **fields):
    """Settings: 'key_info', 'key_set' (key=, by=) or 'key_clear' for this browser's team.
    Returns (info, error message); info is {'last4', 'by', 'at'}, or None when the team has no key."""
    if not sync.token():
        return None, NO_TEAM
    status, data, err = await _post(FUNCTION, _team_headers(), {"task": task, **fields})
    _not_member(data)
    if err:
        return None, err
    info = data.get("info")
    return (info if isinstance(info, dict) else None), ""


def text_of(value, limit=2000):
    """A model's answer field as plain text, whatever type it came back as."""
    if value is None:
        return ""
    return str(value).strip()[:limit]


def list_of(value):
    return value if isinstance(value, list) else []
