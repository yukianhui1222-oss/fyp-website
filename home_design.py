"""Responsive dashboard markup. Artwork is bundled so it also works offline."""
from base64 import b64encode
from html import escape
from pathlib import Path


def _image(svg):
    return "data:image/svg+xml;base64," + b64encode(svg).decode("ascii")


_READING = _image(Path(__file__).with_name("reading-day.svg").read_bytes())
_ICONS = {
    "notebook": """
        <g transform="rotate(-10 29 32)">
          <rect x="10" y="10" width="38" height="48" rx="5" fill="#fff6d9"/>
          <rect x="10" y="6" width="38" height="47" rx="5" fill="#ff987a"/>
          <path d="M18 7v46M6 16h8M6 29h8M6 42h8"/>
          <rect x="24" y="15" width="17" height="12" rx="2" fill="#fffcf1" stroke-width="2"/>
          <path d="M28 21h9" stroke-width="2"/>
        </g>
        <g transform="rotate(32 48 41)" stroke-width="2.5">
          <path d="M43 25q0-4 5-4t5 4v27l-5 9-5-9Z" fill="#ffda6b"/>
          <path d="M43 30h10m-10 22h10l-5 9Z" fill="#fff8db"/>
        </g>
        <path d="m49 7 3-5m4 11 5-2" stroke-width="2.5"/>""",
    "notes": """
        <g transform="rotate(10 32 32)"><rect x="17" y="6" width="36" height="46" rx="4" fill="#ffa184"/></g>
        <g transform="rotate(-8 29 32)">
          <rect x="10" y="10" width="37" height="47" rx="4" fill="#fffdf1"/>
          <path d="M18 22h15m-15 9h21m-21 8h17m-17 8h9"/>
          <path d="M17 22h15" stroke="#ff8d70" stroke-width="5"/>
        </g>
        <path d="M49 32q1 11 11 12-10 1-11 12-1-11-11-12 10-1 11-12Z" fill="#ffd769" stroke-width="2.5"/>""",
    "practice": """
        <g transform="rotate(7 32 32)">
          <rect x="12" y="8" width="40" height="49" rx="5" fill="#aa99fa"/>
          <rect x="17" y="13" width="30" height="39" rx="2" fill="#fffcf3" stroke-width="2"/>
          <rect x="23" y="4" width="18" height="11" rx="3" fill="#ffd669"/>
          <path d="m21 26 3 3 5-6m-8 16 3 3 5-6M34 27h8m-8 13h8"/>
        </g>
        <circle cx="49" cy="47" r="12" fill="#79d8b9"/><path d="m43 47 4 4 8-9"/>""",
    "library": '<path fill="#ff8669" d="M9 11h15l5 6h24q3 0 3 4v27H7V14Z"/><path fill="#fff" d="m12 30 4-12 30-3 3 15"/><path fill="#ffab90" d="M5 25h54l-4 25q0 3-3 3H12q-3 0-3-3Z"/><path d="M25 34h15"/>',
    "translation": '<path fill="#fff" d="M4 12Q4 7 9 7h25q5 0 5 5v21q0 4-4 4H20l-9 8v-8H8q-4 0-4-4Z"/><path d="M13 17h16m-8-5v5m-5 4q3 7 11 9m-2-13q-1 9-11 13"/><path fill="#b2a4ff" d="M30 25h25q5 0 5 5v19q0 4-4 4h-3v7l-9-7H30q-4 0-4-5V30q0-5 4-5Z"/><path d="m36 46 7-15 7 15m-11-5h8"/>',
    "maps": '<path d="M32 11v20M11 50V31h42v19M32 31v20"/><rect x="21" y="4" width="22" height="16" rx="5" fill="#ffd267"/><rect x="3" y="42" width="16" height="14" rx="4" fill="#fff"/><rect x="24" y="42" width="16" height="14" rx="4" fill="#74c7ad"/><rect x="45" y="42" width="16" height="14" rx="4" fill="#fff"/>',
}
_IMAGES = {
    key: _image(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" stroke="#272341" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="none">{drawing}</svg>'.encode())
    for key, drawing in _ICONS.items()
}


def empty_subjects():
    return f"""
    <div class="subjects-empty">
      <img src="{_IMAGES['library']}" width="76" alt="">
      <span>Create a folder to organize your notes.</span>
    </div>"""


def notebook_heading(count):
    if count is None:
        status = "Quiz history unavailable"
    elif count:
        status = f"{count} {'question' if count == 1 else 'questions'} to review"
    else:
        status = "No saved mistakes yet"
    return f"""
    <div class="notebook-heading">
      <img src="{_IMAGES['notebook']}" width="60" alt="">
      <div><h3>Mistake notebook</h3><div>{status}</div></div>
    </div>"""


def study_guide():
    steps = (
        ("notes", "Summarize", "Upload a lecture or chapter. Read the summary for key points."),
        ("maps", "Connect ideas", "Use the mind map to trace links or read the translation."),
        ("practice", "Practice", "Take a quiz and ask the AI Tutor about answers you missed."),
    )
    cards = "".join(
        f'<li><img src="{_IMAGES[icon]}" width="52" alt="">'
        f'<div><h4>{heading}</h4><p>{text}</p></div></li>'
        for icon, heading, text in steps
    )
    return f'<ol class="study-steps">{cards}</ol>'


def documents_heading(doc_count):
    count = f'<b>{doc_count}</b>' if doc_count is not None else ""
    return (f'<div class="drawer-heading rail-title rail-documents">'
            f'<img src="{_IMAGES["library"]}" width="32" alt="">Documents{count}</div>')


def workspace_settings(*, configured, language, handwritten, doc_count, storage_error):
    storage = ""
    if storage_error:
        storage = '<div class="rail-storage">Storage information unavailable.</div>'
    elif doc_count is not None:
        limit = 20
        tone = " near-limit" if doc_count >= limit * .8 else ""
        storage = f"""<div class="rail-storage{tone}">
          <div>Storage <b>{doc_count}/{limit} docs</b></div>
          <progress aria-label="Document storage" value="{min(doc_count, limit)}" max="{limit}"></progress>
        </div>"""
    return f"""
    <div class="rail-settings">
      <div class="drawer-heading rail-title"><img src="{_IMAGES['maps']}" width="32" alt="">Workspace settings</div>
      <dl>
        <div><dt>Analysis engine</dt><dd class="{'ready' if configured else 'missing'}">
          {'Configured' if configured else 'API key missing'}</dd></div>
        <div><dt>Translation</dt><dd class="language">{escape(language)}</dd></div>
        <div><dt>Handwritten notes</dt><dd class="{'ready' if handwritten else 'disabled'}">
          {'On' if handwritten else 'Off'}</dd></div>
      </dl>
      {storage}
    </div>"""


def dashboard(name, documents, has_results, processing=False):
    """Use the existing saved documents response. None means unavailable."""
    stats = (
        ("library", "Documents", len(documents or ())),
        ("translation", "Translations", sum(bool(d.get("translation")) for d in documents or ())),
        ("maps", "Mind maps", sum(bool(d.get("mindmap_eng") or d.get("mindmap_trans")) for d in documents or ())),
    )
    totals = "".join(
        f'<div class="dashboard-stat stat-{key}"><img src="{_IMAGES[key]}" alt="">'
        f'<span>{label}</span><strong>{count if documents is not None else "—"}</strong></div>'
        for key, label, count in stats
    )
    first_name = escape(str(name or "").strip().split(" ")[0])
    greeting = f"Welcome back, {first_name}" if first_name else "Welcome back"
    jump, action = ("document-workspace", "Read document") if has_results else ("home-upload", "Upload notes")
    shortcuts = ('<a href="#document-workspace">Workspace</a>' if has_results else
                 '<a href="#studio-recent">Recent</a><a href="#studio-review">Review</a>')
    if processing:
        shortcuts = ""
    return f"""
    <div class="studio-masthead" id="studio-top">
      <strong>DocuMind</strong>
      <nav aria-label="On this page"><a href="#home-upload">Upload</a>{shortcuts}</nav>
    </div>
    <section class="studio-dashboard" aria-label="DocuMind">
      <div class="glass-home-hero">
        <div class="studio-copy">
          <div class="studio-greeting"><span aria-hidden="true">✦</span> {greeting}</div>
          <h1 id="home-title">Study <em>studio</em></h1>
          <p>Turn your notes into summaries, mind maps and quizzes.</p>
          <a href="#{jump}" class="home-upload-link">{action} <span aria-hidden="true">↓</span></a>
        </div>
        <img class="studio-scene" src="{_READING}" alt="">
      </div>
      <div class="dashboard-overview" aria-label="Saved work">{totals}</div>
    </section>
    """
