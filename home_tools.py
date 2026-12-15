"""Subject shortcuts and review queues backed by existing study data."""
from html import escape

import streamlit as st
import subject_library as library
from home_design import notebook_heading, study_guide
from navigation import navigate_to


def open_subject(folder_id):
    st.session_state['pending_subject_folder'] = folder_id
    navigate_to('library')


def mark_reviewed(deck_key, question):
    deck = st.session_state[deck_key]
    deck['again'] = [q for q in deck.get('again', []) if q != question]
    if question not in deck.setdefault('known', []):
        deck['known'].append(question)


def _render_notebook(owner, attempts, mistakes):
    # The review queue already fetched this account's history. Opening the
    # notebook should only change the view, not request the same records again.
    visible = st.session_state.get('notebook_open_for') == owner
    with st.container(key='home_notebook'):
        bar = st.container(key='notebook_bar', horizontal=True, vertical_alignment='center')
        selected = mistakes
        if visible and attempts:
            topics = sorted({str(a.get('topic', 'General')) for a in attempts})
            topic = st.selectbox('Document', ['All documents'] + topics, key='notebook_topic')
            if topic != 'All documents':
                selected = [(a, q) for a, q in mistakes if str(a.get('topic', 'General')) == topic]
        with bar:
            st.html(notebook_heading(len(selected) if attempts is not None else None))
            if visible:
                st.button('Close', icon=':material/close:', key='close_mistake_notebook',
                          on_click=st.session_state.pop, args=('notebook_open_for', None))
            else:
                st.button('Open notebook', icon=':material/menu_book:', key='open_mistake_notebook',
                          on_click=st.session_state.update, args=({'notebook_open_for': owner},))
        if not visible:
            return
        if attempts is None:
            st.warning('Could not load quiz history. Use Refresh in the review queue to try again.')
            return
        if not attempts:
            st.info('Missed questions will appear here after you complete a quiz.')
            return
        if not selected:
            st.info('No saved mistakes for this selection.')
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
    subjects, review = st.columns(2, gap='medium')
    with subjects, st.container(key='home_subject_shortcuts'):
        st.html('<div class="home-section-heading"><h3>Subjects</h3></div>')
        try:
            folders = library.list_folders(uid, token) if uid and token else []
        except Exception:
            folders = None
            st.caption('Subjects could not be loaded. Open your library to retry.')
        if folders:
            columns = st.columns(min(len(folders), 2))
            for index, folder in enumerate(folders[:4]):
                with columns[index % 2]:
                    st.button(folder['name'], icon=':material/folder:', key=f'home_subject_{folder["id"]}', on_click=open_subject, args=(folder['id'],), use_container_width=True)
        elif folders is not None:
            st.caption('Create a folder to organize your notes.')
        st.button('All subjects →', key='home_all_subjects', on_click=navigate_to, args=('library',))

    with review, st.container(key='home_review_queue'):
        st.html('<div class="home-section-heading"><h3 id="studio-review">Review queue</h3></div>')
        owner = uid or 'guest'
        cache_key = f'home_review_attempts_{owner}'
        refresh = st.button('Refresh', key='home_refresh_review', icon=':material/refresh:')
        if cache_key not in st.session_state or refresh:
            attempts, error = fetch_attempts(uid, token) if uid and token else (st.session_state.get('guest_quiz_attempts', []), None)
            st.session_state[cache_key] = None if error else attempts
        attempts = st.session_state.get(cache_key)
        mistakes = [(a, q) for a in (attempts or []) for q in a.get('answers', []) if q.get('is_correct') is False]
        cards = [(key, deck, card) for key, deck in st.session_state.items()
                 if key.startswith('knowledge_cards_v2_') and isinstance(deck, dict) and deck.get('owner') == owner
                 for card in deck.get('cards', []) if card['question'] in deck.get('again', [])]
        left, right = st.columns(2)
        with left:
            st.metric('Incorrect answers', len(mistakes) if attempts is not None else '—')
        with right:
            st.metric('Marked cards', len(cards))
        st.caption('Saved quiz mistakes and flashcards marked this session.')
        if attempts is None:
            st.caption('Quiz history could not be loaded. Refresh to try again.')
        if not mistakes and not cards and attempts is not None:
            st.caption('Nothing to review yet.')
        with st.expander('Review incorrect answers', expanded=False):
            for index, (attempt, question) in enumerate(mistakes):
                st.caption(str(attempt.get('topic', 'Quiz')))
                st.write(str(question.get('question', '')))
                if st.checkbox('Reveal answer', key=f'home_mistake_{index}'):
                    st.write(str(question.get('correct_answer', '')))
                    st.write(str(question.get('explanation', '')))
            if not mistakes:
                st.caption('No saved incorrect answers to show.' if attempts is not None else 'Refresh the review list to retry loading.')
        with st.expander('Practice marked flashcards', expanded=False):
            for index, (key, deck, card) in enumerate(cards):
                st.write(card['question'])
                revealed = st.checkbox('Show answer', key=f'home_card_reveal_{key}_{index}')
                if revealed:
                    st.write(card['answer'])
                    st.write(str(card.get('explanation', '')))
                st.button('Got it ✓', key=f'home_card_done_{key}_{index}', disabled=not revealed, on_click=mark_reviewed, args=(key, card['question']))
            if not cards:
                st.caption('Cards you mark “Practice again” will appear here.')

    _render_notebook(owner, attempts, mistakes)
    with st.container(key='home_learning_guide'):
        with st.expander('How it works & tips', icon=':material/lightbulb:', expanded=True):
            st.html(study_guide())
            with st.expander('Tips for a clearer analysis', icon=':material/tune:'):
                st.markdown("""
- Upload one topic at a time. For photos, keep the whole page upright and well lit.
- For handwritten pages, turn on **Handwritten notes** before analysis.
- Choose **Save to my library** to keep the results in your account.
                """)
