"""Streaming client for an OpenAI-compatible server, with a stop for degenerate repetition."""

import json
import urllib.request


class LoopDetector:
    """Recognises an answer that ends in endless blanks or in endless copies of one character."""

    def __init__(self, blank_limit, same_limit):
        self.blank_limit = blank_limit
        self.same_limit = same_limit
        self.blanks = 0
        self.copies = 0
        self.last = None

    def feed(self, piece):
        """Returns "blank_loop", "char_loop" or None."""
        trailing = len(piece) - len(piece.rstrip())
        self.blanks = self.blanks + trailing if trailing == len(piece) else trailing
        for character in "".join(piece.split()):  # ". . . ." counts as a run of dots
            self.copies = self.copies + 1 if character == self.last else 1
            self.last = character
        if self.blanks > self.blank_limit:
            return "blank_loop"
        if self.copies > self.same_limit:
            return "char_loop"
        return None


def _events(response):
    for raw in response:
        line = raw.decode("utf-8").strip()
        if not line.startswith("data:") or line == "data: [DONE]":
            continue
        event = json.loads(line[len("data:") :])
        if "error" in event:
            raise RuntimeError(event["error"])
        yield event


def complete(url, body, loop_detector=None, timeout=7200):
    """Sends one chat request. Leaving early closes the connection, which also stops the server."""
    payload = dict(body, stream=True, stream_options={"include_usage": True})
    request = urllib.request.Request(url, json.dumps(payload).encode(), {"Content-Type": "application/json"})
    text, finish, usage, timings = [], None, {}, {}
    with urllib.request.urlopen(request, timeout=timeout) as response:
        for event in _events(response):
            usage, timings = event.get("usage") or usage, event.get("timings") or timings
            for choice in event.get("choices", []):
                finish = choice.get("finish_reason") or finish
                piece = choice["delta"].get("content")
                if not piece:
                    continue
                text.append(piece)
                loop = loop_detector.feed(piece) if loop_detector else None
                if loop:
                    # No totals arrive after an early stop; one piece is one token without speculative decoding.
                    return {"content": "".join(text), "finish": loop, "tokens": len(text), "timings": {}}
    if not finish or not usage:
        raise RuntimeError("the stream ended before the answer was complete")
    return {"content": "".join(text), "finish": finish, "tokens": usage["completion_tokens"], "timings": timings}
