"""Asking the AI helper from the page.

The helper is a small Supabase function (supabase/functions/casebook-ai). It keeps the OpenAI key
and the instructions to the model, so the page only says which task it wants and sends the text
that task needs. Only teams can use it, so the team code goes along with every request.
"""
import asyncio
import json

import sync

try:  # inside the browser (PyScript)
    from pyodide.http import pyfetch
except ImportError:
    pyfetch = None

FUNCTION = "https://eevypngghnbnuklcuutj.supabase.co/functions/v1/casebook-ai"
WAIT_SECONDS = 90


async def ask(task, **fields):
    """Run one task ('define', 'stress' or 'alternatives'). Returns (result, error message)."""
    team = sync.team()
    if not team:
        return None, "Join a team (the dot at the top of the page) to use the AI helper."
    try:
        resp = await asyncio.wait_for(pyfetch(FUNCTION, method="POST", headers={
            "apikey": sync.PUBLIC_KEY, "x-casebook-team": team, "Content-Type": "application/json"},
            body=json.dumps({"task": task, **fields})), WAIT_SECONDS)
        text = await resp.text()
        data = json.loads(text) if text else {}
    except asyncio.TimeoutError:
        return None, "The AI helper took too long to answer. Try again."
    except Exception:
        return None, "Could not reach the AI helper. Check the internet connection and try again."
    if resp.status != 200 or not isinstance(data.get("result"), dict):
        return None, data.get("error") or f"The AI helper answered with an error ({resp.status})."
    return data["result"], ""


def text_of(value, limit=2000):
    """A model's answer field as plain text, whatever type it came back as."""
    if value is None:
        return ""
    return str(value).strip()[:limit]


def list_of(value):
    return value if isinstance(value, list) else []
