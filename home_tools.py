"""Subject shortcuts and review queues backed by existing study data."""
from html import escape

import streamlit as st
import subject_library as library
from home_design import empty_subjects, study_guide
from navigation import navigate_to


def open_subject(folder_id):
    st.session_state['pending_subject_folder'] = folder_id
    navigate_to('library')


def mark_reviewed(deck_key, question):
    deck = st.session_state[deck_key]
    deck['again'] = [q for q in deck.get('again', []) if q != question]
    if question not in deck.setdefault('known', []):
        deck['known'].append(question)


def _review_page(kind, total):
    """One-based picker and arrows share one position per queue."""
    prefix = f'review_{kind}'
    key = f'{prefix}_page'
    page = min(st.session_state.get(key, 1), total)
    if st.session_state.get(key, 1) > total:
        st.session_state[key] = page
    with st.container(key=f'{prefix}_pager', horizontal=True, vertical_alignment='center'):
        st.button('Previous', icon=':material/chevron_left:', key=f'{prefix}_prev',
                  disabled=page == 1, on_click=st.session_state.update, args=({key: page - 1},))
        position = st.selectbox('Jump to question' if kind == 'mistakes' else 'Jump to card',
                                range(1, total + 1), format_func=lambda n: f'{n} / {total}',
                                key=key, label_visibility='collapsed')
        st.button('Next', icon=':material/chevron_right:', key=f'{prefix}_next',
                  disabled=page == total, on_click=st.session_state.update, args=({key: page + 1},))
    return position - 1


def _review_question(item, key, *, flashcard=False):
    st.write(str(item.get('question', '')))
    revealed = st.checkbox('Show answer' if flashcard else 'Reveal answer', key=key)
    if revealed:
        with st.container(key=f'{key}_solution'):
            st.write(str(item.get('answer' if flashcard else 'correct_answer', '')))
            if item.get('explanation'):
                st.write(str(item['explanation']))
    return revealed


def _toggle_notebook(owner, opening):
    # Streamlit drops widgets that aren't rendered. Retain the queue position
    # while the notebook takes its place, including the document filter.
    if opening:
        st.session_state.notebook_open_for = owner
        st.session_state.notebook_return = {
            key: st.session_state[key]
            for key in ('review_topic', 'review_mistakes_page', 'review_cards_page')
            if st.session_state.get(key) is not None
        }
    else:
        st.session_state.pop('notebook_open_for', None)
        st.session_state.update(st.session_state.pop('notebook_return', {}))


@st.fragment
def _review_queue(uid, token, fetch_attempts):
    owner = uid or 'guest'
    visible = st.session_state.get('notebook_open_for') == owner
    with st.container(key='review_header', horizontal=True, vertical_alignment='center'):
        heading = 'Mistake notebook' if visible else 'Review queue'
        st.html(f'<div class="home-section-heading"><h3 id="studio-review">{heading}</h3></div>')
        refresh = st.button('Refresh', key='home_refresh_review', icon=':material/refresh:')
        if visible:
            st.button('Close notebook', key='close_mistake_notebook', icon=':material/close:',
                      on_click=_toggle_notebook, args=(owner, False))
        else:
            st.button('Open notebook →', key='open_mistake_notebook',
                      on_click=_toggle_notebook, args=(owner, True))

    cache_key = f'home_review_attempts_{owner}'
    if cache_key not in st.session_state or refresh:
        attempts, error = fetch_attempts(uid, token) if uid and token else (st.session_state.get('guest_quiz_attempts', []), None)
        st.session_state[cache_key] = None if error else attempts
    attempts = st.session_state[cache_key]
    mistakes = [(a, q) for a in (attempts or []) for q in a.get('answers', []) if q.get('is_correct') is False]
    if visible:
        _render_notebook(attempts, mistakes)
    else:
        _review_pages(owner, mistakes, attempts is None)


