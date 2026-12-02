#!/usr/bin/env python3
"""A stub chat server that records the first request body opencode sends (system prompt + tool schemas) and answers 'ok'.
  python3 capture_stub.py PORT OUTFILE   (then point opencode at it; used by fast/forks/capture_opencode.sh)"""
import http.server, json, sys
PORT, OUT = int(sys.argv[1]), sys.argv[2]
class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"
    def log_message(self, *a): pass
    def do_GET(self):
        b = json.dumps({"object": "list", "data": []}).encode(); self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        try:
            d = json.loads(body)
            if d.get("messages") and len(d.get("tools", [])) > 0:
                open(OUT, "w").write(json.dumps(d))
        except Exception:
            pass
        ch = lambda delta, fin=None: "data: " + json.dumps({"id": "x", "object": "chat.completion.chunk", "model": "stub", "choices": [{"index": 0, "delta": delta, "finish_reason": fin}]}) + "\n\n"
        self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers()
        self.wfile.write((ch({"role": "assistant", "content": "ok"}) + ch({}, "stop") + "data: [DONE]\n\n").encode()); self.wfile.flush()
http.server.ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
