"""The page in a real headless browser. Screenshots land in `logs/` to be looked at."""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
WINDOWS_BROWSERS = [
    "C:/Program Files/Google/Chrome/Application/chrome.exe",
    "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
]

# Added to a copy of the page: gather errors, live sixty years, then use every control.
LISTEN = "<script>window.problems=[];addEventListener('error',e=>problems.push(e.message));</script>"
VISIT = """<script>
setTimeout(() => {
  const $ = id => document.getElementById(id), out = {};
  const old = new Shannadu.World(4);
  for (let t = 0; t < 60 * Shannadu.YEAR + 40; t++) old.step();
  localStorage.setItem('probe', old.save());
  out.fits = Shannadu.World.load(localStorage.getItem('probe')).year === 60;
  localStorage.removeItem('probe');
  Object.assign(Shannadu.current(), old);
  const c = old.creatures[0], r = $('land').getBoundingClientRect();
  $('land').dispatchEvent(new MouseEvent('click', {
    clientX: r.left + c.x / Shannadu.W * r.width, clientY: r.top + c.y / Shannadu.H * r.height }));
  out.chosen = Shannadu.current().chosen === true;
  $('pause').click(); out.paused = $('pause').textContent;
  $('keeper').click(); out.away = [Shannadu.current().keeperOn, $('log').firstChild.textContent];
  $('keeper').click(); out.back = Shannadu.current().keeperOn;
  $('book').click(); out.names = $('names').children.length; $('bookDialog').close();
  out.history = $('log').children.length; out.watch = $('watch').textContent; out.facts = $('facts').textContent;
  out.wide = document.documentElement.scrollWidth <= innerWidth;
  setTimeout(() => {
    const seen = new Set(), d = $('land').getContext('2d').getImageData(0, 0, $('land').width, $('land').height).data;
    for (let i = 0; i < d.length; i += 404) seen.add(d[i] + ',' + d[i + 1] + ',' + d[i + 2]);
    out.colours = seen.size; out.problems = problems;
    const pre = document.createElement('pre'); pre.id = 'result'; pre.hidden = true;
    pre.textContent = JSON.stringify(out); document.body.append(pre);
  }, 400);
}, 300);
</script>"""


def browser():
    names = ["google-chrome", "chromium", "chromium-browser", "chrome", "msedge"]
    found = next(filter(None, map(shutil.which, names)), None)
    found = found or next((p for p in WINDOWS_BROWSERS if Path(p).exists()), None)
    if not found:
        pytest.fail("no Chrome, Chromium or Edge on this machine")
    return found


@pytest.mark.ci_e2e
@pytest.mark.parametrize(("name", "size"), [("wide", "1440,900"), ("narrow", "520,1100")])
def test_the_page_lives(tmp_path, name, size):
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    page = tmp_path / "index.html"
    page.write_text(
        html.replace("<head>", "<head>" + LISTEN).replace("</body>", VISIT + "</body>"),
        encoding="utf-8",
    )
    shot = ROOT / "logs" / f"page-{name}.png"
    shot.parent.mkdir(exist_ok=True)
    command = [
        browser(),
        "--headless=new",
        "--disable-gpu",
        "--no-first-run",
        f"--user-data-dir={tmp_path / 'profile'}",
        f"--window-size={size}",
        "--virtual-time-budget=6000",
        f"--screenshot={shot}",
        "--dump-dom",
        page.as_uri(),
    ]
    if os.environ.get("CI"):
        command.insert(1, "--no-sandbox")  # hosted runners forbid Chrome's own sandbox
    done = subprocess.run(
        command, capture_output=True, text=True, encoding="utf-8", timeout=120, check=False
    )
    found = re.search(r'<pre id="result"[^>]*>(.*?)</pre>', done.stdout, re.S)
    assert found, done.stderr[-2000:] + done.stdout[-500:]
    out = json.loads(found[1].replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&"))
    assert out["problems"] == []
    assert out["fits"]
    assert out["chosen"]
    assert out["paused"] == "Resume"
    assert out["away"][0] is False
    assert "asked to step back" in out["away"][1]
    assert out["back"] is True
    assert out["names"] > 50
    assert out["history"] > 5
    assert out["colours"] > 200
    assert out["wide"], "the page scrolls sideways"
