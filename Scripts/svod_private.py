"""Whether a session note is marked private, for the jobs that send session text to a model.

The engine decides with a YAML parser (MarkdownChunker.isPrivate); these jobs run on the system Python,
which has none. So the check fails closed: a frontmatter that mentions `private` counts as private unless
the mention is plainly harmless. Skipping one session too many costs nothing, sending a private one does.
"""
import re

FRONTMATTER = re.compile(r"\A\ufeff?---\r?\n.*?\r?\n---\r?\n?", re.DOTALL)
# `key: value` with a plain key and a value that cannot itself hold a mapping, a tag, an anchor or a block.
_PLAIN = re.compile(r"([A-Za-z_][\w-]*):(?:[ \t]+(?![ \t{\[&*!|>?]).*|[ \t]*)", re.ASCII)
_FALSE = re.compile(r"""["']?private["']?[ \t]*:[ \t]+["']?(?:false|no|off|0)["']?[ \t]*""", re.IGNORECASE)
_SPAN = re.compile(r"<private>(?:.*?</private>|.*)", re.IGNORECASE | re.DOTALL)


def strip_private(text):
    """Same rule as the engine's MarkdownChunker.stripPrivateSpans: an unclosed tag drops the rest."""
    return _SPAN.sub("", text)


def _folded(text):
    # The engine compares the key ignoring case, and to the JVM `ı` and `İ` are letter cases of `i`.
    return text.replace("ı", "i").replace("İ", "i").lower()


def is_private_note(text):
    m = FRONTMATTER.match(text)
    if not m:
        return False
    flow = False
    for line in m.group(0).splitlines()[1:-1]:
        plain = _PLAIN.fullmatch(line)
        # Inside a `{…}` that spans lines, `a: 1, private: true` looks plain but holds a second key.
        flow = flow or (not plain and ("{" in line or "[" in line))
        if plain and not flow and _folded(plain.group(1)) != "private":
            continue
        if _FALSE.fullmatch(line):
            continue
        # A backslash can spell the key or the value with an escape ("priv\u0061te").
        if "private" in _folded(line) or "\\" in line:
            return True
    return False
