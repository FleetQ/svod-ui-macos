#!/usr/bin/env python3
"""Tests for Scripts/svod_private.py.

    python3 Scripts/test-svod-private.py
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from svod_private import is_private_note  # noqa: E402


def note(*block, nl="\n", bom=""):
    return bom + nl.join(["---", "type: session", *block, "endedAt: 1", "---", "body"])


class PrivateNoteTest(unittest.TestCase):
    def test_every_spelling_the_engine_calls_private(self):
        for block in ("private: true", "Private: true", "PRIVATE: Yes", "private : on", '"Private": "true"', "private: '1'",
                      "private: true # mine", "  private: true", "private: true\u00a0", "private: true\u3000",
                      "note: a\u2028private: true", "note: a\u0085private: true", "note: a\rprivate: true",
                      "private:\n  true", "private: # mine\n  true", "private: |\n  true", "private: >-\n  true",
                      "private: !!bool true", "private: &p true", "p: &p true\nprivate: *p", "!!str private: true",
                      "&k private: true", "? private\n: true", "note: &k private\n*k : true", '"priv\\u0061te": true',
                      'private: "tru\\x65"', "x: {a: 1, private: true}", "<<: {private: true}", "\ufeffprivate: true",
                      "pr\u0131vate: true", "title: a: b: [broken\nPrivate: true"):
            self.assertTrue(is_private_note(note(*block.split("\n"))), repr(block))
        for block in ("{type: session, private: true}", "{type: session,\nendedAt: 5, private: true}",
                      "{type: session,\ndistilled: false, Private: yes}", '{type: session,\nendedAt: 5, "priv\\u0061te": true}',
                      "{type: session,\ntitle: \"x\", 'private': 'on'}", "{\ntype: session, private: true, endedAt: 5}",
                      "type: session\n<<: {\nx: 1, private: true}", "{type: session,\na: 1, b: &k private,\n*k : true}",
                      "x: [\na: 1, b: &k private]\n*k : true"):
            self.assertTrue(is_private_note(f"---\n{block}\n---\nbody"), repr(block))
        self.assertTrue(is_private_note(note("Private: true", nl="\r\n")))
        self.assertTrue(is_private_note(note("Private: true", bom="\ufeff")))

    def test_ordinary_sessions_are_not_skipped(self):
        for line in ("private: false", "Private: no", "private: 0", '"private": "off"', "project: github.com/x/private-notes",
                     "title: the private key", "not-private: true", "privateer: true", "cwd: C:\\private\\x",
                     "distilled: false", "bytes: 12", "empty:"):
            self.assertFalse(is_private_note(note(line)), line)
        self.assertFalse(is_private_note(note("private: false", nl="\r\n")))
        self.assertFalse(is_private_note("no block\nprivate: true"))
        self.assertFalse(is_private_note("---\ntype: session\n---\nprivate: true"))


if __name__ == "__main__":
    unittest.main()
