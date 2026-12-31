# -*- coding: utf-8 -*-
"""Scavenger, issue #62: twenty articles, ten minutes, most visited wins.

The rules through a server of its own, then a game set up, played, reloaded,
finished and played again in a browser, on a desktop and a phone, with
Wikipedia stubbed. What it shares with Rabbit is in test_no_target.py. Needs
Playwright, like test_typeahead.py; set WIKIRACE_CHROME the same way, and
WIKIRACE_SHOTS to a folder to keep pictures.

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


# -- through a server --------------------------------------------------------
scratch = tempfile.mkdtemp(prefix="wikirace-scavenger-")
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
ME = "scavengerseat1"


def call(path, body=None, sid=ME):
    req = urllib.request.Request("%s/api%s?sid=%s" % (BASE, path, sid), headers={"Content-Type": "application/json"},
                                 data=None if body is None else json.dumps(body).encode())
    try:
        return json.loads(urllib.request.urlopen(req, timeout=10).read())
    except urllib.error.HTTPError as e:
        return json.loads(e.read())


LIST = ["Chess", "Volcano", "Jazz"]


def wikipedia(route):
    """Every article links to the first four pages of the list being played."""
    q = {k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlparse(route.request.url).query).items()}
    if q.get("action") == "parse":
        listed = (call("/state")["race"] or {}).get("list") or []
        body = {"parse": {"title": q["page"], "text": {"*": "<p>" + " ".join(
            '<a href="/wiki/%s">%s</a>' % (urllib.parse.quote(t), t) for t in listed[:4] + ["Nowhere"]) + "</p>"}}}
    elif q.get("action") == "opensearch":
        body = ["", []]
    else:
        body = {"query": {"pages": {str(i): {"title": t} for i, t in enumerate(q.get("titles", "").split("|"))}}}
    route.fulfill(status=200, content_type="application/json", body=json.dumps(body))


def start(**rules):
    return call("/start_race", dict({"kind": "scavenger", "start": "Iceland", "list": LIST, "allow_tables": True,
                                     "toc": 3, "time_limit": 600}, **rules))


try:
    call("/name", {"name": "Kody"})
    call("/name", {"name": "Jana"}, "scavengerseat2")
    check("a list is needed", start(list=[])["ok"], False)
    check("the limit stays within 1 to 60 minutes, 10 if none",
          [start(time_limit=t)["race"]["time_limit"] for t in (0, 5, 99999)], [600, 60, 3600])
    race = start(list=["Chess", "chess", "Iceland", "Volcano", 7, "Jazz"])["race"]
    check("once each on the list, and never the start", race["list"], LIST)

    class Wire(wikirace.PeerNet):
        def __init__(self, state):
            self.state = state

    st = wikirace.GameState("T", 0)
    Wire(st)._merge_race(race)
    check("the list reaches the other computers", st.races[race["race_id"]]["list"], LIST)

    def at(t, *found, **kw):
        return dict({"race_id": race["race_id"], "article": "X", "clicks": 4, "elapsed": t, "path": ["Iceland", "X"],
                     "found": [{"title": f, "t": s} for f, s in found]}, **kw)

    call("/progress", at(50, ("chess", 40), ("Nowhere", 45)))
    call("/progress", at(90, ("Chess", 80), ("Volcano", 85)))
    call("/progress", at(95))
    want = [{"title": "Chess", "t": 40}, {"title": "Volcano", "t": 85}]
    check("found once each, off-list ignored, and Back un-ticks nothing", call("/state")["my_run"]["found"], want)
    peer = call("/state", sid="scavengerseat2")["peers"][0]
    check("others see how many, not which", (peer["found_n"], "found" in peer), (2, False))
    check("finishing early is refused", call("/finish", at(300))["error"], "there's still time on the clock")
    got = call("/finish", at(599.5, clicks=7))["result"]
    check("finishing at the limit counts", (got["score"], got["order"], got["found"]), (2, [-2, 85, 7], want))
    call("/progress", at(20), "scavengerseat2")
    got = call("/finish", at(99, ("Jazz", 30), ("Chess", 60), ("Volcano", 99)), "scavengerseat2")["result"]
    check("so does finding them all early", (got["score"], got["order"]), (3, [-3, 99, 4]))
    s = call("/state")
    check("most found wins", s["race"]["scoring"]["players"]["Jana"]["place"], 1)
    check("the log counts articles", [e["text"] for e in s["events"]][-1], "Jana found 3 articles")
    start()
    race = call("/state")["race"]
    call("/progress", at(50, ("Chess", 40)))
    got = call("/give_up", at(60))["result"]
    check("giving up counts for nothing", ("score" in got, "found" in got), (False, False))

    shots = os.environ.get("WIKIRACE_SHOTS")
    with sync_playwright() as p:
        chrome = os.environ.get("WIKIRACE_CHROME")
        b = p.chromium.launch(**({"executable_path": chrome} if chrome else {}))
        errs = []

        def page(**kw):
            pg = b.new_context(**kw).new_page()
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.add_init_script("localStorage.setItem('wr_sid','%s');localStorage.setItem('wr_name','Kody');" % ME)
            pg.set_default_timeout(10000)
            pg.route("**/*.wikipedia.org/**", wikipedia)
            pg.goto(BASE + "/")
            pg.wait_for_function("S.snap")
            return pg

        def shot(name):
            if shots:
                pg.screenshot(path=os.path.join(shots, name + ".png"))

        def ready():
            pg.wait_for_function("S.running && S.current && !S.loading", timeout=15000)

        def visit(title):
            pg.locator("#article a", has_text=title).first.click()
            pg.wait_for_function("t => S.current === t && !S.loading", arg=title)

        def ticks():
            return pg.locator("#hunt .cp.hit").count()

        def pills():
            return pg.locator("#c-list button").all_inner_texts()

        pg = page(viewport={"width": 1440, "height": 900})
        pg.evaluate("setStage('lobby'); openModePicker()")
        check("the picker counts the games", pg.inner_text("#mode-overlay .lede").startswith("Four games"))
        shot("picker")
        pg.click('[data-mode="scavenger"]')
        pg.wait_for_selector("#c-list button")
        first = pills()
        check("twenty articles", len(set(first)), 20)
        check("no target, checkpoints or reveal vote to set",
              [s for s in ("#c-target", "#c-check", "#c-mode", "#c-peek", "#c-hard") if pg.is_visible(s)], [])
        pg.click("#c-list button >> nth=2")
        second = pills()
        check("pressing one swaps that one", [i for i in range(20) if first[i] != second[i]], [2])
        check("for one not on the list", len(set(second)), 20)
        pg.fill("#c-limit", "")
        check("the limit can be cleared to type another", pg.input_value("#c-limit"), "")
        pg.fill("#c-limit", "1")
        pg.click('[aria-label="A minute less"]')
        check("never less than a minute", (pg.input_value("#c-limit"), pg.evaluate("cfg.hunt_limit")), ("1", 60))
        pg.fill("#c-limit", "3")
        shot("setup")
        pg.click("#c-start-field button")
        pg.wait_for_function("document.querySelector('#c-start').value")
        pg.fill("#c-start", "Iceland")
        pg.keyboard.press("Escape")
        if not pg.locator("#config-overlay").count():
            sys.exit("Escape closed the setup")
        pg.evaluate("document.querySelector('#c-go').disabled = false; document.querySelector('#c-go').click()")
        pg.wait_for_selector("#countdown")
        check("the countdown says what to do", pg.inner_text(".cd-lost"), "20 articles to find, in any order")
        ready()
        race = call("/state")["race"]
        check("the game is the one set up", (race["list"], race["start"], race["time_limit"], race["target"]),
              (second, "Iceland", 180, ""))
        check("the limit stays out of the other games", pg.evaluate("cfg.time_limit"), 0)
        visit(second[0])
        check("finding one says so", pg.inner_text("#toast"), "1 of 20: " + second[0])
        visit(second[1])
        pg.click("#btn-back")
        pg.wait_for_function("t => S.current === t && !S.loading", arg=second[0])
        visit("Nowhere")
        check("two ticked, and Back un-ticks nothing", ticks(), 2)
        check("the goal bar counts them", pg.inner_text("#goal .hunt-goal"), "2 of 20 found")
        check("the racers list counts them", pg.inner_text("#racers .me .pip"), "2/20")
        shot("race")
        pg.wait_for_timeout(300)
        pg.reload()
        ready()
        check("a reload keeps the ticks", ticks(), 2)
        pg.evaluate("S.startedAt -= 180000")
        pg.wait_for_selector("#fanfare .ff-page")
        check("time up shows the score", pg.inner_text("#fanfare .ff-page").split("\n")[-1], "2 of 20")
        pg.wait_for_timeout(700)
        shot("splash")
        pg.click("#fanfare")
        pg.wait_for_function("document.querySelector('#fanfare').hidden")
        text = pg.inner_text("#results-pane")
        check("results say how many and when", bool(re.search(r"2 articles, last at \d:\d\d", text)))
        check("and who found what", (pg.locator(".hunt-who .row").count(), pg.locator(".hunt-who .muted").count()), (20, 18))
        check("no best route, no other honour", ("best route" in text.lower(), pg.locator(".award").count()), (False, 1))
        check("the list leaves the side panel", pg.is_visible("#hunt"), False)
        shot("results")
        pg.click('#hub-tabs [data-tab="replay"]')
        pg.wait_for_selector("#rp-type button")
        check("only the timeline to replay", pg.locator("#rp-type button").all_inner_texts(), ["Timeline"])
        check("nothing mentions a target", [t for t in pg.inner_text("body").splitlines() if "target" in t.lower()], [])

        pg.evaluate("location.hash = 'races?kind=scavenger'")
        pg.wait_for_selector("#racelist .past-row")
        check("found under Every race", "Scavenger · most articles" in pg.inner_text("#racelist .past-row >> nth=0"))
        shot("racelist")
        pg.click("#racelist .past-row >> nth=0")
        pg.click("#racepage-again")
        pg.wait_for_selector("#c-list button")
        check("playing it again keeps the list, start and limit",
              (pills(), pg.input_value("#c-start"), pg.input_value("#c-limit")), (second, "Iceland", "3"))
        pg.wait_for_timeout(500)
        pg.click("#c-list button >> nth=0")
        check("and one can still be swapped", len(set(pills()) - set(second)), 1)
        pg.evaluate("document.querySelector('#config-overlay').remove(); location.hash = ''; setStage('lobby')")
        pg.wait_for_selector("#past-slot .past-win")
        check("the lobby shows the score", "2 articles" in pg.inner_text("#past-slot .past-row >> nth=0"))
        pg.close()

        pg = page(viewport={"width": 375, "height": 740}, has_touch=True, is_mobile=True)
        pg.evaluate("setStage('lobby'); openConfigurator('scavenger')")
        pg.wait_for_selector("#c-list button")
        shot("phone-setup")
        start(list=second)
        ready()
        visit(second[0])
        check("a phone has the list in the dock", pg.inner_text("#btn-list"), "List 1/20")
        check("closed to begin with", pg.is_visible("#hunt"), False)
        shot("phone-race")
        pg.click("#btn-list")
        pg.wait_for_timeout(350)
        box = pg.locator("#hunt").bounding_box()
        check("pressing it opens the list, all of it on the screen",
              (ticks(), pg.locator("#hunt .cp").count(), box["y"] > 0, box["width"]), (1, 20, True, 375))
        shot("phone-list")
        pg.click("#btn-menu")
        pg.wait_for_timeout(350)
        check("only one panel at a time", pg.is_visible("#hunt"), False)
        pg.evaluate("shutPanels()")
        start(list=second[:2])
        pg.wait_for_function("S.race.list.length === 2")
        ready()
        visit(second[0])
        visit(second[1])
        pg.wait_for_selector("#fanfare .ff-page")
        check("finding them all ends it", pg.inner_text("#fanfare .ff-line"), "Every one of them")
        pg.wait_for_timeout(700)
        pg.click("#fanfare")
        pg.wait_for_function("document.querySelector('#fanfare').hidden")
        check("results fit a phone", pg.evaluate("document.querySelector('#results-pane').scrollWidth <= innerWidth"))
        shot("phone-results")
        pg.evaluate("setStage('lobby'); location.hash = 'races'")
        pg.wait_for_selector("#racelist .past-row")
        shot("phone-racelist")
        check("so do the filters on Every race", pg.evaluate("document.querySelector('#racelist').scrollWidth <= innerWidth"))
        check("no page errors", errs, [])
        b.close()
finally:
    proc.terminate()
    proc.wait(10)
    shutil.rmtree(scratch, ignore_errors=True)

print("\n%d failed" % len(fails) if fails else "\nall passed")
sys.exit(1 if fails else 0)
