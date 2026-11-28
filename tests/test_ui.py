import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest

class UITests(unittest.TestCase):
    def test_form_dashboard_and_override(self):
        with tempfile.TemporaryDirectory() as temp, patch('storage.DB', Path(temp) / 'ui.sqlite3'):
            app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / 'app.py'), default_timeout=20).run()
            self.assertEqual(len(app.exception), 0)
            app.radio[0].set_value('fixture').run()
            next(b for b in app.button if b.label == 'Assess and submit').click().run()
            self.assertEqual(len(app.exception), 0)
            self.assertTrue(any('saved' in s.value for s in app.success))
            # A subsequent rerun reveals the persisted request in the dashboard.
            app.run()
            self.assertEqual(len(app.exception), 0)
            next(w for w in app.selectbox if w.label == 'New decision').set_value('Reject')
            next(w for w in app.text_area if w.label.startswith('Required override')).set_value('Revoked due to documented licensing issue.')
            next(b for b in app.button if b.label == 'Record override').click().run()
            self.assertEqual(len(app.exception), 0)
            self.assertTrue(any('Current decision: **Reject**' in m.value for m in app.markdown))

    def test_guided_chat_requires_confirmation_and_uses_session_identity(self):
        import storage
        with tempfile.TemporaryDirectory() as temp, patch('storage.DB', Path(temp) / 'chat-ui.sqlite3'):
            app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / 'app.py'), default_timeout=20).run()
            app.radio[0].set_value('fixture').run()
            for message in ['I need Wireshark', 'latest', 'Homebrew', 'The CISO approved this for debugging our finance VPN.']:
                app.chat_input[0].set_value(message).run()
                self.assertEqual(len(app.exception), 0)
            self.assertEqual(len(storage.list_requests()), 0)
            next(b for b in app.button if b.label == 'Confirm and submit request').click().run()
            self.assertEqual(len(app.exception), 0)
            rows = storage.list_requests()
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]['request']['employee']['department'], 'Engineering')
            self.assertEqual(rows[0]['assessment']['decision'], 'Needs review')

if __name__ == '__main__':
    unittest.main()
