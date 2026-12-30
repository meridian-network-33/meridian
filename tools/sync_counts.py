#!/usr/bin/env python3
"""Stamp derived counts into README and site pages.

Test count comes from unittest discovery (counted, not run).
Receipt count comes from badges/*.json (one badge per receipted
program). Replaces the hand-synced numbers that kept breaking CI
with stale-count fix commits.

Usage:
  python3 tools/sync_counts.py           # stamp in place
  python3 tools/sync_counts.py --check   # exit 1 if any file stale
"""
import os
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TARGETS = ["README.md", "website/live/index.html", "website/index.html"]

_COUNT_SNIPPET = (
    "import sys, unittest;"
    "loader = unittest.TestLoader();"
    "suite = loader.discover('tests');"
    "sys.stderr.write('\\n'.join(loader.errors));"
    "sys.exit(1) if loader.errors else "
    "print(suite.countTestCases())"
)


def count_interpreter(root=ROOT):
    """Interpreter that can import every test module's deps.

    The repo .venv when present (its packages are not visible to
    system python), else the running interpreter."""
    venv = root / ".venv" / "bin" / "python"
    return str(venv) if venv.exists() else sys.executable


def test_count(root=ROOT):
    # Always count in a subprocess with the repo root on
    # PYTHONPATH, whichever interpreter launched this script.
    # Counting in-process undercounted silently two ways:
    # system python drops test modules whose deps only exist in
    # .venv, and `.venv/bin/python tools/sync_counts.py` puts
    # tools/ -- not the repo root -- on sys.path, so test
    # modules importing repo packages failed to import and
    # collapsed into FailedTest placeholders (638 counted
    # against 641 real). A discovery error is now a hard
    # failure naming the module, never a smaller count.
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(
        [str(root), env["PYTHONPATH"]] if env.get("PYTHONPATH")
        else [str(root)])
    out = subprocess.run(
        [count_interpreter(root), "-c", _COUNT_SNIPPET],
        cwd=root, env=env, capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(
            "test discovery failed; refusing to stamp a count "
            f"from a partial suite:\n{out.stderr.strip()}")
    return int(out.stdout.strip())


def receipt_count(root=ROOT):
    return len(list((root / "badges").glob("*.json")))


_ONES = ["zero", "one", "two", "three", "four", "five", "six",
         "seven", "eight", "nine"]
_TENS = {2: "twenty", 3: "thirty", 4: "forty", 5: "fifty",
         6: "sixty", 7: "seventy", 8: "eighty", 9: "ninety"}
_TEENS = {10: "ten", 11: "eleven", 12: "twelve", 13: "thirteen",
          14: "fourteen", 15: "fifteen", 16: "sixteen",
          17: "seventeen", 18: "eighteen", 19: "nineteen"}


def words(n):
    if n >= 1000:
        thousands, rest = divmod(n, 1000)
        head = words(thousands) + " thousand"
        return head + (" " + words(rest) if rest else "")
    if n >= 100:
        hundreds, rest = divmod(n, 100)
        head = _ONES[hundreds] + " hundred"
        return head + (" " + words(rest) if rest else "")
    if n < 10:
        return _ONES[n]
    if n < 20:
        return _TEENS[n]
    tens, ones = divmod(n, 10)
    return _TENS[tens] + ("-" + _ONES[ones] if ones else "")


def _parse_spelled(s):
    s = s.lower().replace("-", " ")
    total, current = 0, 0
    values = {w: i for i, w in enumerate(_ONES)}
    values.update({w: k for k, w in _TEENS.items()})
    values.update({w: k * 10 for k, w in _TENS.items()})
    for token in s.split():
        if token == "thousand":
            total += max(current, 1) * 1000
            current = 0
        elif token == "hundred":
            current = max(current, 1) * 100
        elif token in values:
            current += values[token]
        else:
            return None
    return total + current


def stamp(text, tests, receipts, full=True):
    # website/index.html carries historical changelog counts;
    # only its first (current) passing line is stamped.
    text = re.sub(r"\b\d+ / \d+ passing\b",
                  f"{tests} / {tests} passing", text, count=1)
    if full:
        text = re.sub(r"\b\d+ tests\b", f"{tests} tests", text)
        text = re.sub(r"\b\d+ receipts\b", f"{receipts} receipts", text)
    # Spelled-out current count (website/index.html states it three
    # times). Historical spelled counts are far below the current
    # suite size; only near-current values are restamped.
    def _spelled(m):
        value = _parse_spelled(m.group(1))
        if value is None or value < tests - 50:
            return m.group(0)
        spelled = words(tests)
        if m.group(1)[0].isupper():
            spelled = spelled.capitalize()
        return spelled + " tests"
    text = re.sub(
        r"\b((?:(?:[Oo]ne|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand)[ -]){2,7}(?:[Oo]ne|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand)) tests\b",
        _spelled, text)
    return text


def main(argv):
    check = "--check" in argv
    tests, receipts = test_count(), receipt_count()
    stale = []
    for rel in TARGETS:
        path = ROOT / rel
        if not path.exists():
            continue
        old = path.read_text()
        new = stamp(old, tests, receipts,
                    full=rel != "website/index.html")
        if new != old:
            stale.append(rel)
            if not check:
                path.write_text(new)
    print(f"tests={tests} receipts={receipts} "
          f"{'stale' if check else 'stamped'}: {stale or 'none'}")
    return 1 if check and stale else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
