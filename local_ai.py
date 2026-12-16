"""The AI helper when the site runs on your own computer with run.py.

run.py reads OPENAI_API_KEY from this computer (the same way mp1.py does) and answers the page's
AI requests itself, so the key never leaves the computer and never reaches the web page.
On GitHub Pages there is no run.py: there the page uses the Supabase function instead, with the
key each team adds in Settings.

The instructions to the model are the same as in supabase/functions/casebook-ai/index.ts.
Change both together.
"""
import json
import os
import subprocess
import urllib.error
import urllib.request

MODEL = "gpt-6-luna"
OPENAI_URL = "https://api.openai.com/v1/chat/completions"
WAIT_SECONDS = 120

VOICE = ("You help a high school Ethics Bowl team prepare a case. Write plain, clear English that a "
         "16-year-old understands. Be concrete and fair, and do not invent facts about the case beyond what is "
         "given. Answer only with a JSON object in the shape asked for.")


def load_key():
    """OPENAI_API_KEY from the environment, or from .zshrc when PyCharm's Run button skips it."""
    key = os.environ.get("OPENAI_API_KEY", "").strip()
    if key:
        return key
    try:
        result = subprocess.run(["/bin/zsh", "-lic", "printenv OPENAI_API_KEY"],
                                capture_output=True, text=True, timeout=10, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return result.stdout.strip() if result.returncode == 0 else ""


def clip(value, n):
    return str("" if value is None else value)[:n]


def make_prompt(task, p):
    """The instructions for one task, filled in with the text the page sent. None for an unknown task."""
    if task == "define":
        return (f"Case: {clip(p.get('case_title'), 200)}\n"
                f"Passage where the words appear:\n\"\"\"{clip(p.get('context'), 4000)}\"\"\"\n"
                f"Words to explain: \"{clip(p.get('term'), 200)}\"\n"
                'Return {"term": the words as given, "definition": what they mean, in 1 to 3 sentences, '
                '"in_this_case": 1 or 2 sentences on why they matter for this case}.')
    if task == "stress":
        chain = p.get("chain") if isinstance(p.get("chain"), list) else []
        steps = "\n".join(f"{i + 1}. {clip(s, 600)}" for i, s in enumerate(chain[:20])) or "(no steps written yet)"
        return (f"Case: {clip(p.get('case_title'), 200)}\n"
                f"Case text:\n\"\"\"{clip(p.get('case_text'), 8000)}\"\"\"\n"
                f"Our team's position: \"{clip(p.get('position'), 1500) or '(not written yet)'}\"\n"
                f"Our logic chain, step by step:\n{steps}\n"
                f"What we think is the strongest point against us: \"{clip(p.get('against'), 1500) or '(not written yet)'}\"\n\n"
                "Stress-test this argument the way a sharp opposing team and the judges would. Check whether each "
                "step follows from the ones before it, what each step quietly assumes, and whether the steps really "
                "lead to the position.\n"
                "Return {\n"
                ' "verdict": one sentence on how well the argument holds up,\n'
                ' "weak_links": [{"step": the step number, or 0 if it is about the position or a missing step, '
                '"problem": what is wrong, unsupported or missing, "fix": how to repair it}] (2 to 4 items, most serious first),\n'
                ' "objections": [{"objection": a strong objection, "view": the ethical framework or perspective it comes from, '
                '"answer": a short hint on how the team could reply}] (2 or 3 items),\n'
                ' "judge_questions": [2 or 3 questions a judge is likely to ask]\n'
                "}")
    if task == "alternatives":
        label = f" (answer: {clip(p.get('label'), 80)})" if p.get("label") else ""
        complaint = clip(p.get("complaint"), 800) or "They did not say. Make it stronger and clearer."
        quote = (f"Its supporting quote: \"{clip(p.get('quote'), 600)}\" ({clip(p.get('quote_source'), 200)})\n"
                 if p.get("quote") else "")
        return (f"Case: {clip(p.get('case_title'), 200)}\n"
                f"Discussion question: \"{clip(p.get('question'), 800)}\"\n"
                f"This passage argues from the view of {clip(p.get('who'), 200)}{label}:\n"
                f"\"\"\"{clip(p.get('passage'), 3000)}\"\"\"\n"
                f"{quote}"
                f"The team selected these words: \"{clip(p.get('selected'), 1500)}\"\n"
                f"What the team is not satisfied with: \"{complaint}\"\n\n"
                "Write 3 options. Each replaces the selected words only and must read naturally in their place. "
                "Whatever view an option argues from, it must still reach the same answer to the discussion "
                "question as the passage does now.\n"
                "If the team's complaint asks for a particular thinker or school of thought, all 3 options must "
                "argue from it, each in a different way. Otherwise keep the passage's thinker unless the "
                "complaint asks for a change, and give the 3 options different approaches.\n"
                "Every option must name the thinker it argues from (a person, not only a school of thought) and "
                "give a supporting quote by that thinker: a real, well-known passage whose exact words you are "
                "certain of, with the work it comes from. Never invent or paraphrase a quote. If the option keeps"
                " the passage's thinker and the supporting quote above still fits, give that same quote again.\n"
                "If an option argues from a different thinker than the passage does now, also rewrite the whole "
                "passage so that all of it argues from that thinker and uses the new words; otherwise give null "
                "for the passage.\n"
                "Return {\"options\": [{\"text\": the replacement words, \"why\": one short sentence on what this "
                "option does differently, \"who\": the thinker, \"passage\": null or the whole rewritten passage, "
                "\"quote\": {\"text\": the exact quote, \"by\": who said it, \"source\": the work it comes from}}]}.")
    if task == "relate":
        def who(x):
            x = x if isinstance(x, dict) else {}
            line = clip(x.get("name"), 120) or "(unknown)"
            if x.get("idea"):
                line += f" (key idea, as the site puts it: {clip(x.get('idea'), 400)})"
            if x.get("side"):
                line += f"\n  In this case they argue the side \"{clip(x.get('side'), 1500)}\""
            return line
        a, b = (p.get(k) if isinstance(p.get(k), dict) else {} for k in ("a", "b"))
        ask = clip(p.get("ask"), 300)
        # From a case page there is a case and its question; from the Thinkers page there is neither.
        case = (f"Case: {clip(p.get('case_title'), 200)}\n"
                f"Discussion question: \"{clip(p.get('question'), 800)}\"\n") if p.get("question") else ""
        return (f"{case}"
                f"Thinker A: {who(a)}\n"
                f"Thinker B: {who(b)}\n"
                + (f"The team also asks: \"{ask}\"\n" if ask else "") +
                "\nExplain how these two thinkers relate, for a high school Ethics Bowl team"
                + (" preparing this case" if case else "") + ". Be accurate about "
                "history: say that one read, answered or influenced the other only if that is well established. "
                "Do not quote either thinker; describe their views in your own words.\n"
                "Return {\n"
                ' "connection": 1 or 2 sentences on how they are connected (influence, reply, shared tradition, '
                'or none),\n'
                ' "agree": 1 or 2 sentences on where they agree,\n'
                ' "disagree": 1 or 2 sentences on where they split, and why it matters,\n'
                ' "in_this_case": ' + ("2 sentences on how that difference plays out on the discussion question"
                                       if case else "null") + ',\n'
                f' "reply": 1 or 2 sentences on how {clip(a.get("name"), 120) or "A"} might answer '
                f'{clip(b.get("name"), 120) or "B"} in a round,\n'
                ' "answer": ' + ("1 to 3 sentences answering the team's own question" if ask else "null") + "\n}")
    return None


def answer(body, key):
    """Run one task for the page. Returns (HTTP status, JSON-ready reply)."""
    if not key:
        return 503, {"error": "No OpenAI key on this computer. Set OPENAI_API_KEY in your shell profile and restart run.py."}
    prompt = make_prompt(str(body.get("task")), body) if isinstance(body, dict) else None
    if prompt is None:
        return 400, {"error": "Unknown task."}
    request = urllib.request.Request(OPENAI_URL, method="POST", headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json"}, data=json.dumps({
            "model": MODEL, "response_format": {"type": "json_object"},
            "reasoning_effort": "medium" if body.get("task") == "alternatives" else "low",   # exact quotes need care
            "max_completion_tokens": 8000,
            "messages": [{"role": "system", "content": VOICE}, {"role": "user", "content": prompt}]}).encode())
    try:
        with urllib.request.urlopen(request, timeout=WAIT_SECONDS) as resp:
            data = json.load(resp)
    except urllib.error.HTTPError as e:
        print(f"OpenAI answered {e.code}")                 # never print the key or the reply body
        if e.code == 401:
            return 502, {"error": "OpenAI refused the key on this computer. Check OPENAI_API_KEY."}
        if e.code == 429:
            return 502, {"error": "OpenAI is busy or the account is out of credit. Try again in a minute."}
        return 502, {"error": "The AI helper could not answer. Try again."}
    except (urllib.error.URLError, TimeoutError, OSError):
        return 502, {"error": "Could not reach OpenAI. Check the internet connection and try again."}
    try:
        return 200, {"result": json.loads(data["choices"][0]["message"]["content"])}
    except (KeyError, IndexError, TypeError, ValueError):
        return 502, {"error": "The AI answer was not readable. Try again."}
