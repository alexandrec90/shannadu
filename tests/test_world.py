"""The world's rules, and whole lives of several worlds, run in Node without a browser.

Each long life is also written to `logs/worlds/seed-<n>.txt`, so a failure (or a boring
history) can be read rather than guessed at.
"""

import json
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
HARNESS = ROOT / "tests" / "world_harness.mjs"
LIVES = [(1, 300, ""), (2, 300, ""), (3, 300, "away"), (4, 300, "")]


def run(*args):
    node = shutil.which("node")
    assert node, "Node.js is needed: the world is JavaScript"
    done = subprocess.run(
        [node, str(HARNESS), *map(str, args)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=170,
        check=False,
    )
    assert done.returncode == 0, done.stderr[-3000:]
    return json.loads(done.stdout)


def record(life):
    folder = ROOT / "logs" / "worlds"
    folder.mkdir(parents=True, exist_ok=True)
    facts = [f"{k}: {json.dumps(v)}" for k, v in life.items() if k != "log"]
    lines = [f"{e['y']:>5} [{e['k']}] {e['t']}" for e in life["log"]]
    path = folder / f"seed-{life['seed']}.txt"
    path.write_text("\n".join([*facts, "", *lines]) + "\n", encoding="utf-8")


@pytest.fixture(scope="module")
def laws():
    return run("laws")


@pytest.fixture(scope="module")
def lives():
    with ThreadPoolExecutor(len(LIVES)) as pool:
        found = list(pool.map(lambda life: run("live", *life), LIVES))
    for life in found:
        record(life)
    return found


def test_one_file_that_asks_nothing_of_the_network():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    assert not re.search(r"https?://|<link[^>]+stylesheet|<script[^>]+src=|\bfetch\(", html)


def test_a_seed_is_a_world(laws):
    assert laws["sameSeedSameWorld"]
    assert laws["otherSeedOtherWorld"]


def test_a_saved_world_is_the_same_world(laws):
    assert laws["saveKeepsEveryone"]
    assert laws["savedWorldGoesOn"]
    assert laws["refusesStrangeSave"]


def test_water_runs_downhill_and_is_not_invented(laws):
    assert laws["waterMoved"] > 3
    assert laws["noWaterFromNothing"]


def test_plants_want_wet_ground(laws):
    assert laws["plants"]["wet"] > 0.6
    assert laws["plants"]["dry"] < 0.05


def test_children_are_slightly_different(laws):
    birth = laws["birth"]
    assert birth["parentNamed"]
    assert birth["named"]
    assert birth["energyKept"]
    assert birth["mutated"]
    assert birth["distance"] < 0.6


def test_the_dead_are_remembered(laws):
    assert laws["death"] == {"flower": True, "inBook": True}


def test_sharing_follows_kindness_and_creates_nothing(laws):
    assert laws["kind"]["starving"] > 0.2
    assert laws["kind"]["gave"] == 1
    assert laws["kind"]["total"] == pytest.approx(1.0)
    assert laws["unkind"] == {"starving": 0.05, "total": 1.0, "gave": 0}


def test_the_keeper_helps_openly_and_changes_no_one(laws):
    assert laws["keeperHere"] == {"spent": 1, "lines": 1, "rain": True, "untouched": True}


def test_the_keeper_can_be_sent_away_and_can_run_out(laws):
    assert laws["keeperAway"] == {"spent": 0, "lines": 0, "rain": False, "untouched": True}
    assert laws["noMercyLeft"]


def test_loss_is_not_undone(laws):
    assert laws["goneStaysGone"]
    assert laws["strangersCome"]


def test_worlds_live(lives):
    for life in lives:
        assert life["pops"][-1] >= 60, life["seed"]
        # The crowd guard is for slow computers; food must be what limits them.
        assert max(life["pops"]) < 1300, life["seed"]
        assert life["count"]["river"] > 100, life["seed"]
        assert life["clanCountsAgree"], life["seed"]


def test_worlds_change_and_say_so(lives):
    for life in lives:
        moved = sum(abs(life["last"][k] - life["first"][k]) for k in life["first"])
        assert moved > 0.3, life["seed"]
        kinds = {entry["k"] for entry in life["log"]}
        assert {"world", "clan", "life"} <= kinds, life["seed"]
        # Worth reading: neither silent nor a ticker.
        assert 15 <= len(life["log"]) <= 150, life["seed"]


def test_every_mercy_is_rare(lives):
    for life in lives:
        assert life["stats"]["mercies"] <= life["mercyMax"] + life["year"] / 12
    away = next(life for life in lives if life["seed"] == 3)
    assert away["stats"]["mercies"] == 0


def test_light_enough_to_leave_running(lives):
    for life in lives:
        assert life["msPerTick"] < 8, life["seed"]
        assert life["saveKB"] < 2400, life["seed"]
