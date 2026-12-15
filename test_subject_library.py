"""Offline tests for folder writes, paper validation and full submission flow."""
import copy
import unittest
from io import BytesIO
from urllib.error import HTTPError
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
import subject_library as lib

QUESTIONS = [
    {'id': 'q1', 'type': 'mcq', 'question': 'Choose A', 'options': ['A', 'B', 'C', 'D'], 'answer': 'A', 'sources': ['d1'], 'marks': 2},
    {'id': 'q2', 'type': 'short', 'question': 'Explain B', 'answer': 'B explained', 'rubric': 'Explanation: 10 marks', 'sources': ['d2'], 'marks': 10},
]

class LibraryTests(unittest.TestCase):
    def library_app(self):
        return AppTest.from_string("""
import streamlit as st
from subject_library_ui import render_library
st.session_state.setdefault('user', {'uid': 'test', 'idToken': 'original'})
render_library('offline-key')
""", default_timeout=25)

    def test_paper_folder_selection_only_generates_from_checked_documents(self):
        docs = [dict(id=str(i), title=f'Lesson_{i}', summary='Notes') for i in range(14)]
        with patch.object(lib, 'list_folders', return_value=[]), \
                patch.object(lib, 'list_saved_documents', return_value=docs), \
                patch.object(lib, 'generate_paper', return_value=[dict(q, sources=['13']) for q in QUESTIONS]) as generate:
            app = self.library_app().run()
            self.assertEqual(sum(c.value for c in app.checkbox), 14)
            next(b for b in app.button if b.label == 'Clear all').click().run()
            self.assertFalse(any(c.value for c in app.checkbox))
            self.assertTrue(next(b for b in app.button if b.label == 'Generate mixed paper').disabled)
            next(b for b in app.button if b.label == 'Select all').click().run()
            self.assertEqual(sum(c.value for c in app.checkbox), 14)
            next(b for b in app.button if b.label == 'Clear all').click().run()
            app.checkbox(key='paper_source_test__13').check().run()
            self.assertFalse(app.exception)
            generate.assert_not_called()
            next(b for b in app.button if b.label == 'Generate mixed paper').click().run()
            self.assertFalse(app.exception)
            self.assertEqual(generate.call_args.args[0], [docs[13]])
            self.assertEqual(app.session_state['subject_paper_test']['sources'], {'13': 'Lesson_13'})

    def test_folder_denied_still_shows_filed_documents_then_retry_recovers(self):
        denied = HTTPError('offline', 403, 'Private error', {}, None)
        doc = dict(id='d1', title='Lecture 1', folder_id='physics')
        with patch.object(lib, 'list_folders', side_effect=[denied, [dict(id='physics', name='Physics')]]), \
                patch.object(lib, 'list_saved_documents', return_value=[doc]):
            app = self.library_app()
            app.session_state['pending_subject_folder'] = 'physics'
            app.session_state['material_view'] = 'Card grid'
            app.run()
            self.assertFalse(app.exception)
            self.assertIn('403', app.warning[0].value)
            self.assertNotIn('Private error', app.warning[0].value)
            self.assertTrue(app.button(key='folder_open_d1'))
            self.assertTrue(next(b for b in app.button if b.label == 'Move to selected folder').disabled)
            next(b for b in app.button if b.label == 'Retry loading library').click().run()
            self.assertFalse(app.exception)
            self.assertFalse(app.warning)
            self.assertEqual(app.selectbox(key='folder_browse_test').value, 'physics')

    def test_grid_paging_filter_and_folder_change(self):
        docs = [dict(id=str(i), title=f'Lesson_{i}') for i in range(1, 15)]
        docs.append(dict(id='other', title='Physics', folder_id='f'))
        with patch.object(lib, 'list_folders', return_value=[dict(id='f', name='Physics')]), \
                patch.object(lib, 'list_saved_documents', return_value=docs):
            app = self.library_app()
            app.session_state['material_view'] = 'Card grid'
            app.run()

            def visible_ids():
                self.assertFalse(app.exception)
                return [b.key.split('folder_open_')[1] for b in app.button if (b.key or '').startswith('folder_open_')]

            self.assertEqual(visible_ids(), ['1', '2', '3', '4', '5', '6'])
            self.assertTrue(app.button(key='grid_prev').disabled)
            app.button(key='grid_next').click().run()
            self.assertEqual(visible_ids(), ['7', '8', '9', '10', '11', '12'])
            app.button(key='grid_next').click().run()
            self.assertEqual(visible_ids(), ['13', '14'])
            self.assertTrue(app.button(key='grid_next').disabled)
            app.button(key='grid_prev').click().run()
            app.text_input(key='library_search_test_').set_value('Lesson 14').run()
            self.assertEqual(visible_ids(), ['14'])
            self.assertFalse(any(b.key == 'grid_next' for b in app.button))
            app.text_input(key='library_search_test_').set_value('').run()
            self.assertEqual(visible_ids()[0], '1')
            app.button(key='grid_next').click().run()
            app.selectbox(key='folder_browse_test').select('f').run()
            self.assertEqual(visible_ids(), ['other'])

    def test_documents_timeout_preserves_folders_and_paper(self):
        with patch.object(lib, 'list_folders', return_value=[dict(id='f', name='Physics')]), \
                patch.object(lib, 'list_saved_documents', side_effect=TimeoutError):
            app = self.library_app()
            app.session_state['subject_paper_test'] = dict(id='draft', folder='Physics', sources={'d1':'A', 'd2':'B'},
                questions=QUESTIONS, answers={'q2':'My notes'}, grades=None)
            app.run()
            self.assertFalse(app.exception)
            self.assertIn('Documents', app.warning[0].value)
            self.assertIn('Physics', app.selectbox(key='folder_browse_test').options)
            self.assertEqual(app.text_area[0].value, 'My notes')
            self.assertFalse(any('empty' in notice.value for notice in app.info))

    def test_expired_session_renews_for_same_owner_only(self):
        expired = HTTPError('offline', 401, 'Expired', {}, None)
        with patch.object(lib, 'list_folders', side_effect=[expired, [], expired]), \
                patch.object(lib, 'list_saved_documents', return_value=[]) as docs, \
                patch('subject_library_ui.components.declare_component') as component:
            component.return_value.side_effect = [None, dict(uid='test', idToken='renewed'), dict(uid='other', idToken='wrong')]
            app = self.library_app().run()
            self.assertIn('Refreshing', app.info[0].value)
            app.run()
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state.user['idToken'], 'renewed')
            docs.assert_called_once_with('test', 'renewed')
            app.run()
            self.assertFalse(app.exception)
            self.assertTrue(app.warning)
            self.assertEqual(app.session_state.user['idToken'], 'renewed')
            self.assertEqual(docs.call_count, 1)

    def test_retry_only_transient_reads(self):
        with patch('subject_library.time.sleep'), patch('subject_library.urllib.request.urlopen',
                side_effect=[TimeoutError(), BytesIO(b'{}'), TimeoutError()]) as request:
            self.assertEqual(lib.list_folders('u', 'token'), [])
            self.assertEqual(request.call_count, 2)
            with self.assertRaises(TimeoutError):
                lib.create_folder('u', 'token', 'Physics')
            self.assertEqual(request.call_count, 3)

    def test_move_is_atomic_and_preserves_content(self):
        with patch.object(lib, 'request_json') as request:
            lib.move_documents('u', 'token', ['d1', 'd2'], 'f')
            writes = request.call_args.args[3]['writes']
            self.assertEqual(len(writes), 2)
            self.assertEqual(writes[0]['updateMask']['fieldPaths'], ['folder_id'])
            self.assertEqual(writes[0]['currentDocument'], {'exists': True})
            self.assertEqual(writes[0]['update']['fields'], {'folder_id': {'stringValue': 'f'}})

    def test_pagination(self):
        with patch.object(lib, 'request_json', side_effect=[{'documents': [{'name': 'x/d1', 'fields': {}}], 'nextPageToken': 'a+b'}, {'documents': [{'name': 'x/d2', 'fields': {}}]}]) as request:
            self.assertEqual(len(lib.list_saved_documents('u', 't')), 2)
            self.assertIn('pageToken=a%2Bb', request.call_args.args[0])

    def test_paper_rejects_missing_sources_and_invalid_options(self):
        self.assertEqual(len(lib.validate_paper({'questions': copy.deepcopy(QUESTIONS)}, {'d1','d2'}, 1, 1)), 2)
        invalid = copy.deepcopy(QUESTIONS)
        invalid[1]['sources'] = ['d1']
        with self.assertRaises(ValueError):
            lib.validate_paper({'questions': invalid}, {'d1','d2'}, 1, 1)
        invalid = copy.deepcopy(QUESTIONS)
        invalid[0]['answer'] = 'E'
        with self.assertRaises(ValueError):
            lib.validate_paper({'questions': invalid}, {'d1','d2'}, 1, 1)

    def test_generation_repairs_only_invalid_question(self):
        import json
        from types import SimpleNamespace
        mcq = dict(QUESTIONS[0], answer='A')
        short = QUESTIONS[1]
        with patch('summarizer._get_model_name', return_value='test'), patch('summarizer.genai.GenerativeModel') as model, patch('summarizer._generate_with_retry', side_effect=[SimpleNamespace(text='{"questions": []}'), SimpleNamespace(text=json.dumps(mcq)), SimpleNamespace(text=json.dumps(short))]) as generate:
            result = lib.generate_paper([{'id':'long-file-name-1','summary':'A'}, {'id':'long-file-name-2','summary':'B'}], 'key', 'English', 1, 1)
            self.assertEqual(len(result), 2)
            self.assertEqual(generate.call_count, 3)
            self.assertEqual(result[0]['sources'], ['long-file-name-1'])
            self.assertEqual(result[1]['sources'], ['long-file-name-2'])
            self.assertEqual(result[1]['id'], 'q2')
            self.assertIn('response_schema', model.call_args.kwargs['generation_config'])

    def test_generation_covers_more_documents_than_questions(self):
        import json
        from types import SimpleNamespace
        docs = [{'id':str(i), 'summary':'Course text'} for i in range(5)]
        with patch('summarizer._get_model_name', return_value='test'), patch('summarizer.genai.GenerativeModel'), patch('summarizer._generate_with_retry', side_effect=[SimpleNamespace(text=json.dumps(q)) for q in QUESTIONS]):
            questions = lib.generate_paper(docs, 'key', 'English', 1, 1)
            self.assertEqual(set(x for q in questions for x in q['sources']), {d['id'] for d in docs})

    def test_real_sdk_accepts_both_question_schemas(self):
        # Keep the real SDK constructor: mocking it previously hid incompatible fields.
        import json
        from types import SimpleNamespace
        with patch('summarizer._get_model_name', return_value='gemini-2.5-flash'), patch('summarizer._generate_with_retry', side_effect=[SimpleNamespace(text=json.dumps(q)) for q in QUESTIONS]):
            questions = lib.generate_paper([{'id':'d1','summary':'A'}, {'id':'d2','summary':'B'}], 'offline-key', 'English', 1, 1)
            self.assertEqual([q['type'] for q in questions], ['mcq', 'short'])

    def test_generation_stops_after_three_invalid_responses(self):
        from types import SimpleNamespace
        with patch('summarizer._get_model_name', return_value='test'), patch('summarizer.genai.GenerativeModel'), patch('summarizer._generate_with_retry', return_value=SimpleNamespace(text='{"questions": []}')) as generate:
            with self.assertRaises(ValueError):
                lib.generate_paper([{'id':'d1','summary':'A'}], 'key', 'English', 1, 1)
            self.assertEqual(generate.call_count, 3)

    def test_draft_save_and_restore_answers(self):
        paper = {'id':'savedtest', 'folder':'Physics', 'sources':{'d1':'Lecture 1','d2':'Lecture 2'}, 'questions':copy.deepcopy(QUESTIONS), 'answers':{}, 'grades':None}
        source = "import streamlit as st\nfrom subject_library_ui import render_library\nst.session_state.user={'uid':'test','idToken':'token'}\nrender_library('key')"
        with patch.object(lib, 'list_folders', return_value=[]), patch.object(lib, 'list_saved_documents', return_value=[]), patch.object(lib, 'save_paper') as save:
            app = AppTest.from_string(source, default_timeout=25)
            app.session_state['subject_paper_test'] = paper
            app.run()
            next(r for r in app.radio if r.label == 'Select one answer').set_value('B')
            app.text_area[0].set_value('Draft explanation')
            next(b for b in app.button if b.label == 'Save draft to account').click().run()
            self.assertFalse(app.exception)
            snapshot = copy.deepcopy(save.call_args.args[2])
            self.assertEqual(snapshot['answers']['q2'], 'Draft explanation')
            self.assertIsNone(snapshot['grades'])
            with patch.object(lib, 'list_papers', return_value=[{'paper':snapshot, 'updated_at':'2026-09-20T00:00:00Z'}]):
                other = AppTest.from_string(source, default_timeout=25).run()
                other.button(key='load_saved_papers').click().run()
                other.button(key='restore_savedtest').click().run()
                self.assertFalse(other.exception)
                self.assertEqual(next(r for r in other.radio if r.label == 'Select one answer').value, 'B')
                self.assertEqual(other.text_area[0].value, 'Draft explanation')

    def test_blank_answers_score_zero_without_ai(self):
        self.assertEqual(sum(x['score'] for x in lib.grade_paper(QUESTIONS, {}, '').values()), 0)

    def test_ui_generate_submit_retry_and_grade(self):
        source = '''
import streamlit as st
from subject_library_ui import render_library
st.session_state.user = {'uid':'test', 'idToken':'token'}
render_library('test-key')
'''
        docs = [{'id':'d1','title':'Lecture 1','summary':'A','folder_id':'f'}, {'id':'d2','title':'Lecture 2','summary':'B','folder_id':'f'}]
        with patch.object(lib, 'list_folders', return_value=[{'id':'f','name':'Physics'}]), patch.object(lib, 'list_saved_documents', return_value=docs), patch.object(lib, 'generate_paper', return_value=copy.deepcopy(QUESTIONS)), patch.object(lib, 'grade_paper', side_effect=[ValueError('temporary'), {'q1':{'score':2,'feedback':'Correct'},'q2':{'score':8,'feedback':'More detail needed'}}]):
            app = AppTest.from_string(source, default_timeout=25).run()
            app.selectbox(key='folder_browse_test').select('f').run()
            next(b for b in app.button if b.label == 'Generate mixed paper').click().run()
            self.assertFalse(app.exception)
            next(r for r in app.radio if r.label == 'Select one answer').set_value('A')
            app.text_area[0].set_value('My explanation')
            next(b for b in app.button if b.label == 'Submit paper for marking').click().run()
            self.assertEqual(app.text_area[0].value, 'My explanation')
            self.assertIsNone(app.session_state['subject_paper_test']['grades'])
            next(b for b in app.button if b.label == 'Submit paper for marking').click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state['subject_paper_test']['grades']['q2']['score'], 8)
            self.assertTrue(any('10 / 12' in item.value for item in app.success))

if __name__ == '__main__':
    unittest.main()
