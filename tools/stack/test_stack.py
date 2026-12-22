"""Offline tests for the orchestrator's HTTP safety and contract checks."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
import unittest

import stack


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def do_GET(self):
        if self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", "/destination")
            self.end_headers()
        elif self.path == "/destination":
            self.server.redirect_followed = True
            self.send_response(200)
            self.end_headers()
        elif self.path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(b'{"status":"ok","service":"golfdb-developer-api"}')
        elif self.path == "/denied":
            self.send_response(401)
            self.end_headers()
        else:
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b'<html><div id="root"></div></html>')


class StackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.server.redirect_followed = False
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def test_verified_health(self):
        self.assertTrue(stack.exact_json(stack.request(self.url + "/health"), stack.HEALTH))

    def test_reject_html_for_json_and_readiness(self):
        result = stack.request(self.url + "/fallback")
        self.assertTrue(stack.html_root(result))
        self.assertFalse(stack.exact_json(result, stack.HEALTH))
        self.assertFalse(stack.readiness_status(result))

    def test_denial_requires_auth_status(self):
        self.assertTrue(stack.denied(stack.request(self.url + "/denied")))
        self.assertFalse(stack.denied((503, "application/json", b"")))

    def test_no_redirect_with_token(self):
        self.assertEqual(stack.request(self.url + "/redirect", "dummy-token")[0], 302)
        self.assertFalse(self.server.redirect_followed)

    def test_wrong_service_and_malformed_payload(self):
        for body in (b'{"status":"ok","service":"wrong"}', b'{invalid', b'null'):
            self.assertFalse(stack.exact_json((200, "application/json", body), stack.HEALTH))

    def test_wait_fails_on_wrong_response(self):
        with self.assertRaises(stack.StackError):
            stack.wait_check("bad", self.url + "/fallback", stack.denied, timeout=0)

    def test_wait_fails_when_child_exits(self):
        class Exited:
            def poll(self):
                return 1
        with self.assertRaisesRegex(stack.StackError, "exited"):
            stack.wait_check("bad", self.url + "/health", stack.html_root, children=[("worker", Exited())])


if __name__ == "__main__":
    unittest.main()
