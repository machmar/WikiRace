# -*- coding: utf-8 -*-
"""Games without a target, which Scavenger (issue #62) and Rabbit (#63) share,
and the clock both are decided by.

The rules are checked off the functions, then a race is set up through a server
of its own, and played in a browser with Wikipedia stubbed. Needs Playwright,
like test_typeahead.py; set WIKIRACE_CHROME the same way.

Prints PASS/FAIL per check and exits non-zero on failure.
"""
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import urllib.parse
import urllib.request

from playwright.sync_api import sync_playwright

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path.insert(0, ROOT)
import wikirace  # noqa: E402

fails = []


def check(label, got, want=True):
    ok = got == want
    print(("PASS " if ok else "FAIL ") + label + ("" if ok else " -> got %r want %r" % (got, want)))
    if not ok:
        fails.append(label)


# -- the rules ---------------------------------------------------------------
def res(name, score, order, **kw):
    return dict({"name": name, "finished": True, "score": score, "order": order, "elapsed": 600, "clicks": 9}, **kw)


race = {"race_id": "r1", "kind": "scavenger", "start": "A", "target": "", "allow_tables": True, "toc": 3,
        "time_limit": 600, "created": 1, "results": {
            "slow": res("Slow", 3, [-3, 500.0, 5], clicks=1), "quick": res("Quick", 3, [-3, 400.0, 9]),
            "none": res("None", 0, [0, 0, 2]), "quit": {"name": "Quit", "finished": False}}}
paid = wikirace.race_scoring(race)["players"]
check("ranked by order, not time or clicks", wikirace.race_summary(race)["order"], ["Quick", "Slow", "None"])
check("place points as usual, no fewest-clicks bonus", [paid[n]["points"] for n in ("Quick", "Slow")], [8, 6])
check("a score of 0 is paid nothing", paid["None"]["points"], 0)
check("the clock is the game, not an extra rule", wikirace.race_difficulty(race), [])
check("the summary says the winning score", wikirace.race_summary(race)["winner"]["score"], 3)

st = wikirace.GameState("T", 0)
st.races = {"r1": race, "r2": {"race_id": "r2", "kind": "rabbit", "results": {"none": res("None", 0, [0])}}}
rows = {r["name"]: r for r in st.leaderboard()}
check("best time and clicks are left alone", (rows["Quick"]["best_time"], rows["Quick"]["best_clicks"]), (None, None))
check("the winner wins", (rows["Quick"]["wins"], rows["Quick"]["finished"]), (1, 1))
check("first with nothing is not a win", (rows["None"]["wins"], wikirace.race_summary(st.races["r2"])["winner"]), (0, None))
r = wikirace.rules_from({"kind": "rabbit", "checkpoints": ["X"], "mode": "clicks", "allow_peek": False})
check("the mode forces its rules", (r["checkpoints"], r["mode"], r["allow_peek"]), ([], "time", True))


class Wire(wikirace.PeerNet):
    def __init__(self, state):
        self.state, self.sent = state, []

    def send(self, msg, to=None):
        self.sent.append(msg)


long = {"path": ["Příliš žluťoučký kůň"] * 250, "times": [1.0] * 250}
st.races = {str(i): {"race_id": str(i), "results": {n: long for n in "abcd"}} for i in range(9)}
wire = Wire(st)
wire.send_history()
check("every race of a long history is sent", sum(len(m["races"]) for m in wire.sent), 9)
check("no message is too big to go", max(len(wikirace.encode(m)) for m in wire.sent) < wikirace.MAX_MESSAGE)
check("titles go out unescaped", "Příliš".encode() in wikirace.encode(long))

# -- through a server --------------------------------------------------------
scratch = tempfile.mkdtemp(prefix="wikirace-notarget-")
with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
proc = subprocess.Popen([sys.executable, os.path.join(ROOT, "wikirace.py"), "--host", "--port", str(port),
                         "--room", "hunt", "--no-discovery", "--data-dir", scratch],
                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                        env=dict(os.environ, WIKIRACE_NO_BROWSER="1", PYTHONUNBUFFERED="1"))
for line in proc.stdout:
    m = re.search(r"UI ready at http://localhost:(\d+)/", line)
    if m:
        break
else:
    sys.exit("server did not start")
threading.Thread(target=proc.stdout.read, daemon=True).start()
BASE = "http://127.0.0.1:" + m.group(1)
ME = "notargetseat1"


def call(path, body=None):
    req = urllib.request.Request("%s/api%s?sid=%s" % (BASE, path, ME), headers={"Content-Type": "application/json"},
                                 data=None if body is None else json.dumps(body).encode())
    try:
        return json.loads(urllib.request.urlopen(req, timeout=10).read())
    except urllib.error.HTTPError as e:
        return json.loads(e.read())


held = []


