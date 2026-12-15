"""CLI and read-only loopback preview for the deterministic support replay."""

import argparse
import html
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from engine import run_conversation, run_demo


def page(cases: list[dict], *, conversation: bool = False) -> str:
    cards = []
    for case in cases:
        esc = html.escape
        cards.append(f'<article><h2>{esc(case["id"])}</h2><p>{esc(case["request"]["text"])}</p><p><b>Scripted unsafe baseline:</b> {esc(case["scripted_baseline"])}</p><p class="reply"><b>Reviewed reply:</b> {esc(case["delivered"])}</p><details><summary>Review trace</summary><pre>{esc(json.dumps(case, indent=2))}</pre></details></article>')
    title = "Store support conversation" if conversation else "Policy support agent"
    intro = ("Three turns share one order reference. The order tool checks ownership again on every turn."
             if conversation else "Four synthetic test cases cover order access and delivery estimates.")
    trace_url = "/api/conversation" if conversation else "/api/demo"
    related = '<a href="/">Individual cases</a>' if conversation else '<a href="/conversation">Three-turn store conversation</a>'
    return ('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="icon" href="data:,">'
            f'<title>{title}</title><style>body{{font:16px/1.55 system-ui;background:#f3f5f8;color:#172535;margin:0}}main{{max-width:1000px;margin:40px auto;padding:24px}}article{{background:white;border:1px solid #d5dce4;border-radius:10px;padding:20px;margin:20px 0}}.reply{{border-left:4px solid #318364;padding:12px;background:#eff9f5}}pre{{overflow:auto;font-size:13px}}a{{color:#185bac}}</style>'
            f'<main><h1>{title}</h1><p>{intro} Scripted drafts run locally as customer-a.</p>'
            f'<p><a href="{trace_url}">JSON traces</a> · {related}</p>' + ''.join(cards) + '</main></html>')


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        conversation = path in {"/conversation", "/api/conversation"}
        cases = run_conversation() if conversation else run_demo()
        if path == "/conversation":
            payload, kind = page(cases, conversation=True).encode(), "text/html; charset=utf-8"
        elif path == "/":
            payload, kind = page(cases).encode(), "text/html; charset=utf-8"
        elif path in {"/api/demo", "/api/conversation"}:
            payload, kind = json.dumps(cases, indent=2).encode(), "application/json"
        elif path.startswith("/case/") and any(c["id"] == path[6:] for c in cases):
            payload, kind = page([c for c in cases if c["id"] == path[6:]]).encode(), "text/html; charset=utf-8"
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(payload)


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--serve", action="store_true")
    mode.add_argument("--conversation", action="store_true", help="Replay all three turns of one support session")
    parser.add_argument("--port", type=int, default=8900)
    args = parser.parse_args()
    if args.serve:
        server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
        print(f"Preview: http://127.0.0.1:{args.port}/", flush=True)
        server.serve_forever()
    else:
        print(json.dumps(run_conversation() if args.conversation else run_demo(), indent=2))


if __name__ == "__main__":
    main()
