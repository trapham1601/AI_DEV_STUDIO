import json
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch

from orchestrator import InferenceTimeout, Model, http, read_config
from pathlib import Path


class _OllamaFixture(BaseHTTPRequestHandler):
    mode = 'ok'

    def log_message(self, *args):
        pass

    def do_POST(self):
        self.send_response(200)
        self.send_header('Content-Type', 'application/x-ndjson')
        self.end_headers()
        first = {'message': {'content': '{"actions":[]'}, 'done': False}
        self.wfile.write((json.dumps(first) + '\n').encode('utf-8'))
        self.wfile.flush()
        if self.mode == 'timeout':
            time.sleep(0.35)
            return
        second = {'message': {'content': ',"status":"done","summary":"ok"}'}, 'done': True, 'done_reason': 'stop', 'eval_count': 4}
        self.wfile.write((json.dumps(second) + '\n').encode('utf-8'))
        self.wfile.flush()


class InferenceTests(unittest.TestCase):
    def server(self, mode):
        _OllamaFixture.mode = mode
        server = ThreadingHTTPServer(('127.0.0.1', 0), _OllamaFixture)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.shutdown)
        self.addCleanup(server.server_close)
        return server

    def test_stream_aggregates_json_and_emits_progress(self):
        server = self.server('ok')
        progress = []
        result = http(server.server_port, '/api/chat', {'stream': True}, timeout=2, stream=True, idle_timeout=.2, on_event=progress.append)
        self.assertEqual(result['message']['content'], '{"actions":[],"status":"done","summary":"ok"}')
        self.assertEqual(result['done_reason'], 'stop')
        self.assertTrue(progress)
        self.assertEqual(progress[-1]['tokens'], 4)

    def test_stream_idle_timeout_is_not_success_and_keeps_partial(self):
        server = self.server('timeout')
        with self.assertRaises(InferenceTimeout) as raised:
            http(server.server_port, '/api/chat', {'stream': True}, timeout=2, stream=True, idle_timeout=.05)
        self.assertIn('actions', raised.exception.partial)

    def test_model_calls_ollama_in_streaming_mode(self):
        config = read_config(Path(__file__).resolve().parent.parent / 'config.json')
        model = Model(config, 11434)
        with patch('orchestrator.http', return_value={'message': {'content': '{"actions":[],"status":"done","summary":"ok"}'}}) as call:
            result = model.call('architect', 'Return {"actions":[],"status":"done"}', '{}')
        self.assertEqual(result['status'], 'done')
        self.assertTrue(call.call_args.kwargs['stream'])
        self.assertEqual(call.call_args.kwargs['timeout'], 420)


if __name__ == '__main__':
    unittest.main()
