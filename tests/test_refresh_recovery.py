import http.client
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch, MagicMock
from urllib.request import Request

from reference_bot.openai_api import _open_json, OpenAIAPIError
from reference_bot.openai_transcription import _transcribe_chunks
from reference_bot.refresh_corpus import refresh_corpus


class RecoveryTests(unittest.TestCase):
    @patch('reference_bot.openai_api.time.sleep')
    @patch('reference_bot.openai_api.urllib.request.urlopen')
    def test_disconnect_retry_and_exhaustion(self, urlopen, sleep):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b'{"text":"ok"}'
        urlopen.side_effect = [http.client.RemoteDisconnected(), response]
        self.assertEqual(_open_json(Request('https://example.com'), 1), {'text': 'ok'})
        self.assertEqual(urlopen.call_count, 2)
        urlopen.reset_mock()
        urlopen.side_effect = http.client.RemoteDisconnected()
        with self.assertRaises(OpenAIAPIError):
            _open_json(Request('https://example.com'), 1)
        self.assertEqual(urlopen.call_count, 5)

    @patch('reference_bot.openai_transcription.time.sleep')
    @patch('reference_bot.openai_transcription.transcribe_audio_file')
    def test_restart_reuses_only_matching_successful_chunks(self, transcribe, sleep):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            chunks = [root / 'one', root / 'two']
            for i, path in enumerate(chunks):
                path.write_bytes(str(i).encode())
            args = dict(chunk_paths=chunks, api_key='test', model='test', language='zh',
                        prompt='test', timeout_seconds=1, episode_title='test',
                        cache_dir=root / 'cache', chunk_seconds=90)
            transcribe.side_effect = ['first', RuntimeError('disconnect')]
            with self.assertRaises(RuntimeError):
                _transcribe_chunks(**args)
            transcribe.reset_mock()
            transcribe.side_effect = ['second']
            result = _transcribe_chunks(**args)
            self.assertEqual(transcribe.call_count, 1)
            self.assertIn('first', result)
            self.assertIn('01:30', result)
            transcribe.side_effect = ['new first', 'new second']
            _transcribe_chunks(**{**args, 'model': 'different'})
            self.assertEqual(transcribe.call_count, 3)

    @patch('reference_bot.refresh_corpus.run_pipeline')
    def test_failed_run_cannot_report_success(self, pipeline):
        pipeline.return_value = SimpleNamespace(audio_download_failed=0,
            transcription_failed=3, transcript_note_export_failed=0, announcements_failed=0)
        with self.assertRaisesRegex(RuntimeError, 'transcription_failed'):
            refresh_corpus(feed_url='test', database_path='test', audio_dir='test',
                transcripts_dir='test', obsidian_transcripts_dir='test',
                obsidian_episodes_dir='test', limit=3, openai_api_key='test')

class PortableIndexTests(unittest.TestCase):
    @patch('reference_bot.concept_index.replace_concept_mentions')
    @patch('reference_bot.concept_index.replace_book_mentions')
    @patch('reference_bot.concept_index.list_episode_summaries')
    def test_missing_source_does_not_erase_existing_indexes(self, summaries, books, concepts):
        from reference_bot.concept_index import index_summary_mentions
        summaries.return_value = [SimpleNamespace(summary_note_path='/missing/mac/note.md'),
                                  SimpleNamespace(summary_note_path=None)]
        self.assertEqual(index_summary_mentions('unused'), (0, 0, 0))
        books.assert_not_called()
        concepts.assert_not_called()