def wikipedia(route):
    """Every article links to Beta and Slow. Slow is held until the test lets it
    go, and Chess is missing from a list lookup."""
    q = {k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlparse(route.request.url).query).items()}
    if q.get("action") == "parse":
        body = {"parse": {"title": q["page"], "text": {"*": "<p>" + " ".join(
            '<a href="/wiki/%s">%s</a>' % (t, t) for t in ("Beta", "Slow")) + "</p>"}}}
    else:
        body = {"query": {"pages": {str(i): dict({"title": t}, **({"missing": ""} if t == "Chess" else {}))
                                    for i, t in enumerate(q.get("titles", "").split("|"))}}}
    send = lambda: route.fulfill(status=200, content_type="application/json", body=json.dumps(body))  # noqa: E731
    if q.get("page") == "Slow":
        held.append(send)
    else:
        send()


try:
    call("/name", {"name": "Tester"})
    check("a start is still needed", call("/start_race", {"kind": "rabbit"})["ok"], False)
    check("Classic still needs a target", call("/start_race", {"kind": "classic", "start": "Alpha"})["ok"], False)
    hard = call("/score_rules", {"kind": "scavenger", "time_limit": 600, "allow_tables": True, "toc": 3})["hard"]
    check("setup prices the mode it is setting up", hard, [])

    rid = call("/start_race", {"kind": "rabbit", "start": "Alpha", "target": "Nope", "allow_tables": True,
                               "time_limit": 2})["race"]["race_id"]
    call("/progress", {"race_id": rid, "path": ["P%d" % i for i in range(240)], "times": list(range(240)), "elapsed": 9})
    run = lambda: call("/state")["my_run"]  # noqa: E731
    check("a long route is kept whole", (len(run()["path"]), len(run()["times"])), (240, 240))
    call("/clock", {"race_id": rid, "elapsed": 12.5})
    call("/clock", {"race_id": rid, "elapsed": 3})
    call("/clock", {"race_id": "another", "elapsed": 99})
    check("the clock never goes back", run()["elapsed"], 12.5)
    check("an empty route is no finish", call("/finish", {"race_id": rid, "path": [], "elapsed": 5})["ok"], False)

    with sync_playwright() as p:
        chrome = os.environ.get("WIKIRACE_CHROME")
        b = p.chromium.launch(**({"executable_path": chrome} if chrome else {}))
        pg = b.new_page(viewport={"width": 1440, "height": 900})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.add_init_script("localStorage.setItem('wr_sid','%s');localStorage.setItem('wr_name','Tester');" % ME)
        pg.route("**/*.wikipedia.org/**", wikipedia)

        def play(**rules):
            call("/start_race", dict({"start": "Alpha", "allow_tables": True}, **rules))
            pg.wait_for_function("S.running && S.current === 'Alpha' && !S.loading", timeout=15000)

        call("/start_race", {"kind": "rabbit", "start": "Alpha", "time_limit": 2})
        pg.goto(BASE + "/")
        pg.wait_for_function("S.running && S.current === 'Alpha' && !S.loading", timeout=15000)
        pg.wait_for_timeout(2600)
        check("the browser doesn't end a rabbit game", pg.evaluate("[elapsed() > 2, S.running]"), [True, True])
        check("the goal bar has a start and no target", pg.inner_text("#goal").split(), ["EN", "Alpha"])
        check("no reveal button", pg.is_visible("#btn-peek"), False)
        check("nothing on screen mentions a target", [t for t in pg.inner_text("body").splitlines() if "target" in t.lower()], [])

        pg.click("#article a >> text=Beta")
        pg.wait_for_function("S.current === 'Beta' && !S.loading")
        pg.wait_for_timeout(5400)
        times = pg.evaluate("S.stepTimes")
        before = pg.evaluate("elapsed()")
        pg.reload()
        pg.wait_for_function("S.running && S.current === 'Beta' && !S.loading", timeout=15000)
        check("a reload hands back no more than the last few seconds", pg.evaluate("elapsed()") > before - 5.2)
        check("a reload keeps the time of every step", pg.evaluate("S.stepTimes"), times)
        call("/give_up", {"elapsed": 9})

        play(kind="classic", target="Zeta", time_limit=2)
        pg.click("#article a >> text=Slow")
        pg.wait_for_timeout(2500)
        check("the clock stands still while a page loads", pg.evaluate("[S.loading, S.running, elapsed() < 2]"),
              [True, True, True])
        held.pop()()
        pg.wait_for_function("S.current === 'Slow'", timeout=8000)
        check("a slow page doesn't use the time up", pg.evaluate("S.path"), ["Alpha", "Slow"])
        pg.wait_for_function("S.done", timeout=5000)
        check("the time still runs out after it", pg.evaluate("S.finalElapsed"), 2)

        got = pg.evaluate("huntList('en', 'Coffee', true, 40)")
        check("huntList returns as many as asked, once each", (len(got), len(set(got))), (40, 40))
        got = pg.evaluate("huntList('en', 'Coffee', true, 999)")
        check("never the start, a missing page or a hub",
              [t for t in ("Coffee", "Chess", "World War II") if t in got], [])
        types = pg.evaluate("['scavenger','rabbit','classic'].map(kind => Object.keys(replayTypes({kind})).length)")
        check("only Scavenger is Timeline only", types, [1, 5, 5])
        check("no page errors", errs, [])
        b.close()
finally:
    proc.terminate()
    proc.wait(10)
    shutil.rmtree(scratch, ignore_errors=True)

print("\n%d failed" % len(fails) if fails else "\nall passed")
sys.exit(1 if fails else 0)
