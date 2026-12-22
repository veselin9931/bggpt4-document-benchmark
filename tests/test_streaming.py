import http.server
import json
import threading

import pytest

from bgbench import streaming

PIECES = {
    "normal": ["Акт ", "." * 600, " край", " " * 250, "."],
    "dots": ["Акт "] + ["...."] * 9000,
    "spaced dots": ["Акт "] + [" ."] * 9000,
    "blanks": ["Акт "] + ["   "] * 9000,
}


class FakeServer(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, event):
        self.wfile.write(b"data: " + json.dumps(event).encode() + b"\n\n")

    def do_POST(self):
        case = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["case"]
        self.send_response(200)
        self.end_headers()
        try:
            for piece in PIECES.get(case, ["half"]):
                self.send({"choices": [{"delta": {"content": piece}}]})
            if case in PIECES:
                self.send({"choices": [{"delta": {}, "finish_reason": "stop"}]})
                self.send({"choices": [], "usage": {"completion_tokens": 5}, "timings": {}})
        except (BrokenPipeError, ConnectionResetError):
            pass  # the client left early on purpose


@pytest.fixture(scope="module")
def url():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FakeServer)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}/"
    server.shutdown()


@pytest.mark.parametrize(
    ("case", "finish"),
    [("normal", "stop"), ("dots", "char_loop"), ("spaced dots", "char_loop"), ("blanks", "blank_loop")],
)
def test_only_loops_are_stopped(url, case, finish):
    reply = streaming.complete(url, {"case": case}, streaming.LoopDetector(300, 1000))
    assert reply["finish"] == finish
    if case == "normal":
        assert reply["content"] == "".join(PIECES["normal"])


def test_an_incomplete_stream_is_an_error(url):
    with pytest.raises(RuntimeError):
        streaming.complete(url, {"case": "broken"})
