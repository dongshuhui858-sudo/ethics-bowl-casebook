"""Import the official case set PDF.

The PDF is read in the browser with pypdf (installed the first time you import).
We find each of the 15 case titles, cut the text between them, and keep for each case:
  - the case text, as paragraphs
  - the official discussion questions, if the PDF has them
Nothing is uploaded anywhere; the result is saved in this browser.
"""
import io
import re

from data import CASES

LIGATURES = {"ﬁ": "fi", "ﬂ": "fl", "ﬀ": "ff", "ﬃ": "ffi", "ﬄ": "ffl", "­": ""}
QUESTION_HEADS = r"discussion\s+questions?|questions\s+for\s+discussion"
END_HEADS = r"references|works\s+cited|sources|citations|endnotes|footnotes|notes\s+and\s+sources"
RUNNING_HEADERS = [
    r"^\s*\d{0,3}\s*(national\s+high\s+school\s+ethics\s+bowl|nhseb)\b.{0,60}$",
    r"^\s*regional\s+case\s+set.{0,40}$",
    r"^\s*page\s+\d+(\s+of\s+\d+)?\s*$",
    r"^\s*\d{1,3}\s*$",
    r"^\s*(©|copyright).{0,80}$",
]


PARA_END = "\u2029"     # marks a line the PDF ended with extra spaces: the end of a paragraph


def clean(text):
    for k, v in LIGATURES.items():
        text = text.replace(k, v)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)          # words split across lines
    lines = []
    for raw in text.split("\n"):
        if "http://" in raw or "https://" in raw:
            continue                                        # footnote links
        if raw.startswith(" ") and re.search(r"\S.*\d\s*$", raw):
            continue                                        # footnote text at the bottom of a page
        line = re.sub(r"[ \t]+", " ", raw).strip()
        if any(re.match(p, line, re.I) for p in RUNNING_HEADERS):
            continue
        trimmed = re.sub(r"(?<=[\w.,;:?!\"”’)])\s\d{1,2}$", "", line)   # footnote number at the end of a line
        footnote_at_end = trimmed != line and re.search(r"[.?!\"”]$", trimmed)
        line = trimmed
        if re.search(r"\S {2,}$", raw) or footnote_at_end:
            line += PARA_END
        lines.append(line)
    return "\n".join(lines)


def title_pattern(title):
    words = [re.escape(w) for w in re.findall(r"[A-Za-z0-9']+", title)]
    return re.compile(r"(?<![A-Za-z])" + r"[\s\W]*".join(words) + r"(?![A-Za-z])", re.I)


def find_starts(text, titles):
    """Where each case begins. Walk backwards so the table of contents at the front is skipped."""
    starts = [None] * len(titles)
    limit = len(text)
    for i in range(len(titles) - 1, -1, -1):
        hits = [m for m in title_pattern(titles[i]).finditer(text) if m.start() < limit]
        if hits:
            starts[i] = (hits[-1].start(), hits[-1].end())
            limit = hits[-1].start()
    return starts


def to_paragraphs(block):
    """Rebuild paragraphs from PDF lines: a line the PDF ended with extra spaces, or a short line
    ending a sentence, closes a paragraph."""
    lines = block.split("\n")
    lengths = sorted(len(l) for l in lines if l)
    full = lengths[int(len(lengths) * 0.8)] if lengths else 80
    paras, cur = [], []
    for line in lines:
        ends = line.endswith(PARA_END)
        line = line.replace(PARA_END, "").strip()
        if not line:
            if cur:
                paras.append(" ".join(cur)); cur = []
            continue
        cur.append(line)
        sentence_end = re.search(r"[.?!:\"”’)]$", line)
        if (ends and sentence_end) or (sentence_end and len(line) < full * 0.88):
            paras.append(" ".join(cur)); cur = []
    if cur:
        paras.append(" ".join(cur))
    out = []
    for p in paras:
        p = re.sub(r"\s+", " ", p).strip()
        p = re.sub(r"(?<=[a-z.,;:”\"’)])(\d{1,2})(?=\s|$)", "", p)   # footnote numbers stuck to words
        if len(p) > 1:
            out.append(p)
    return out


def to_questions(block):
    flat = re.sub(r"\s+", " ", block.replace(PARA_END, " ")).strip()
    parts = re.split(r"(?:^|\s)\d{1,2}[.)]\s*(?=\S)|(?:^|\s)[•●▪]\s+", flat)
    qs = []
    for part in parts:
        part = part.strip()
        if "?" in part:
            part = part[:part.rindex("?") + 1]      # drop footnotes or page text after the question
        if len(part) > 8:
            qs.append(part)
    return qs


