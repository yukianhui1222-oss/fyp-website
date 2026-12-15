"""Subject folders and an isolated, session-scoped mixed practice paper UI."""
from base64 import b64encode
from pathlib import Path
import json
import urllib.error
import uuid
from html import escape
import streamlit as st
import streamlit.components.v1 as components
import subject_library as library
from navigation import navigate_to


_BOOKS = b64encode(Path(__file__).with_name("library-books.svg").read_bytes()).decode("ascii")
LIBRARY_HERO = f"""
<div class="library-hero">
  <div>
    <h1>Subject library</h1>
    <p>Organize your notes and turn them into practice papers.</p>
  </div>
  <img class="library-shelf-art" src="data:image/svg+xml;base64,{_BOOKS}" alt="">
</div>
"""


def _count_icon(shapes):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40" stroke="#272341" stroke-width="2" stroke-linejoin="round" stroke-linecap="round">{shapes}</svg>'
    data = b64encode(svg.encode("utf-8")).decode("ascii")
    return f'<img src="data:image/svg+xml;base64,{data}" alt="">'


_BOOK_ICON = _count_icon("""
    <g transform="rotate(-9 20 20)">
      <path fill="#b2a4ff" d="M12 4h21v31H12a5 5 0 0 1-5-5V9a5 5 0 0 1 5-5Z"/>
      <path fill="#fff9ed" d="M33 28H11a3.5 3.5 0 0 0 0 7h22l-2-3.5Z"/>
      <path d="M13 4v24m5-16h10m-10 5h6"/>
    </g>""")
_DOCUMENTS_ICON = _count_icon("""
    <path fill="#7ddac3" d="M5 10h22v26H5z"/>
    <path fill="#fff9ed" d="M12 4h16l7 7v19H12z"/>
    <path fill="#7ddac3" d="M28 4v7h7Z"/>
    <path d="M17 16h12m-12 5h12m-12 5h6"/>""")
_FOLDER_ICON = _count_icon("""
    <path fill="#ff997a" d="M3 30V9q0-3 3-3h9l4 5h14q3 0 3 3v16Z"/>
    <path fill="#ffcf55" d="M3 31l3-12q.5-2 3-2h27q2 0 1.5 2l-3 12q-.5 3-4 3H6q-4 0-3-3Z"/>
    <path d="M11 23h9"/>""")


def open_course_material(doc):
    st.session_state.ocr_results = dict(doc, filename=doc.get('title', 'Untitled'), lang=doc.get('language', 'Chinese'), time=0.0, is_loaded_from_db=True)
    try:
        st.session_state[f'chat_history_{doc["id"]}'] = json.loads(doc.get('chat_history') or '[]')
    except (ValueError, TypeError):
        st.session_state[f'chat_history_{doc["id"]}'] = []
    st.session_state.subject_library_active = False
    st.session_state.is_processing = False
    st.session_state.quiz_data = None
    st.session_state.quiz_mode_active = False
    st.rerun()


GRID_PAGE_SIZE = 6


def _material_info(doc):
    title = str(doc.get('title', 'Untitled'))
    ext = title.rsplit('.', 1)[-1].lower() if '.' in title else ''
    kind = {'pdf': 'PDF', 'ppt': 'SLIDES', 'pptx': 'SLIDES', 'doc': 'WORD', 'docx': 'WORD'}.get(ext, 'NOTES')
    tools = [('summary', 'Summary'), ('translation', 'Translation'), ('mindmap_eng', 'Mind map')]
    return {
        'id': doc['id'], 'title': title.replace('_', ' '), 'kind': kind,
        'tone': {'PDF': 'rose', 'SLIDES': 'blue', 'WORD': 'mint', 'NOTES': 'purple'}[kind],
        'tools': [label for field, label in tools if doc.get(field)],
    }


