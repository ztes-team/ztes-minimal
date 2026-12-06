"""A control for the diagnoses of llm-organize: an OpenAI-compatible endpoint that answers every
diagnosis with random sets of cities instead of a language model's.

The same machinery as with a model (the request, the K sets of the answer, the memo, STALL and CALLS)
with the knowledge of a model taken away: the difference between an arm with a model and the same
arm with this endpoint is what the model adds. Half of the sets are cities drawn at random, half a
random stretch of consecutive cities of the stuck tour, each of 3 to R cities: the two classic
destroy operators of large neighbourhood search.

The answer depends only on the request and a seed of the run (both seed the draw), so a continued
run, a replay and any schedule see the same answers, and runs with different seeds are repetitions.
It says in every answer (the field "model") that it is not a language model.
"""
import hashlib
import json
import random
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MODEL = "random sets: a control, not a language model"


def answer(text, seed="", k=6):
    """K lines "probability [set]" for the diagnosis in text: the stuck tour and R are read from it."""
    m = re.search(r"The stuck tour, of length \d+: \[([\d, ]+)\]", text)
    r = re.search(r"at most (\d+)", text)
    if not m or not r:
        return ""
    tour = [int(x) for x in m.group(1).split(",")]
    big = int(r.group(1))
    rng = random.Random(hashlib.sha256((seed + "\n" + text).encode("utf8")).hexdigest())
    lines = []
    for j in range(k):
        size = rng.randint(3, big)
        if j % 2 == 0:
            out = rng.sample(tour[1:], size)
        else:
            start = rng.randint(1, len(tour) - size)
            out = tour[start:start + size]
        lines.append(f"{1 / k:.2f} {json.dumps(out)}")
    return "\n".join(lines)


class RandomSets:
    """The endpoint on 127.0.0.1, in a thread."""

    def __init__(self, seed="", port=0):
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                out = json.dumps({"model": MODEL, "usage": {"total_tokens": 0},
                                  "choices": [{"message": {"role": "assistant",
                                                           "content": answer(body["messages"][-1]["content"], seed)}}]}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(out)))
                self.end_headers()
                self.wfile.write(out)

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}/v1"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
