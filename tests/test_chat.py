import os
import unittest
from unittest.mock import patch
from chat import extract, missing, normalize_with_model, redact, validate_model

class ChatTests(unittest.TestCase):
    def test_local_extraction(self):
        d = extract('I need VS Code latest via Homebrew for developing the internal billing service.')
        self.assertIsNone(missing(d))
        self.assertEqual(d['software'], 'Visual Studio Code')
        self.assertEqual(d['source'], 'Homebrew')

    def test_missing_fields(self):
        self.assertEqual(missing(extract('I need Wireshark')), 'version')

    def test_no_key_no_network(self):
        with patch.dict(os.environ, {}, clear=True), patch('chat.requests.post') as post:
            normalize_with_model(extract('VS Code latest via Homebrew for developing the billing app'))
            post.assert_not_called()

    def test_model_failure_falls_back(self):
        draft = extract('VS Code latest via Homebrew for developing the billing app')
        with patch.dict(os.environ, {'OPENAI_API_KEY':'fake-test-key','OPENAI_MODEL':'test-model'}), patch('chat.requests.post', side_effect=ValueError('failure')):
            result, status = normalize_with_model(draft)
            self.assertEqual(result, draft)
            self.assertIn('unavailable', status)

    def test_model_cannot_set_identity_or_decision(self):
        with self.assertRaises(ValueError):
            validate_model({'software':'tor-browser','version':'latest','decision':'Approve','employee':'CISO'}, {'software':'tor-browser','version':'latest'})

    def test_redaction(self):
        cleaned = redact('email alex@example.com password=hunter2 sk-example-secret https://example.com/a?token=abc')
        for secret in ['alex@example.com', 'hunter2', 'sk-example-secret', '?token=abc']:
            self.assertNotIn(secret, cleaned)

    def test_model_payload_contains_only_public_identifiers(self):
        draft = extract('VS Code latest via Homebrew for secret project employee@example.com')
        with patch.dict(os.environ, {'OPENAI_API_KEY':'fake-test-key','OPENAI_MODEL':'test-model'}), patch('chat.requests.post') as post:
            post.return_value.status_code = 200
            post.return_value.content = b'{}'
            post.return_value.json.return_value = {'choices':[{'message':{'content':'{"software":"visual-studio-code","version":"latest"}'}}]}
            normalize_with_model(draft)
            payload = str(post.call_args.kwargs['json'])
            self.assertNotIn('secret project', payload)
            self.assertNotIn('employee@example.com', payload)
            self.assertNotIn('justification', payload)
