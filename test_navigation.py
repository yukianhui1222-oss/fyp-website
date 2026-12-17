"""Exercise real navigation buttons with isolated offline service fixtures."""
import os
os.environ['NAV_TEST_DELAY'] = '0'
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock, patch
from streamlit.testing.v1 import AppTest

class NavigationTests(unittest.TestCase):
    def setUp(self):
        # The standalone browser fixture installs module-level offline services.
        # Restore them after each test so other suites exercise real functions.
        import subject_library
        import summarizer
        names = {
            subject_library: ['list_folders', 'list_saved_documents', 'list_papers', 'generate_paper', 'grade_paper', 'save_paper'],
            summarizer: ['generate_quiz', 'generate_flashcards'],
        }
        self.original_services = {(module, name): getattr(module, name) for module, fields in names.items() for name in fields}
        self.addCleanup(self.restore_services)
        self.app = AppTest.from_file(str(Path(__file__).with_name('navigation_preview.py')), default_timeout=25)
        self.app.secrets['GEMINI_API_KEY'] = 'offline-navigation-test'
        self.app.run()
        self.assertRoute('home')

    def restore_services(self):
        for (module, name), value in self.original_services.items():
            setattr(module, name, value)

    def assertRoute(self, route):
        self.assertFalse(self.app.exception, [e.message for e in self.app.exception])
        # Incorrect-answer feedback is intentional, not an application failure.
        unexpected_errors = [e.value for e in self.app.error
                             if not (route == 'quiz' and e.value.startswith('**Incorrect.**'))]
        self.assertFalse(unexpected_errors, unexpected_errors)
        self.assertEqual(self.app.session_state['_rendered_page_route'], route)
        # A route marker is emitted before rendering the page, excluding all old views.
        html = '\n'.join(e.proto.body for e in self.app.get('html'))
        self.assertIn(f':not(.st-key-page_view_{route})', html)

    def click(self, key, route=None):
        self.app.button(key=key).click().run()
        self.assertFalse(self.app.exception, [e.message for e in self.app.exception])
        if route:
            self.assertRoute(route)

    def open_results(self):
        self.click('resume_saved_0', 'results')

    def test_rail_shortcuts(self):
        self.click('rail_subjects', 'library')
        self.click('library_back', 'home')
        self.click('rail_ranking', 'leaderboard')
        self.click('lbl_back_home_btn', 'home')
        self.click('toggle_navigation', 'home')
        self.click('rail_subjects', 'library')

    def test_memory_match_returns_to_workspace(self):
        self.click('rail_game', 'game')
        self.click('game_back', 'home')
        self.open_results()
        document_id = self.app.session_state['ocr_results']['id']
        self.click('toggle_navigation', 'results')
        self.click('rail_game', 'game')
        self.click('game_back', 'results')
        self.assertEqual(self.app.session_state['ocr_results']['id'], document_id)
        self.assertTrue(self.app.session_state['nav_expanded'])

    def test_leaderboard_ranks_and_relative_xp(self):
        def rankings():
            return next(e.proto.body for e in self.app.get('html') if '<table class="lb-table"' in e.proto.body)

        users = [
            dict(user_id='navigation-user' if i == 1 else str(i), username=name,
                 total_points=points, completed_quizzes=1, last_updated='2026-09-09T00:00:00Z')
            for i, (name, points) in enumerate([('Alex', 785), ('A & B', 420), ('Sam', 100), ('Kai', 0)])
        ]
        self.app.session_state['_preview_ranks'] = users
        self.click('rail_ranking', 'leaderboard')
        table = rankings()
        self.assertEqual(table.count('class="lb-current-row"'), 1)
        self.assertIn('A &amp; B</span><span class="lb-you">You</span>', table)
        self.assertIn('lb-place-2">2</span>', table)
        self.assertIn('#04', table)
        self.assertIn('<meter min="0" max="785" value="420"', table)
        self.assertEqual(table.count('<meter '), 3)

        self.app.session_state['_preview_ranks'] = [dict(user, total_points=0) for user in users]
        self.app.run()
        self.assertRoute('leaderboard')
        self.assertNotIn('<meter ', rankings())

    def test_home_documents_and_settings_popovers(self):
        def popover(label):
            return next(p for p in self.app.get('popover') if p.proto.popover.label == label)

        def settings_html():
            return '\n'.join(e.proto.body for e in popover('Settings').get('html'))

        documents = popover('Documents')
        self.assertEqual(documents.button(key='load_doc_navigation-doc').label, 'Navigation sample notes')
        self.assertIsNotNone(documents.button(key='del_doc_navigation-doc'))
        initial = settings_html()
        self.assertIn('Chinese', initial)
        self.assertRegex(initial, r'\b1\s*/\s*20 docs\b')
        self.assertRegex(initial, r'\bOff\b')

        self.app.selectbox(key='main_summary_target_lang').set_value('Malay')
        self.app.toggle(key='handwritten_note_mode').set_value(True).run()
        self.assertRoute('home')
        updated = settings_html()
        self.assertIn('Malay', updated)
        self.assertRegex(updated, r'\bOn\b')

    def test_dashboard_library_totals_and_actions(self):
        from home_design import dashboard
        docs = [{'translation': 'Notes', 'mindmap_trans': 'Map'}, {'mindmap_eng': 'Map'}, {}]
        landing = dashboard('<Ada> Example', docs, False)
        self.assertIn('&lt;Ada&gt;', landing)
        for label, count in [('Documents', 3), ('Translations', 1), ('Mind maps', 2)]:
            self.assertIn(f'<span>{label}</span><strong>{count}</strong>', landing)
        self.assertIn('href="#studio-recent"', landing)
        self.assertNotIn('href="#studio-recent"', dashboard('', docs, False, processing=True))
        reader = dashboard('', None, True)
        self.assertEqual(reader.count('<strong>—</strong>'), 3)
        self.assertIn('href="#document-workspace"', reader)
        self.assertNotIn('href="#studio-review"', reader)

    def test_analyze_retry_after_empty_scan(self):
        # Keep the Streamlit widgets and reruns real. Only the file and external
        # services are substituted so the test needs no model or credentials.
        upload = BytesIO(b"offline lecture")
        upload.name = 'Lecture 1.pdf'
        upload.size = len(upload.getvalue())
        ocr = Mock()
        ocr.extract_text_from_image.side_effect = ['', 'Sample notes']
        with patch('streamlit.file_uploader', return_value=upload), \
             patch.dict('sys.modules', {'ocr_engine': ocr}), \
             patch('summarizer.summarize_text', return_value='## Notes\nA short summary'), \
             patch('summarizer.translate_text', return_value='Translation'), \
             patch('summarizer.generate_mindmap', return_value='# Notes'):
            self.app.selectbox(key='main_summary_target_lang').set_value('Malay')
            self.app.toggle(key='handwritten_note_mode').set_value(True).run()
            self.click('main_start_analysis_btn', 'home')
            self.assertTrue(any('No text detected' in w.value for w in self.app.warning))
            self.assertFalse(self.app.button(key='main_start_analysis_btn').disabled)
            self.click('main_start_analysis_btn', 'results')
            self.assertTrue(ocr.extract_text_from_image.call_args.kwargs['handwritten_mode'])
            self.assertEqual(self.app.session_state['ocr_results']['filename'], 'Lecture 1')
            self.assertEqual(self.app.tabs[1].label, 'Malay translation')
            self.click('main_clear_results_btn', 'home')

    def test_home_library_profile_leaderboard_round_trips(self):
        for _ in range(2):
            self.click('open_subject_library', 'library')
            self.click('library_back', 'home')
            self.click('nav_edit_profile_btn', 'profile')
            self.click('profile_cancel_btn', 'home')
            self.click('nav_leaderboard_btn', 'leaderboard')
            self.click('lbl_back_home_btn', 'home')
            self.click('toggle_navigation', 'home')
            self.click('toggle_navigation', 'home')

    def test_profile_save_reopen_and_remove_photo(self):
        self.click('nav_edit_profile_btn', 'profile')
        self.app.text_input(key='profile_display_name').set_value('  Ada Lee  ')
        self.app.text_input(key='profile_phone').set_value('+60123456789')
        self.app.selectbox(key='profile_role').set_value('Student')
        self.app.selectbox(key='profile_gender').set_value('Female')
        self.app.text_input(key='profile_birth_date').set_value('2001-04-20')
        self.app.text_area(key='profile_bio').set_value('  Studying biology.  ')
        self.click('profile_preset_1', 'profile')
        avatar = self.app.session_state['temp_avatar']
        self.assertTrue(avatar.startswith('data:image/'))
        self.click('profile_save_btn', 'home')
        saved = self.app.session_state['user_profile']
        expected = dict(uid='navigation-user', name='Ada Lee', phone='+60123456789',
                        role='Student', gender='Female', birth_date='2001-04-20',
                        bio='Studying biology.', avatar=avatar)
        self.assertEqual({key: saved[key] for key in expected}, expected)
        self.click('nav_edit_profile_btn', 'profile')
        self.assertEqual(self.app.text_input(key='profile_display_name').value, 'Ada Lee')
        self.assertEqual(self.app.session_state['temp_avatar'], avatar)
        self.click('remove_avatar_btn', 'profile')
        self.click('profile_save_btn', 'home')
        self.assertEqual(self.app.session_state['user_profile']['avatar'], '')

    def test_profile_cancel_discards_draft(self):
        self.click('nav_edit_profile_btn', 'profile')
        self.app.text_input(key='profile_display_name').set_value('Draft name')
        self.click('profile_preset_2', 'profile')
        self.assertTrue(self.app.session_state['temp_avatar'])
        self.click('profile_preset_0', 'profile')
        self.assertEqual(self.app.session_state['temp_avatar'], '')
        self.click('profile_preset_5', 'profile')
        self.click('profile_cancel_btn', 'home')
        self.click('nav_edit_profile_btn', 'profile')
        self.assertEqual(self.app.text_input(key='profile_display_name').value, 'Navigation Tester')
        self.assertEqual(self.app.session_state['temp_avatar'], '')

    def test_profile_rejects_blank_name(self):
        self.click('nav_edit_profile_btn', 'profile')
        self.app.text_input(key='profile_display_name').set_value('   ')
        self.click('profile_save_btn')
        self.assertTrue(any('name' in error.value.lower() for error in self.app.error))
        self.assertEqual(self.app.session_state['user_profile']['name'], 'Navigation Tester')
        self.click('profile_cancel_btn', 'home')

    def test_profile_failed_save_keeps_draft_and_document(self):
        from profile_design import render_profile_editor

        self.open_results()
        self.click('nav_edit_profile_btn', 'profile')
        self.app.text_input(key='profile_display_name').set_value('Ada <Lee>')
        self.click('profile_preset_3', 'profile')
        photo = self.app.session_state['temp_avatar']
        preview = '\n'.join(e.proto.body for e in self.app.get('html'))
        self.assertIn('Ada &lt;Lee&gt;', preview)
        self.assertIn('50%', preview)
        save = Mock(return_value=(False, 'Unable to save'))
        with patch('profile_design.render_profile_editor',
                   side_effect=lambda _, process: render_profile_editor(save, process)):
            self.click('profile_save_btn')
        self.assertTrue(any('Unable to save' in e.value for e in self.app.error))
        self.assertEqual(save.call_args.kwargs['avatar'], photo)
        self.assertEqual(self.app.session_state['user_profile']['name'], 'Navigation Tester')
        self.assertEqual(self.app.text_input(key='profile_display_name').value, 'Ada <Lee>')
        self.assertEqual(self.app.session_state['temp_avatar'], photo)
        self.click('profile_save_btn', 'results')
        self.assertEqual(self.app.session_state['user_profile']['name'], 'Ada <Lee>')

    def test_summary_outline_matches_visible_sections(self):
        self.open_results()
        doc = self.app.session_state['ocr_results']
        doc['summary'] = 'Introduction\n\n## A & B\n\n```python\n# Example\n```\n\n### Review\n- End'
        self.app.run()
        self.assertRoute('results')
        html = '\n'.join(e.proto.body for e in self.app.get('html'))
        self.assertIn('A &amp; B', html)
        self.assertEqual(html.count('href="#summary-section-'), 2)
        for n in range(2):
            self.assertIn(f'id="summary-section-{n}"', html)
        self.assertIn('Introduction', [e.value for e in self.app.markdown])
        self.assertTrue(any('# Example' in e.value for e in self.app.markdown))

        doc['summary'] = 'Plain summary without headings.'
        self.app.run()
        self.assertRoute('results')
        self.assertIn(doc['summary'], [e.value for e in self.app.markdown])
        self.assertFalse(any('href="#summary-section-' in e.proto.body for e in self.app.get('html')))

    def test_result_headers_and_translation_controls(self):
        self.open_results()
        for tab, tool in zip(self.app.tabs, ['notes', 'translation', 'maps', 'practice']):
            html = ''.join(e.proto.body for e in tab.get('html'))
            self.assertIn(f'class="result-hero result-{tool}"', html)
        html = ''.join(e.proto.body for e in self.app.tabs[1].get('html'))
        self.assertIn('Chinese <em>translation</em>', html)
        self.assertIn('href="#translation-section-0"', html)
        self.assertIn('id="translation-section-0"', html)
        self.assertNotIn('id="summary-section-0"', html)

        self.app.toggle(key='translation_compare').set_value(True).run()
        self.assertRoute('results')
        comparison = '\n'.join(m.value for m in self.app.tabs[1].markdown)
        self.assertIn('## Photosynthesis', comparison)
        self.assertIn('## 光合作用', comparison)
        self.app.radio(key='mindmap_lang_selection').set_value('English').run()
        self.app.toggle(key='large_mindmap_view').set_value(True).run()
        self.assertRoute('results')
        self.assertTrue(any('# Plants' in c.value for c in self.app.tabs[2].code))

    def test_results_round_trips_and_document_entries(self):
        self.click('load_doc_navigation-doc', 'results')
        rendered = '\n'.join(e.value for e in self.app.markdown)
        self.assertNotIn('A LITTLE CURIOSITY GOES A LONG WAY', rendered)
        self.assertIn('Document workspace', rendered)
        html = '\n'.join(e.proto.body for e in self.app.get('html'))
        self.assertIn('glass-home-hero', html)
        self.assertIn('dashboard-overview', html)
        self.assertIn('Upload your notes', html)

        for entry, back, route in [('open_subject_library', 'library_back', 'library'), ('nav_edit_profile_btn', 'profile_cancel_btn', 'profile'), ('nav_leaderboard_btn', 'lbl_back_home_btn', 'leaderboard')]:
            self.click(entry, route)
            self.click(back, 'results')
        self.click('open_subject_library', 'library')
        next(r for r in self.app.radio if r.label == 'Material view').set_value('Card grid').run()
        self.click('folder_open_navigation-doc', 'results')
        self.click('main_clear_results_btn', 'home')
        self.open_results()
        self.click('nav_edit_profile_btn', 'profile')
        self.click('profile_save_btn', 'results')

    def test_quiz_hub_flashcards_and_record(self):
        self.open_results()
        self.assertEqual([t.label for t in self.app.tabs], ['Summary', 'Chinese translation', 'Mind map', 'Quiz'])
        self.assertEqual([s.value for s in self.app.selectbox if s.label in ('Difficulty', 'Time limit', 'Translation')],
                         ['Medium', 'No Limit', 'Chinese'])
        self.click('quiz_activity_Flashcards', 'results')
        self.click('generate_flashcards', 'results')
        before = self.app.button(key='knowledge_card_face').label
        self.click('knowledge_card_face', 'results')
        self.assertNotEqual(before, self.app.button(key='knowledge_card_face').label)
        for key in ['card_known', 'flashcard_next', 'flashcard_previous', 'flashcard_shuffle', 'quiz_activity_Study record']:
            self.click(key, 'results')
        record = next(e.proto.body for e in self.app.get('html') if 'class="practice-stats"' in e.proto.body)
        self.assertIn('<dt>Attempts</dt><dd>1</dd>', record)
        self.assertIn('<dt>Accuracy</dt><dd>50%</dd>', record)
        self.click('quiz_activity_Flashcards', 'results')
        self.assertTrue(self.app.button(key='knowledge_card_face'))
        self.click('quiz_activity_Quiz', 'results')
        self.assertTrue(self.app.button(key='generate_quiz_action_btn'))

    def test_study_record_empty_and_mixed_quiz_lengths(self):
        from home_design import study_record
        self.assertIn('Complete a quiz', study_record([]))
        self.assertIn('load attempts', study_record([], unavailable=True))
        result = study_record([dict(score=1, total_questions=2, xp_earned=10),
                               dict(score=2, total_questions=3, xp_earned=20)])
        self.assertIn('<dd>60%</dd>', result)
        self.assertIn('<dd>30</dd>', result)

    def test_quiz_answer_next_previous_navigator_review_exit(self):
        self.open_results()
        self.click('generate_quiz_action_btn', 'quiz')
        next(r for r in self.app.radio if r.label == 'Options').set_value(self.app.session_state['quiz_data'][0]['correct_answer']).run()
        self.click('submit_answer_action_btn', 'quiz')
        self.assertTrue(self.app.button(key='next_quiz_action_btn'))
        self.assertEqual(self.app.radio(key='radio_q_0').value, self.app.session_state['user_ans_0'])
        self.assertTrue(any('1 / 2 answered' in e.proto.body for e in self.app.get('html')))
        self.click('next_quiz_action_btn', 'quiz')
        self.assertTrue(any('What absorbs light?' in m.value for m in self.app.markdown))
        self.click('prev_quiz_action_btn', 'quiz')
        self.assertTrue(any('What do plants convert?' in m.value for m in self.app.markdown))
        self.click('nav_q_1', 'quiz')
        self.assertTrue(any('What absorbs light?' in m.value for m in self.app.markdown))
        next(r for r in self.app.radio if r.label == 'Options').set_value(self.app.session_state['quiz_data'][1]['correct_answer']).run()
        self.click('submit_answer_action_btn', 'quiz')
        self.click('finish_quiz_action_btn', 'quiz')
        self.click('review_final_btn', 'quiz')
        self.assertTrue(any('Review your answers' in e.proto.body for e in self.app.get('html')))
        self.click('next_quiz_action_btn', 'quiz')
        self.click('finish_quiz_action_btn', 'results')
        self.click('generate_quiz_action_btn', 'quiz')
        self.click('exit_quiz_action_btn', 'results')
        self.click('generate_quiz_action_btn', 'quiz')
        self.app.session_state['quiz_finished'] = True
        self.app.run()
        self.click('ret_doc_final_btn', 'results')

    def test_quiz_tutor_updates_current_question_once(self):
        self.open_results()
        self.click('generate_quiz_action_btn', 'quiz')
        answer = self.app.session_state['quiz_data'][0]['correct_answer']
        self.app.radio(key='radio_q_0').set_value(answer).run()
        self.click('submit_answer_action_btn', 'quiz')
        with patch('summarizer.generate_chat_response', return_value='Offline explanation') as tutor:
            self.click('tutor_deep_dive_0', 'quiz')
            self.assertTrue(any(m.value == 'Offline explanation' for m in self.app.markdown))
            self.assertEqual(self.app.session_state['user_ans_0'], answer)
            self.click('next_quiz_action_btn', 'quiz')
            self.assertFalse(any(m.value == 'Offline explanation' for m in self.app.markdown))
            tutor.assert_called_once()

    def test_quiz_timeout_finishes_current_attempt(self):
        self.open_results()
        self.click('generate_quiz_action_btn', 'quiz')
        answer = self.app.session_state['quiz_data'][0]['correct_answer']
        self.app.radio(key='radio_q_0').set_value(answer).run()
        # A previous completed attempt must not suppress saving this one.
        self.app.session_state['quiz_attempt_saved'] = True
        self.app.session_state['xp_earned_this_run'] = 999
        self.app.session_state['quiz_time_limit_minutes'] = 5
        self.app.session_state['quiz_timer_start'] = 1
        self.app.run()
        self.assertRoute('quiz')
        self.assertTrue(self.app.session_state['quiz_finished'])
        self.assertEqual(self.app.session_state['user_ans_0'], answer)
        self.assertEqual(self.app.session_state['user_ans_1'], '')
        self.assertEqual(self.app.session_state['xp_earned_this_run'], 15)
        self.click('ret_doc_final_btn', 'results')

    def test_history_review_retry_and_resume(self):
        self.open_results()
        self.click('quiz_activity_Study record', 'results')
        self.click('rev_att_previous-attempt', 'quiz')
        self.assertEqual(self.app.session_state['user_ans_0'], 'Stone')
        self.click('exit_quiz_action_btn', 'results')
        self.click('ret_att_previous-attempt', 'quiz')
        self.assertTrue(self.app.session_state['is_retry'])
        self.click('exit_quiz_action_btn', 'results')
        self.click('quiz_activity_Quiz', 'results')
        self.click('generate_quiz_action_btn', 'quiz')
        self.app.session_state['quiz_mode_active'] = False
        self.app.run()
        self.click('resume_quiz_btn', 'quiz')
        self.app.session_state['quiz_mode_active'] = False
        self.app.run()
        self.click('discard_quiz_btn', 'results')
        self.assertFalse(self.app.session_state['quiz_data'])

    def test_mixed_paper_generate_save_return_restore_grade(self):
        self.click('open_subject_library', 'library')
        next(b for b in self.app.button if b.label == 'Generate mixed paper').click().run()
        self.assertRoute('library')
        paper = self.app.session_state['subject_paper_navigation-user']
        paper_id = paper['id']
        next(r for r in self.app.radio if r.label == 'Select one answer').set_value('Light')
        next(b for b in self.app.button if b.label == 'Save draft to account').click().run()
        self.click('library_back', 'home')
        self.click('open_subject_library', 'library')
        self.assertEqual(next(r for r in self.app.radio if r.label == 'Select one answer').value, 'Light')
        self.app.checkbox(key='discard_' + paper_id).check().run()
        next(b for b in self.app.button if b.label == 'Start new paper').click().run()
        self.click('load_saved_papers', 'library')
        self.click('restore_' + paper_id, 'library')
        self.assertEqual(next(r for r in self.app.radio if r.label == 'Select one answer').value, 'Light')
        next(b for b in self.app.button if b.label == 'Submit paper for marking').click().run()
        self.assertRoute('library')
        self.assertIsNotNone(self.app.session_state['subject_paper_navigation-user']['grades'])
        self.click('save_marked_paper', 'library')
        self.click('library_back', 'home')

    def test_logout(self):
        self.click('nav_logout_button', 'login')
        self.assertIsNone(self.app.session_state['user'])

    def test_home_subject_and_review_queue(self):
        self.click('home_subject_biology', 'library')
        self.assertEqual(self.app.selectbox(key='folder_browse_navigation-user').value, 'biology')
        self.click('library_back', 'home')
        self.assertEqual(self.app.tabs[0].label, 'Mistakes · 2')
        self.open_results()
        self.click('quiz_activity_Flashcards', 'results')
        self.click('generate_flashcards', 'results')
        self.click('knowledge_card_face', 'results')
        self.click('card_again', 'results')
        self.click('main_clear_results_btn', 'home')
        self.assertEqual(self.app.tabs[1].label, 'Flashcards · 1')
        next(c for c in self.app.checkbox if c.label == 'Show answer').check().run()
        next(b for b in self.app.button if b.label == 'Got it ✓').click().run()
        self.assertEqual(self.app.tabs[1].label, 'Flashcards · 0')
        self.app.session_state['home_review_attempts_navigation-user'] = None
        self.app.run()
        self.assertEqual(self.app.tabs[0].label, 'Mistakes · —')
        self.click('home_refresh_review', 'home')
        self.assertEqual(self.app.tabs[0].label, 'Mistakes · 2')

    def test_review_queue_pages_through_77_mistakes(self):
        answers = [dict(question=f'Question {n}', correct_answer=f'Answer {n}', is_correct=False)
                   for n in range(1, 78)]
        self.app.session_state['home_review_attempts_navigation-user'] = [dict(topic='Biology', answers=answers)]
        self.app.run()

        def check_page(n):
            self.assertEqual(self.app.selectbox(key='review_mistakes_page').value, n)
            self.assertEqual(self.app.button(key='review_mistakes_prev').disabled, n == 1)
            self.assertEqual(self.app.button(key='review_mistakes_next').disabled, n == 77)
            self.assertIn(f'Question {n}', [m.value for m in self.app.markdown])
            reveals = [c for c in self.app.checkbox if c.label == 'Reveal answer']
            self.assertEqual(len(reveals), 1)
            self.assertFalse(reveals[0].value)
            return reveals[0]

        check_page(1).check().run()
        self.assertIn('Answer 1', [m.value for m in self.app.markdown])
        self.click('review_mistakes_next', 'home')
        check_page(2)
        self.assertNotIn('Answer 1', [m.value for m in self.app.markdown])
        self.assertNotIn('Answer 2', [m.value for m in self.app.markdown])
        self.app.selectbox(key='review_mistakes_page').set_value(77).run()
        check_page(77)
        self.click('review_mistakes_prev', 'home')
        check_page(76)

    def test_review_filter_and_last_marked_card(self):
        key = 'home_review_attempts_navigation-user'
        self.app.session_state[key] = self.app.session_state[key] + [
            dict(topic='Math', answers=[dict(question='What is 2 + 2?', is_correct=False)])]
        deck = 'knowledge_cards_v2_local'
        self.app.session_state[deck] = dict(owner='navigation-user', again=['One', 'Two'],
            cards=[dict(question='One', answer='First'), dict(question='Two', answer='Second')])
        self.app.run()
        self.click('review_mistakes_next', 'home')
        self.app.selectbox(key='review_topic').set_value('Math').run()
        self.assertEqual(self.app.selectbox(key='review_mistakes_page').value, 1)
        self.assertTrue(self.app.button(key='review_mistakes_next').disabled)
        self.assertIn('What is 2 + 2?', [m.value for m in self.app.markdown])
        self.click('review_cards_next', 'home')
        self.click('open_mistake_notebook', 'home')
        self.click('close_mistake_notebook', 'home')
        self.assertEqual(self.app.selectbox(key='review_topic').value, 'Math')
        self.assertEqual(self.app.selectbox(key='review_cards_page').value, 2)
        next(c for c in self.app.checkbox if c.label == 'Show answer').check().run()
        next(b for b in self.app.button if b.label == 'Got it ✓').click().run()
        self.assertRoute('home')
        self.assertEqual(self.app.selectbox(key='review_cards_page').value, 1)
        self.assertEqual(self.app.session_state[deck]['again'], ['One'])
        self.assertFalse(next(c for c in self.app.checkbox if c.label == 'Show answer').value)
        self.assertEqual(self.app.selectbox(key='review_topic').value, 'Math')

    def test_mistake_notebook_filter_reveal_and_reopen(self):
        def notebook_visible():
            return any(s.key == 'notebook_topic' for s in self.app.selectbox)

        self.assertFalse(notebook_visible())
        self.assertFalse(any('questions to review' in e.proto.body for e in self.app.get('html')))
        self.click('review_mistakes_next', 'home')
        self.click('open_mistake_notebook', 'home')
        self.assertFalse(any(s.key == 'review_mistakes_page' for s in self.app.selectbox))
        self.assertEqual(self.app.selectbox(key='notebook_topic').value, 'All documents')
        # Add a second document so filtering must remove a visible mistake.
        attempts = self.app.session_state['home_review_attempts_navigation-user']
        other = dict(topic='Geography', answers=[dict(question='Capital of Italy?', is_correct=False)])
        self.app.session_state['home_review_attempts_navigation-user'] = attempts + [other]
        self.app.run()
        self.assertIn('Geography', self.app.selectbox(key='notebook_topic').options)
        self.app.selectbox(key='notebook_topic').set_value('Navigation sample notes').run()
        self.assertEqual(sum(c.label == 'Reveal answer & explanation' for c in self.app.checkbox), 2)
        self.assertTrue(any('2 questions to review' in e.proto.body for e in self.app.get('html')))
        self.assertNotIn('Plants use light energy.', [m.value for m in self.app.markdown])
        self.app.checkbox(key='notebook_reveal_Navigation sample notes_0').check().run()
        self.assertIn('Light', [s.value for s in self.app.success])
        self.assertIn('Plants use light energy.', [m.value for m in self.app.markdown])
        self.click('close_mistake_notebook', 'home')
        self.assertFalse(notebook_visible())
        self.assertEqual(self.app.selectbox(key='review_mistakes_page').value, 2)
        self.click('open_mistake_notebook', 'home')
        self.assertTrue(notebook_visible())

    def test_navigation_css_is_owned(self):
        for name in ['app.py', 'ui_theme.css']:
            source = Path(__file__).with_name(name).read_text(encoding='utf-8')
            self.assertNotIn('div[data-testid="stHorizontalBlock"]:has(.documind-nav-brand)', source)

if __name__ == '__main__':
    unittest.main()