def split_cases(raw_text, titles=None):
    titles = titles or [c["title"] for c in CASES]
    text = clean(raw_text)
    starts = find_starts(text, titles)
    found_positions = sorted(s[0] for s in starts if s)
    results = []
    for i, s in enumerate(starts):
        if not s:
            results.append({"found": False, "paragraphs": [], "questions": []})
            continue
        later = [p for p in found_positions if p > s[0]]
        section = text[s[1]: later[0] if later else len(text)]
        section = re.sub(r"^[\s:.\-–*\u2029]*", "", section)
        end = re.search(r"\n\s*(" + END_HEADS + r")\s*:?\s*\n", section, re.I)
        if end:
            section = section[:end.start()]
        q = re.search(r"\n?\s*(" + QUESTION_HEADS + r")\s*:?\s*\n?", section, re.I)
        body, questions = (section[:q.start()], section[q.end():]) if q else (section, "")
        results.append({"found": True, "paragraphs": to_paragraphs(body.strip()), "questions": to_questions(questions)})
    return results


def pdf_text(data):
    """Turn PDF bytes into text. Needs pypdf (and cryptography for some protected PDFs)."""
    from pypdf import PdfReader
    reader = PdfReader(io.BytesIO(data))
    if reader.is_encrypted:
        reader.decrypt("")
    return "\n".join((page.extract_text() or "") for page in reader.pages)


async def get_micropip():
    """micropip installs Python packages in the browser. Load it from Pyodide if it is not there yet."""
    try:
        import micropip
    except ImportError:
        import pyodide_js
        await pyodide_js.loadPackage("micropip")
        import micropip
    return micropip


async def ensure_reader(status):
    """In the browser, install pypdf the first time it is needed."""
    try:
        import pypdf  # noqa: F401
        return
    except ImportError:
        pass
    status("Getting the PDF reader ready. This happens once and takes a few seconds.")
    micropip = await get_micropip()
    # cryptography must be there before pypdf is imported, so protected (AES) PDFs can be opened
    await micropip.install(["cryptography", "pypdf"])


async def read_pdf(data, status):
    await ensure_reader(status)
    status("Reading the PDF.")
    return pdf_text(data)


# ---------- the Import cases dialog (used on both pages) ----------

def setup_import(on_done):
    """Wire up the Import cases button and dialog. on_done() is called after the text is saved."""
    from pyscript import document, window
    from pyscript.ffi import create_proxy
    from common import pad, esc, save, key_own_text, key_version, key_official

    el = document.getElementById
    modal, log, res, save_btn = el("importModal"), el("impLog"), el("impRes"), el("impSave")
    state = {"results": None}
    keep = []

    def status(text, error=False):
        log.insertAdjacentHTML("beforeend", f'<li class="{"err" if error else ""}">{esc(text)}</li>')

    def open_modal(event):
        modal.hidden = False
        el("impFile").focus()

    def close_modal(event):
        modal.hidden = True

    def on_backdrop(event):
        if event.target.isSameNode(modal):
            modal.hidden = True

    def on_key(event):
        if event.key == "Escape" and not modal.hidden:
            modal.hidden = True

    async def on_file(event):
        files = event.target.files
        if files.length == 0:
            return
        log.innerHTML, res.innerHTML = "", ""
        save_btn.hidden = True
        status(f"Opening {files.item(0).name}.")
        try:
            buffer = await files.item(0).arrayBuffer()
            data = bytes(buffer.to_py())
            text = await read_pdf(data, status)
            results = split_cases(text)
        except Exception as err:
            status(f"Could not read this PDF ({type(err).__name__}: {err}). Check that it is the NHSEB case set and try again.", error=True)
            return
        state["results"] = results
        found = sum(1 for r in results if r["found"])
        status(f"Found {found} of {len(results)} cases.")
        rows = []
        for i, r in enumerate(results):
            title = esc(CASES[i]["title"])
            if r["found"]:
                np_, nq = len(r["paragraphs"]), len(r["questions"])
                detail = f'{np_} paragraph{"s" if np_ != 1 else ""}, {nq} question{"s" if nq != 1 else ""}'
                rows.append(f'<div><span>{pad(i + 1)}</span><span>{title}</span><span>{detail}</span></div>')
            else:
                rows.append(f'<div class="no"><span>{pad(i + 1)}</span><span>{title}</span><span>Not found</span></div>')
        res.innerHTML = "".join(rows)
        save_btn.hidden = found == 0

    def on_save(event):
        results = state["results"] or []
        n = 0
        for i, r in enumerate(results):
            if not r["found"] or not r["paragraphs"]:
                continue
            save(key_own_text(i), "\n\n".join(r["paragraphs"]))
            save(key_version(i), "own")
            save(key_official(i), r["questions"])
            n += 1
        save_btn.hidden = True
        status(f"Saved the official text for {n} cases. Open any case to read and mark it up.")
        on_done()

    for target, name, fn in ((el("impOpen"), "click", open_modal), (el("impClose"), "click", close_modal),
                             (modal, "click", on_backdrop), (document, "keydown", on_key),
                             (el("impFile"), "change", on_file), (save_btn, "click", on_save)):
        p = create_proxy(fn)
        keep.append(p)
        target.addEventListener(name, p)
    return keep
