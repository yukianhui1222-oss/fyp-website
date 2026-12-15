"""Responsive dashboard markup. Artwork is bundled so it also works offline."""
from base64 import b64encode
from html import escape
from pathlib import Path


def _image(svg):
    return "data:image/svg+xml;base64," + b64encode(svg).decode("ascii")


_READING = _image(Path(__file__).with_name("reading-day.svg").read_bytes())
_ICONS = {
    "library": '<path fill="#ff8669" d="M9 11h15l5 6h24q3 0 3 4v27H7V14Z"/><path fill="#fff" d="m12 30 4-12 30-3 3 15"/><path fill="#ffab90" d="M5 25h54l-4 25q0 3-3 3H12q-3 0-3-3Z"/><path d="M25 34h15"/>',
    "translation": '<path fill="#fff" d="M4 12Q4 7 9 7h25q5 0 5 5v21q0 4-4 4H20l-9 8v-8H8q-4 0-4-4Z"/><path d="M13 17h16m-8-5v5m-5 4q3 7 11 9m-2-13q-1 9-11 13"/><path fill="#b2a4ff" d="M30 25h25q5 0 5 5v19q0 4-4 4h-3v7l-9-7H30q-4 0-4-5V30q0-5 4-5Z"/><path d="m36 46 7-15 7 15m-11-5h8"/>',
    "maps": '<path d="M32 11v20M11 50V31h42v19M32 31v20"/><rect x="21" y="4" width="22" height="16" rx="5" fill="#ffd267"/><rect x="3" y="42" width="16" height="14" rx="4" fill="#fff"/><rect x="24" y="42" width="16" height="14" rx="4" fill="#74c7ad"/><rect x="45" y="42" width="16" height="14" rx="4" fill="#fff"/>',
}
_IMAGES = {
    key: _image(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" stroke="#272341" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="none">{drawing}</svg>'.encode())
    for key, drawing in _ICONS.items()
}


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