@st.fragment
def _material_grid(docs, uid, folder_id, search):
    # Page locally through the filtered list without reloading Firestore or the paper form.
    page_size = GRID_PAGE_SIZE
    total = len(docs)
    pages = max(1, (total + page_size - 1) // page_size)
    scope = (uid, folder_id, search)
    if st.session_state.get('grid_scope') != scope:
        st.session_state.grid_scope = scope
        st.session_state.grid_page = 1
    page = min(st.session_state.grid_page, pages)
    st.session_state.grid_page = page
    start = (page - 1) * page_size
    if pages > 1:
        with st.container(key='material_pager', horizontal=True, vertical_alignment='center'):
            st.html(f'<div class="material-range">{start + 1}–{min(start + page_size, total)} of {total} materials</div>')
            st.button('Previous', icon=':material/chevron_left:', key='grid_prev', disabled=page == 1,
                      on_click=st.session_state.update, args=({'grid_page': page - 1},))
            st.html(f'<div class="material-page">{page} / {pages}</div>')
            st.button('Next', icon=':material/chevron_right:', key='grid_next', disabled=page == pages,
                      on_click=st.session_state.update, args=({'grid_page': page + 1},))
    if not docs:
        return
    with st.container(key='material_grid', horizontal=True):
        for index, doc in enumerate(docs[start:start + page_size], start):
            info = _material_info(doc)
            title = escape(info['title'])
            tools = ' · '.join(info['tools']) or 'Saved material'
            with st.container(key=f'course_material_card_{index}', border=False):
                st.html(f"""
                    <div class="material-topline">
                      <span class="material-file {info['tone']}">{info['kind']}</span>
                      <span class="material-index">{index + 1:02}</span>
                    </div>
                    <h4 class="material-title" title="{title}">{title}</h4>
                    <div class="material-tools">{tools}</div>
                """)
                if st.button('Open material →', key=f'folder_open_{doc["id"]}', use_container_width=True):
                    open_course_material(doc)


def restore_saved_paper(paper_key, saved):
    import copy
    st.session_state[paper_key] = copy.deepcopy(saved)
    for question in saved['questions']:
        answer = saved.get('answers', {}).get(question['id'])
        st.session_state[f"paper_{saved['id']}_{question['id']}"] = answer if question['type'] == 'mcq' else (answer or '')


def discard_session_paper(paper_key):
    st.session_state.pop(paper_key, None)


def _paper_sources(candidates, uid, folder_id):
    keys = {doc_id: f'paper_source_{uid}_{folder_id}_{doc_id}' for doc_id in candidates}
    if not keys:
        st.caption('No materials available. Choose another subject or add documents in Course materials.')
        return []
    for key in keys.values():
        st.session_state.setdefault(key, True)
    count = sum(st.session_state[key] for key in keys.values())
    with st.container(key='paper_selection_bar', horizontal=True, vertical_alignment='center'):
        st.html(f'<span class="paper-selected-count">{count} of {len(keys)} selected</span>')
        for label, checked in [('Select all', True), ('Clear all', False)]:
            st.button(label, key=f'paper_bulk_{checked}', disabled=count == (len(keys) if checked else 0),
                      on_click=st.session_state.update, args=(dict.fromkeys(keys.values(), checked),))
    selected = []
    with st.container(key='paper_folders', horizontal=True):
        for index, (doc_id, key) in enumerate(keys.items()):
            title = str(candidates[doc_id].get('title') or doc_id).replace('_', ' ')
            # Keep the visible filename independent of Streamlit's checkbox markup.
            with st.container(key=f'paper_tile_{index}', gap=None):
                st.html(f'<div class="paper-file" aria-hidden="true"><span class="paper-filename">{escape(title)}</span></div>')
                if st.checkbox(title, key=key, width='stretch'):
                    selected.append(doc_id)
    return selected


@st.fragment
def _paper_builder(uid, folder_id, folder_name, folder_docs, api_key):
    # Selection and question settings stay local until a paper is generated.
    paper_key = f'subject_paper_{uid}'
    candidates = {doc['id']: doc for doc in folder_docs}
    with st.container(key='paper_builder', horizontal=True, gap='medium'):
        with st.container(key='paper_materials'):
            with st.expander('Select course materials', expanded=True):
                source_ids = _paper_sources(candidates, uid, folder_id)
        with st.container(key='paper_design'):
            st.html('<h3 class="paper-design-heading">Design your paper</h3>')
            mc_col, short_col = st.columns(2)
            mcq_count = mc_col.selectbox('Multiple choice', [4, 6, 8])
            short_count = short_col.selectbox('Short answer', [2, 3, 4])
            language = st.selectbox('Paper language', ['English', 'Chinese', 'Malay'])
            st.html(f"""
                <div class="paper-blueprint">
                  <div><small>Multiple choice</small><strong>{mcq_count} questions</strong><span>2 marks each</span></div>
                  <div><small>Short answer</small><strong>{short_count} questions</strong><span>10 marks each</span></div>
                  <div><small>Total</small><strong>{mcq_count * 2 + short_count * 10} marks</strong>
                    <span>{len(source_ids)} source document{"" if len(source_ids) == 1 else "s"}</span>
                  </div>
                </div>
            """)
            if st.button('Generate mixed paper', type='primary', use_container_width=True, disabled=not source_ids or not api_key):
                try:
                    with st.spinner('Building a paper across your course materials…'):
                        progress = st.progress(0, text='Preparing questions…')
                        def show_progress(done, total, attempt):
                            text = 'Paper ready' if done == total else f'Question {done + 1} of {total}' + (f' · correcting attempt {attempt + 1}' if attempt else '')
                            progress.progress(done / total, text=text)
                        questions = library.generate_paper([candidates[x] for x in source_ids], api_key, language, mcq_count, short_count, on_progress=show_progress)
                    st.session_state[paper_key] = {'id': uuid.uuid4().hex, 'folder': folder_name, 'sources': {x: candidates[x].get('title', x) for x in source_ids}, 'questions': questions, 'answers': {}, 'grades': None}
                except Exception as exc:
                    st.error(str(exc) if isinstance(exc, ValueError) else 'Paper generation failed. Please retry; no existing work was replaced.')
                else:
                    st.rerun()
            if not api_key:
                st.info('Configure the AI API key to generate and mark papers.')


def _renew_session(uid):
    # The browser owns the Firebase session. Only request a new ID token for
    # the same account, never a password or a long-lived refresh credential.
    renewal_key = f'library_renewal_{uid}'
    request_id = st.session_state.setdefault(renewal_key, uuid.uuid4().hex)
    renew = components.declare_component('library_auth', path=str(Path(__file__).with_name('auth_component_dir')))
    result = renew(renewUid=uid, key=f'library_renew_{uid}_{request_id}')
    if result is None:
        st.info('Refreshing your sign-in…')
        st.button('Retry loading library', on_click=st.session_state.pop, args=(renewal_key, None))
        return None
    st.session_state.pop(renewal_key, None)
    if isinstance(result, dict) and result.get('uid') == uid and result.get('idToken'):
        st.session_state.user = dict(st.session_state.user, idToken=result['idToken'])
        return result['idToken']
    st.warning('Your session could not be restored. Return to the workspace and sign in again.')
    st.button('Retry loading library')
    return None


def _load_library(uid, token):
    renewing = not token or f'library_renewal_{uid}' in st.session_state
    if not renewing:
        try:
            return library.load_library(uid, token)
        except urllib.error.HTTPError as error:
            if error.code != 401:
                raise
    token = _renew_session(uid)
    if not token:
        return None
    try:
        return library.load_library(uid, token)
    except urllib.error.HTTPError as error:
        if error.code != 401:
            raise
        st.warning('Your session has expired. Return to the workspace and sign in again.')
        st.button('Retry loading library')
        return None


def render_library(api_key):
    user = st.session_state.get('user') or {}
    uid, token = user.get('uid'), user.get('idToken')
    st.button('← Back to workspace', key='library_back', on_click=navigate_to, args=('workspace',))
    st.html(LIBRARY_HERO)
    if not uid:
        st.info('Sign in to organize your saved documents.')
        return
    loaded = _load_library(uid, token)
    if loaded is None:
        return
    token = st.session_state.user['idToken']
    folders, docs, warnings = loaded
    if warnings:
        st.warning(' '.join(warnings))
        # Clicking a Streamlit button already runs both reads again.
        st.button('Retry loading library')
    folder_names = {folder['id']: folder['name'] for folder in folders or []}
    if folders is not None and 'pending_subject_folder' in st.session_state:
        requested_folder = st.session_state.pop('pending_subject_folder')
        st.session_state[f'folder_browse_{uid}'] = requested_folder if requested_folder in folder_names else ''
    with st.container(key="library_subject_zone"):
        picker, counts = st.columns([1, 1.6], vertical_alignment="center")
        if folders is None:
            folder_id = None
            folder_name = 'All documents'
            picker.markdown('**All documents**')
            folder_docs = docs or []
        else:
            folder_id = picker.selectbox('Browse subject', [''] + list(folder_names), format_func=lambda value: folder_names.get(value, 'Unfiled'), key=f'folder_browse_{uid}')
            folder_name = folder_names.get(folder_id, 'Unfiled')
            folder_docs = [doc for doc in docs or [] if doc.get('folder_id', '') == folder_id]
        counts.html(f"""
            <div class="library-counts">
              <div>{_BOOK_ICON}<strong>{len(folder_docs) if docs is not None and folders is not None else '—'}</strong><span>In this subject</span></div>
              <div>{_DOCUMENTS_ICON}<strong>{len(docs) if docs is not None else '—'}</strong><span>All documents</span></div>
              <div>{_FOLDER_ICON}<strong>{len(folders) if folders is not None else '—'}</strong><span>Folders</span></div>
            </div>
        """)
    files_tab, paper_tab = st.tabs([':material/auto_stories: Course materials', ':material/assignment: Practice paper'])
    with files_tab, st.container(key="library_materials", horizontal=True, gap="medium"):
        with st.container(key="library_manage_zone"):
            st.html('<h2 class="library-title"><span aria-hidden="true">01</span>Organize</h2>')
            with st.expander('＋ Create a subject folder', expanded=not bool(folders)):
                with st.form('create_subject_folder'):
                    name = st.text_input('Subject name', max_chars=80, placeholder='e.g. Quantum Computing')
                    if st.form_submit_button('Create folder', disabled=folders is None):
                        if name.strip().casefold() in {n.casefold() for n in folder_names.values()}:
                            st.warning('A folder with this name already exists.')
                        else:
                            try:
                                library.create_folder(uid, token, name)
                            except Exception:
                                st.error('Folder was not created. Check the name, connection and account permissions.')
                            else:
                                st.rerun()
            with st.expander('Organize documents'):
                st.caption('Move documents into the selected subject. Choose Unfiled to take them out of a folder.')
                doc_lookup = {doc['id']: doc for doc in docs or []}
                move_ids = st.multiselect('Documents to move', list(doc_lookup), format_func=lambda value: doc_lookup[value].get('title', value), key=f'move_docs_{uid}_{folder_id}', disabled=bool(warnings))
                if st.button('Move to selected folder', disabled=bool(warnings) or not move_ids):
                    try:
                        library.move_documents(uid, token, move_ids, folder_id)
                    except Exception:
                        st.error('Documents were not moved. Please retry. Their contents have not been removed.')
                    else:
                        st.rerun()
        with st.container(key="library_browse_zone"):
            st.html('<h2 class="library-title"><span aria-hidden="true">02</span>Bookshelf</h2>')
            if docs is None:
                st.caption('Documents unavailable. Retry loading the library above.')
            elif not folder_docs:
                st.info('This folder is empty. Save an analysis first, then use Organize documents to move it here.')
            search = st.text_input('Find a course material', placeholder='Search document titles…', key=f'library_search_{uid}_{folder_id}', label_visibility='collapsed', icon=':material/search:')
            query = search.strip().replace('_', ' ').casefold()
            visible_docs = [doc for doc in folder_docs if query in doc.get('title', '').replace('_', ' ').casefold()]
            shelf_view = st.radio('Material view', ['Flowing shelf', 'Card grid'], horizontal=True, key='material_view', label_visibility='collapsed')
            if folder_docs and query and (shelf_view == 'Flowing shelf' or len(visible_docs) <= GRID_PAGE_SIZE):
                st.caption(f'{len(visible_docs)} of {len(folder_docs)} materials')
            if folder_docs and not visible_docs:
                st.info('No matching titles. Try a different search.')
            if shelf_view == 'Flowing shelf' and visible_docs:
                carousel = components.declare_component('material_carousel', path=str(Path(__file__).with_name('material_carousel')))
                metadata = [_material_info(doc) for doc in visible_docs]
                event = carousel(documents=metadata, key=f'material_shelf_{uid}_{folder_id}', default=None)
                if isinstance(event, dict) and event.get('event') != st.session_state.get('material_shelf_last_event'):
                    match = next((doc for doc in visible_docs if doc['id'] == event.get('id')), None)
                    if match is not None:
                        st.session_state.material_shelf_last_event = event.get('event')
                        open_course_material(match)
            elif shelf_view == 'Card grid':
                _material_grid(visible_docs, uid, folder_id, search)
    with paper_tab, st.container(key="library_paper_zone"):
        paper_key = f'subject_paper_{uid}'
        paper = st.session_state.get(paper_key)
        heading = 'Build a paper' if not paper else ('Review your answers' if paper.get('grades') else 'Your practice paper')
        st.html(f'<h2 class="library-title"><span aria-hidden="true">✦</span>{heading}</h2>')
        with st.expander('Saved papers · Continue or review', icon=':material/history:'):
            if st.button('Load saved papers', key='load_saved_papers'):
                try:
                    st.session_state[f'saved_papers_{uid}'] = library.list_papers(uid, token)
                except Exception:
                    st.error('Could not load saved papers. Check your connection and account permissions.')
            saved_papers = st.session_state.get(f'saved_papers_{uid}', [])
            if f'saved_papers_{uid}' in st.session_state and not saved_papers:
                st.caption('No saved papers yet.')
            replace_allowed = not paper or st.checkbox('Replace the current session paper with a saved paper', key='replace_paper_allowed')
            for row in saved_papers:
                saved = row['paper']
                status = 'Marked' if saved.get('grades') else 'Draft'
                st.caption(f"{saved.get('folder', 'Subject')} · {status} · {row['updated_at'][:16].replace('T', ' ')} UTC")
                st.button('Open saved paper', key=f"restore_{saved['id']}", disabled=not replace_allowed, on_click=restore_saved_paper, args=(paper_key, saved))
        if not paper:
            _paper_builder(uid, folder_id, folder_name, folder_docs, api_key)
            return
        st.markdown(f'#### {paper["folder"]} · Practice paper')
        with st.expander('Source materials'):
            for title in paper['sources'].values():
                st.write(title)
        if not paper['grades']:
            with st.form(f'paper_form_{paper["id"]}'):
                answers = {}
                for number, question in enumerate(paper['questions'], 1):
                    kind = question['type']
                    with st.container(key=f"paper_question_{kind}_{number}", border=False):
                        label = 'MULTIPLE CHOICE · Choose one' if kind == 'mcq' else 'SHORT ANSWER · Explain in your own words'
                        st.html(f'<div class="paper-question-label"><span>Q{number:02d}</span><strong>{label}</strong><small>{question["marks"]} marks</small></div>')
                        st.markdown(f'**{number}. {question["question"]}**')
                        st.caption(f'{question["marks"]} marks · ' + ' / '.join(paper['sources'][x] for x in question['sources']))
                        key = f'paper_{paper["id"]}_{question["id"]}'
                        # Streamlit removes widget state when leaving this page.
                        # Rehydrate saved/submitted answers when returning to it.
                        if key not in st.session_state:
                            saved_answer = paper.get('answers', {}).get(question['id'])
                            st.session_state[key] = saved_answer if question['type'] == 'mcq' else (saved_answer or '')
                        if question['type'] == 'mcq':
                            answers[question['id']] = st.radio('Select one answer', question['options'], index=None, key=key)
                        else:
                            answers[question['id']] = st.text_area('Your answer', height=150, max_chars=12000, key=key)
                st.caption('Unanswered questions receive 0 marks. Short answers receive AI practice feedback, not an official grade.')
                submit = st.form_submit_button('Submit paper for marking', type='primary')
                save_draft = st.form_submit_button('Save draft to account')
            if save_draft:
                paper['answers'] = answers
                try:
                    library.save_paper(uid, token, paper)
                except Exception:
                    st.error('Draft was not saved. Your answers remain here; please retry.')
                else:
                    st.session_state.pop(f'saved_papers_{uid}', None)
                    st.success('Draft saved to your account. Open Saved papers to continue later.')

            if submit:
                paper['answers'] = answers
                try:
                    with st.spinner('Marking the complete paper…'):
                        paper['grades'] = library.grade_paper(paper['questions'], answers, api_key)
                except Exception:
                    st.error('Marking could not be completed. Your answers are retained; submit again to retry.')
                else:
                    st.rerun()
        else:
            earned = sum(row['score'] for row in paper['grades'].values())
            maximum = sum(q['marks'] for q in paper['questions'])
            st.success(f'Paper complete · {earned} / {maximum} marks')
            for number, question in enumerate(paper['questions'], 1):
                grade = paper['grades'][question['id']]
                status = '✓ Full marks' if grade['score'] == question['marks'] else ('◐ Partial credit' if grade['score'] else '↻ Review')
                with st.expander(f'{number}. {question["question"]} · {grade["score"]}/{question["marks"]} · {status}'):
                    st.write('Your answer:', paper['answers'].get(question['id']) or 'Not answered')
                    st.write('Reference answer:', question['answer'])
                    st.write(grade['feedback'])
                    if question['type'] == 'short':
                        st.caption('AI assessment · ' + question['rubric'])
            if st.button('Save marked paper to account', key='save_marked_paper'):
                try:
                    library.save_paper(uid, token, paper)
                except Exception:
                    st.error('The marked paper was not saved. Please retry or download a copy.')
                else:
                    st.session_state.pop(f'saved_papers_{uid}', None)
                    st.success('Marked paper saved to your account.')
            st.download_button('Download marked paper', json.dumps(paper, ensure_ascii=False, indent=2), file_name='marked-practice-paper.json', mime='application/json')
        with st.expander('Start a different paper'):
            discard = st.checkbox('Discard this paper and its session answers', key=f'discard_{paper["id"]}')
            st.button('Start new paper', disabled=not discard, on_click=discard_session_paper, args=(paper_key,))
