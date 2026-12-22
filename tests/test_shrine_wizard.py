"""Run your own shrine wizard (Day 18, queue item 17).

Pick a model/port/price, get copy-paste commands generated from the
repo's real scripts. Grounded Dec 20, 2026 by actually running the
provider the wizard emits (smollm2 on :8199): manifest weights matched
the Registry, /v1/fingerprint match:true, answered "Paris".
"""
import json
import re
import subprocess
import unittest
from pathlib import Path

from page_source import read_page

ROOT = Path(__file__).resolve().parent.parent

PAGE = read_page()
START = (ROOT / "start.sh").read_text(encoding="utf-8")
README = (ROOT / "README.md").read_text(encoding="utf-8")
PROVIDERS = json.loads((ROOT / "router" / "providers.json")
                       .read_text(encoding="utf-8"))


def run_js(expr):
    m = re.search(r"var SHRINE_MODELS=\{.*?\n  \};", PAGE, re.S)
    assert m, "SHRINE_MODELS not found"
    fns = []
    for name in ("shrineClamp", "shrineCommands"):
        fm = re.search(rf"function {name}\(.*?\)\{{.*?\n  \}}\n",
                       PAGE, re.S)
        assert fm, name + " not found"
        fns.append(fm.group(0))
    js = m.group(0) + "\n" + "\n".join(fns) + (
        f"\nconsole.log(JSON.stringify({expr}));")
    out = subprocess.run(["node", "-e", js], capture_output=True,
                         text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


class TestShrineWizard(unittest.TestCase):
    def test_defaults_match_start_sh_and_registry(self):
        for p in PROVIDERS:
            if p["channel_id"] == "chan-smollm-001":
                continue  # wizard uses the cheapest smollm shrine
            port = int(p["url"].rsplit(":", 1)[1])
            cmds = run_js(
                f"shrineCommands({json.dumps(p['model_id'])},"
                f"{port},{int(p['price_in'])},"
                f"{int(p['price_out'])})")
            self.assertIn("--model-id " + p["model_id"], cmds)
            self.assertIn(p["weights_sha256"], cmds)
            self.assertIn(
                f"--price-in {int(p['price_in'])} "
                f"--price-out {int(p['price_out'])}", cmds)
            self.assertIn(p["url"].replace("127.0.0.1", "127.0.0.1")
                          + "/v1/manifest", cmds)
        # every model file the wizard names is one start.sh runs
        for f in re.findall(r"models/([\w.\-]+\.gguf)", START):
            self.assertIn(f, PAGE)

    def test_download_urls_match_readme(self):
        for model in ("smollm2-360m", "qwen2.5-0.5b", "qwen2.5-1.5b"):
            cmds = run_js(f"shrineCommands({json.dumps(model)})")
            url = re.search(r'curl -L "([^"]+)"', cmds).group(1)
            self.assertIn(url.split("?")[0], README)

    def test_commands_prove_before_asking(self):
        cmds = run_js("shrineCommands('qwen2.5-1.5b',8104,400,1000)")
        order = [cmds.index(x) for x in (
            "git clone", "sha256sum -c -", "provider/server.py",
            "/v1/manifest", "/v1/fingerprint", "/v1/chat/completions")]
        self.assertEqual(order, sorted(order))
        self.assertIn("127.0.0.1 only", cmds)

    def test_bad_inputs_are_clamped_not_injected(self):
        cmds = run_js(
            "shrineCommands('nope; rm -rf /', 80, -5, 'x')")
        self.assertIn("--model-id smollm2-360m", cmds)
        self.assertIn("--port 1024", cmds)
        self.assertIn("--price-in 1 --price-out 250", cmds)
        self.assertNotIn("rm -rf", cmds)

    def test_custom_port_and_price_flow_through(self):
        cmds = run_js("shrineCommands('qwen2.5-0.5b',9001,150,375)")
        self.assertIn("--port 9001 --price-in 150 --price-out 375", cmds)
        self.assertEqual(cmds.count("127.0.0.1:9001"), 3)

    def test_wiring_and_honest_limits(self):
        for el in ("shrineWizard", "shrineModel", "shrinePort",
                   "shrinePriceIn", "shrinePriceOut", "shrineCopy",
                   "shrineOut"):
            self.assertIn(f'id="{el}"', PAGE)
        self.assertIn("nobody else can reach it or pay it yet", PAGE)
        self.assertIn("aa3de67d", PAGE)
        self.assertIn("116 / 116 passing", PAGE)


if __name__ == "__main__":
    unittest.main()
