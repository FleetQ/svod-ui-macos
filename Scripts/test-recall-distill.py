#!/usr/bin/env python3
"""Tests for what Scripts/recall-distill.sh hands to the model.

    python3 Scripts/test-recall-distill.py

A fake engine and a fake `claude`; nothing touches a real engine, vault or model.
"""
import json
import os
import shutil
import stat
import subprocess
import tempfile
import threading
import unittest
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent


class DistillTest(unittest.TestCase):
    def distill(self, files):
        """Runs the job over `files` (path → content); returns every file `claude` could read, joined, or None."""
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)

        class Engine(BaseHTTPRequestHandler):
            def do_GET(self):
                url = urllib.parse.urlparse(self.path)
                q = dict(urllib.parse.parse_qsl(url.query))
                body = {"/ready": {}, "/api/v1/settings": {"vaultPath": str(tmp / "vault")},
                        "/api/v1/memory/sessions": [{"path": p, "project": "p", "bytes": 1} for p in files],
                        "/api/v1/file": {"content": files.get(q.get("path"), "")}}[url.path]
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps(body).encode())

            def log_message(self, *_):
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), Engine)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)

        project = tmp / "project"
        (project / "Scripts").mkdir(parents=True)
        (project / ".claude/hooks").mkdir(parents=True)
        for name in ("recall-distill.sh", "svod_private.py"):
            shutil.copy(SCRIPTS / name, project / "Scripts" / name)
        (project / ".claude/hooks/recall-distill-prompt.md").write_text("prompt")
        seen = tmp / "seen"
        claude = tmp / "claude"
        claude.write_text(f'#!/bin/sh\ncat .recall-work.*/batch.json .recall-work.*/sessions/* > "{seen}"\n')
        claude.chmod(claude.stat().st_mode | stat.S_IXUSR)
        env = {"HOME": str(tmp), "PATH": os.environ["PATH"], "SVOD_UI_DIR": str(project), "CLAUDE_BIN": str(claude),
               "SVOD_ENGINE": f"http://127.0.0.1:{server.server_port}", "RECALL_DISTILL_TIMEOUT": "5"}
        subprocess.run(["bash", str(project / "Scripts/recall-distill.sh")], env=env, check=True, timeout=30,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return seen.read_text() if seen.exists() else None

    def test_private_sessions_and_spans_never_reach_the_model(self):
        seen = self.distill({"messy/a.md": "---\ntype: session\n---\nPUBLIC <private>SPAN-SECRET</private> TAIL",
                             "messy/b.md": "---\ntype: session\nPrivate: true\n---\nNOTE-SECRET"})
        self.assertIn("PUBLIC", seen)
        self.assertIn("TAIL", seen)
        self.assertNotIn("SECRET", seen)
        self.assertNotIn("messy/b.md", seen)

    def test_claude_is_not_started_when_every_session_is_private(self):
        self.assertIsNone(self.distill({"messy/b.md": "---\nprivate: true\n---\nNOTE-SECRET"}))


if __name__ == "__main__":
    unittest.main()