def _review_pages(owner, mistakes, unavailable):
    cards = [(key, card) for key, deck in sorted(st.session_state.items())
             if key.startswith('knowledge_cards_v2_') and isinstance(deck, dict) and deck.get('owner') == owner
             for card in deck.get('cards', []) if card['question'] in deck.get('again', [])]
    count = '—' if unavailable else len(mistakes)
    errors, marked = st.tabs([f'Mistakes · {count}', f'Flashcards · {len(cards)}'])
    with errors:
        if unavailable:
            st.caption('Quiz history could not be loaded. Refresh to try again.')
        elif not mistakes:
            st.caption('No saved incorrect answers to review.')
        else:
            topics = sorted({str(a.get('topic', 'Quiz')) for a, _ in mistakes})
            selected = mistakes
            with st.container(key='review_controls'):
                if len(topics) > 1:
                    if st.session_state.get('review_topic') is not None and st.session_state.review_topic not in topics:
                        st.session_state.pop('review_topic', None)
                    topic = st.selectbox('Filter by document', [None] + topics, key='review_topic',
                                         format_func=lambda value: 'All documents' if value is None else value,
                                         placeholder='All documents', label_visibility='collapsed', on_change=st.session_state.pop,
                                         args=('review_mistakes_page', None))
                    if topic is not None:
                        selected = [(a, q) for a, q in mistakes if str(a.get('topic', 'Quiz')) == topic]
                index = _review_page('mistakes', len(selected))
            attempt, question = selected[index]
            source = escape(str(attempt.get('topic', 'Quiz')))
            wrapped_source = source.replace('_', '_<wbr>')
            with st.container(key='review_question'):
                st.html(f'<div class="review-source" title="{source}">{wrapped_source}</div>')
                identity = (owner, attempt.get('attempt_id'), source, question.get('question'))
                _review_question(question, f'home_mistake_{index}_{hash(identity)}')
    with marked:
        if not cards:
            st.caption('Cards you mark “Practice again” will appear here.')
        else:
            index = _review_page('cards', len(cards))
            key, card = cards[index]
            identity = f"{key}_{hash(card['question'])}_{index}"
            with st.container(key='review_flashcard'):
                revealed = _review_question(card, f'home_card_reveal_{identity}', flashcard=True)
                st.button('Got it ✓', key=f'home_card_done_{identity}', disabled=not revealed,
                          on_click=mark_reviewed, args=(key, card['question']))


def _render_notebook(attempts, mistakes):
    if attempts is None:
        st.warning('Could not load quiz history. Use Refresh to try again.')
        return
    if not attempts:
        st.info('Missed questions will appear here after you complete a quiz.')
        return
    topics = sorted({str(a.get('topic', 'General')) for a in attempts})
    topic = st.selectbox('Document', ['All documents'] + topics, key='notebook_topic')
    selected = mistakes if topic == 'All documents' else [
        (a, q) for a, q in mistakes if str(a.get('topic', 'General')) == topic
    ]
    if not selected:
        st.info('No saved mistakes for this selection.')
        return
    count = len(selected)
    st.html(f'<div class="review-source">{count} {"question" if count == 1 else "questions"} to review</div>')
    with st.container(key='home_notebook', height=440 if count > 3 else 'content', border=False):
        for index, (attempt, answer) in enumerate(selected):
            with st.container(key=f'notebook_item_{index}'):
                title = escape(str(attempt.get('topic', 'General')))
                response = escape(str(answer.get('user_answer') or 'Not answered'))
                st.html(f'<div class="notebook-source"><b>{index + 1:02}</b>{title}</div>')
                st.markdown(str(answer.get('question', '')))
                st.html(f'<div class="notebook-answer">Your answer <strong>{response}</strong></div>')
                if st.checkbox('Reveal answer & explanation', key=f'notebook_reveal_{topic}_{index}'):
                    st.success(str(answer.get('correct_answer', '')))
                    st.markdown(str(answer.get('explanation', '')))


def render_home_tools(uid, token, fetch_attempts):
    tools = st.container(key='home_study_tools', horizontal=True)
    with tools.container(key='home_review_queue'):
        _review_queue(uid, token, fetch_attempts)

    with tools.container(key='home_subject_shortcuts'):
        st.html('<div class="home-section-heading"><h3>Subjects</h3></div>')
        try:
            folders = library.list_folders(uid, token) if uid and token else []
        except Exception:
            folders = None
            st.caption('Subjects could not be loaded. Open your library to retry.')
        if folders:
            for folder in folders[:4]:
                st.button(folder['name'], icon=':material/folder:', key=f'home_subject_{folder["id"]}', on_click=open_subject, args=(folder['id'],), use_container_width=True)
        elif folders is not None:
            st.html(empty_subjects())
        st.button('All subjects →', key='home_all_subjects', on_click=navigate_to, args=('library',))

    with st.container(key='home_learning_guide'):
        with st.expander('How it works & tips', icon=':material/lightbulb:', expanded=False):
            st.html(study_guide())
            with st.expander('Tips for a clearer analysis', icon=':material/tune:'):
                st.markdown("""
- Upload one topic at a time. For photos, keep the whole page upright and well lit.
- For handwritten pages, turn on **Handwritten notes** before analysis.
- Choose **Save to my library** to keep the results in your account.
                """)
