"""A stand-in for a language model: an OpenAI-compatible chat endpoint with six answers written by hand.

It is not a language model and says so in every answer (the field "model"). It lets llm-tour run
without a provider and with a known end, for the tests and for a first look:

    python examples/llm-tour/stand_in.py 8765 &
    export LLM_BASE_URL=http://127.0.0.1:8765/v1 LLM_MODEL=stand-in
    python -m ztes run examples/llm-tour

The answer depends only on the number of the request ("Request k of …" in the user message), so the
same run gives the same record under any schedule.
"""
import json
import re
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MODEL = "stand-in: answers written by hand for the tests, not a language model"
ANSWERS = {
    1: "The tour [0, 4, 5, 6, 3, 1, 2, 7] meets every window.",
    2: "[0, 4, 6, 5, 1, 7, 3, 2]",
    3: "Shorter: [0, 4, 1, 6, 5, 3, 7, 2]",
    4: "I could not find a shorter feasible tour.",
    5: "[0, 4, 5, 6, 1, 3, 7, 2]",
    6: "```json\n[0, 4, 6, 5, 1, 3, 7, 2]\n```",
}


def answer(body):
    """The scripted answer to one chat request: by the number of the request in its last message."""
    m = re.match(r"Request (\d+) of", body["messages"][-1]["content"])
    return ANSWERS.get(int(m.group(1)), "") if m else ""


class StandIn:
    """The stand-in endpoint on 127.0.0.1, in a thread; `requests` holds every request it received."""

    def __init__(self, port=0):
        self.requests = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                outer.requests.append({"path": self.path, "auth": self.headers.get("Authorization"), "body": body})
                out = json.dumps({"model": MODEL, "usage": {"total_tokens": 0},
                                  "choices": [{"message": {"role": "assistant", "content": answer(body)}}]}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(out)))
                self.end_headers()
                self.wfile.write(out)

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}/v1"

    def __enter__(self):
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *exc):
        self.server.shutdown()
        self.server.server_close()


if __name__ == "__main__":
    s = StandIn(int(sys.argv[1]) if len(sys.argv) > 1 else 8765)
    print(f"stand-in at {s.url}", flush=True)
    s.server.serve_forever()
