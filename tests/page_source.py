"""Read website/index.html with its external scripts inlined back.

Day 19 (queue item 18) split the page's 15 inline <script> blocks into
website/assets/js/*.js so the CSP can drop script-src 'unsafe-inline'.
Tests that inspect the page's JavaScript use this helper so they keep
seeing the same combined source a browser executes, in the same order.
"""
import os
import re

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read_page():
    with open(os.path.join(_REPO, "website", "index.html"),
              encoding="utf-8") as f:
        html = f.read()

    def inline(match):
        indent, src = match.group(1), match.group(2)
        with open(os.path.join(_REPO, "website", src),
                  encoding="utf-8") as f:
            return "<script>\n" + f.read() + indent + "</script>"

    return re.sub(r'^([ \t]*)<script src="(assets/js/[^"]+)"></script>',
                  inline, html, flags=re.M)
