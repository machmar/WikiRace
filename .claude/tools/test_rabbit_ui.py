# -*- coding: utf-8 -*-
"""Rabbit (issue #63), the half players see: setup, being the rabbit and hunting
it, the moment that changes, a reload, a phone, both endings, and the replay.

Three browsers play through a server of this test's own, with Wikipedia stubbed
and the waits shortened. Needs Playwright, like test_typeahead.py; set
WIKIRACE_CHROME the same way, and WIKIRACE_SHOTS to a folder to keep pictures.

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

from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SHOTS = os.environ.get("WIKIRACE_SHOTS")
fails = []


def check(label, got, want=True):
    ok = got == want
    print(("PASS " if ok else "FAIL ") + label + ("" if ok else " -> got %r want %r" % (got, want)))
    if not ok:
        fails.append(label)


def wikipedia(route):
    q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(route.request.url).query))
    if q.get("action") == "parse":
        t = q["page"]
        body = {"parse": {"title": t, "text": {"*": "<p><b>%s</b> is a page about %s, with a few links: " % (t, t) + ", ".join(
            '<a href="/wiki/%s">%s</a>' % (x, x) for x in ("Italy", "Rome", "Oslo", "Vienna")) + ".</p>" + "<p>More text.</p>" * 30}}}
    else:
        body = {"query": {"pages": {str(i): {"title": t} for i, t in enumerate(q.get("titles", "").split("|"))}}}
    route.fulfill(status=200, content_type="application/json", body=json.dumps(body))


tmp = tempfile.mkdtemp(prefix="wikirace-rabbit-")
with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
fast = "import sys; sys.path.insert(0, %r); import wikirace as w; w.RABBIT_SAFE, w.RABBIT_CATCH_BACK = 3, 6; w.main()" % ROOT
proc = subprocess.Popen([sys.executable, "-c", fast, "--host", "--port", str(port), "--room", "rabbit", "--no-discovery",
                         "--data-dir", tmp], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                        env=dict(os.environ, WIKIRACE_NO_BROWSER="1", PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8"))
for line in proc.stdout:
    m = re.search(r"UI ready at http://localhost:(\d+)/", line)
    if m:
        break
else:
    sys.exit("server did not start")
threading.Thread(target=proc.stdout.read, daemon=True).start()
BASE = "http://127.0.0.1:" + m.group(1)

try:
    with sync_playwright() as p:
        chrome = os.environ.get("WIKIRACE_CHROME")
        b = p.chromium.launch(**({"executable_path": chrome} if chrome else {}))
        errs, pages = [], {}
        for name in ("Ada", "Ben", "Kim"):
            pg = pages[name] = b.new_context(viewport={"width": 1280, "height": 860}).new_page()
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.add_init_script("localStorage.setItem('wr_sid','rabbitseat%s');localStorage.setItem('wr_name','%s');" % (name, name))
            pg.route("**/*.wikipedia.org/**", wikipedia)

        def shot(pg, name):
            if SHOTS:
                pg.screenshot(path=os.path.join(SHOTS, name + ".png"))

        def go(pg, title):
            pg.evaluate("t => navigate(t, true)", title)

        def roles():
            """The rabbit, then the hunters, once everyone agrees who that is."""
            for pg in pages.values():
                pg.wait_for_function("S.running && S.current && !S.loading && S.race.rabbit", timeout=20000)
            who = pages["Ada"].evaluate("S.race.rabbit.name")
            return [who] + [n for n in pages if n != who]

        ada = pages["Ada"]
        ada.goto(BASE + "/")
        ada.wait_for_function("S.snap && S.snap.me.named")
        ada.click("#btn-new")
        check("the picker counts its games", ada.inner_text("#mode-overlay .lede").split()[0], "Four")
        shot(ada, "picker")
        ada.click(".mode[data-mode=rabbit]")
        ada.click("#c-settings-btn")
        check("setup asks for what the mode needs", [ada.is_visible(x) for x in
              ("#c-start", "#c-turn", "#c-limit", "#c-show-target", "#c-target", "#c-positions", "#c-peek", "#c-handicap", "#c-mode", "#c-swap")],
              [True] * 4 + [False] * 6)
        check("five minutes a turn, twenty in all", [ada.input_value("#c-turn"), ada.input_value("#c-limit")], ["5", "20"])
        ada.fill("#c-start", "Coffee")
        ada.keyboard.press("Escape")
        ada.click("#c-go")
        ada.wait_for_function("$('toast').textContent.includes('needs somebody')")
        check("alone, it says why it can't start", ada.is_visible("#config-overlay"))
        for name in ("Ben", "Kim"):
            pages[name].goto(BASE + "/")
            pages[name].wait_for_function("S.snap && S.snap.me.named")
        ada.wait_for_function("S.snap.peers.length === 2")
        shot(ada, "setup")
        ada.click("#c-anyway a")
        r, h1, h2 = roles()
        R, H1, H2 = pages[r], pages[h1], pages[h2]

        # -- the rabbit and the hunters
        R.wait_for_function("S.race.rabbit.target")
        target = R.evaluate("S.race.rabbit.target")
        check("the rabbit is told where to go", R.inner_text("#goal").split("\n")[:3], ["🐇 You're the rabbit", "→", target])
        check("a hunter is told who to catch", "Catch %s → on Coffee" % r in H1.inner_text("#goal"))
        check("and not where they are heading", [target in json.dumps(H1.evaluate("S.snap"), ensure_ascii=False), target in H1.inner_html("#app")], [False, False])
        check("only the hunters have a Back button", [x.is_visible("#btn-back") for x in (R, H1)], [False, True])
        check("the turn has its own clock", (R.inner_text("#hud-time-label").lower(), H1.inner_text("#hud-time")[:2]), ("turn left", "4:"))
        R.wait_for_timeout(400)          # quicker than anybody could click
        go(R, "Italy")
        H1.wait_for_function("$('goal').textContent.includes('on Italy')")
        check("the play-by-play keeps the rabbit's trail to itself", "Italy" in H1.inner_text("#ticker") if H1.is_visible("#ticker") else False, False)
        check("the rabbit heads the racers, with points", [H2.inner_text("#racers .racer >> nth=0").split("\n")[i] for i in (0, -1)], [r + "🐇 rabbit", "1"])
        shot(R, "rabbit")
        shot(H1, "hunter")

        # -- a catch
        R.wait_for_function("!S.snap.safe_secs")
        go(H1, "Rome")
        H1.wait_for_function("S.current === 'Rome'")
        go(H1, "Italy")
        H1.wait_for_selector("#turn-note:not([hidden])")
        H1.wait_for_function("S.race.rabbit.target && $('turn-note').textContent.includes(S.race.rabbit.target)")
        check("whoever makes the catch is told they run now", H1.inner_text("#turn-note"),
              "You caught %s. You're the rabbit now: get to %s" % (r, H1.evaluate("S.race.rabbit.target")))
        R.wait_for_function("$('toast').textContent.includes('caught you')")
        H2.wait_for_function("t => $('toast').textContent === t", arg="%s caught %s — %s is the rabbit" % (h1, r, h1))
        check("the one who was caught is told how long to wait", bool(re.search(r"you can catch %s in \ds" % h1, R.inner_text("#goal"))))
        check("anyone else, how long the rabbit is safe", bool(re.search(r"safe for \ds", H2.inner_text("#goal"))))
        check("the clock starts again", H1.inner_text("#hud-time")[:3], "4:5")
        check("a catch is ten points", H1.inner_text("#hud-clicks"), "10")
        shot(H1, "caught")
        shot(R, "was-caught")
        check("the note doesn't move the page", H1.evaluate("getComputedStyle($('turn-note')).position"), "absolute")
        check("Back is swapped over", [x.is_visible("#btn-back") for x in (R, H1)], [True, False])
        before = R.evaluate("S.path")
        R.click("#btn-back")
        R.wait_for_function("S.path.length > %d" % len(before))
        check("going back is a step like any other", R.evaluate("S.path"), before + ["Coffee"])

        # -- a reload, and a phone
        goal = H1.evaluate("S.race.rabbit.target")
        H1.set_viewport_size({"width": 390, "height": 800})
        H1.reload()
        H1.wait_for_function("S.running && S.current === 'Italy' && !S.loading && S.game", timeout=20000)
        check("a reload keeps the rabbit's job", [H1.evaluate("S.race.rabbit.target"), goal in H1.inner_text("#goal")], [goal, True])
        check("and the clock", 280 < H1.evaluate("S.race.turn_limit + S.game.ran - elapsed()") < 300)
        check("nothing hangs off a phone", H1.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        check("no Back in a rabbit's dock", H1.is_visible("#btn-back"), False)
        shot(H1, "phone-rabbit")
        R.set_viewport_size({"width": 390, "height": 800})
        R.wait_for_timeout(400)
        shot(R, "phone-hunter")
        R.set_viewport_size({"width": 1280, "height": 860})
        go(H1, "Oslo")
        H1.wait_for_function("S.current === 'Oslo'")
        go(R, "Vienna")
        H1.wait_for_function("$('hud-clicks').textContent === '11'")

        # -- getting home
        go(H1, goal)
        H1.wait_for_selector("#fanfare.ff-finish:not([hidden])")
        check("the rabbit who gets home gets the splash", goal in H1.inner_text("#fanfare"))
        shot(H1, "phone-home")
        for pg in (R, H2):
            pg.wait_for_function("stageMode === 'hub' && S.done")
        text = R.inner_text("#results-pane")
        check("Results say how it ended", text.split("\n")[0], "%s got home to %s" % (h1, goal))
        check("where the points came from", "1 catch (10) + 2 articles" in text)
        check("and what each turn came to", "%s, heading for %s: 1 article, caught by %s on Italy" % (r, target, h1) in text)
        check("with the hunters' best", ("BEST HUNTER" in text.upper(), "HARDEST TO CATCH" in text.upper()), (True, True))
        check("no route to a target nobody had", "best route" in text.lower(), False)
        check("the turn's clock is put away", "turn" in R.inner_text("#hud-time-label").lower(), False)
        shot(R, "results")

        # -- the replay
        R.click("#hub-tabs [data-tab=replay]")
        R.wait_for_selector("#rp-turn button")
        check("the replay offers the whole game and each turn", R.inner_text("#rp-turn").split(), ["Whole", "game", "1", "2"])
        for view in ("timeline", "aligned", "metro", "spring", "collapsed"):
            R.click("#rp-type [data-v=%s]" % view)
            for turn in "012":
                if R.get_attribute("#rp-turn [data-v='%s']" % turn, "aria-pressed") != "true":
                    R.click("#rp-turn [data-v='%s']" % turn)
                R.evaluate("stopReplay()")
                got = R.evaluate("[$('rp-stage').querySelectorAll('svg').length > 0, $('rp-stage').querySelectorAll('.tl-caught, .rm-caught').length > 0]")
                check("%s draws %s" % (view, "turn " + turn if turn > "0" else "the whole game"), got, [True, turn != "2"])
                if turn < "2":
                    shot(R, "replay-%s-%s" % (view, turn))
        R.click("#rp-type [data-v=timeline]")
        R.click("#rp-turn [data-v='1']")
        R.evaluate("stopReplay()")
        check("a turn begins where everyone stood", R.evaluate("replay.lanes.map(l => [l.steps[0].title, l.steps[0].t])"), [["Coffee", 0]] * 3)
        same = R.evaluate("""(() => { const [t] = replay.race.turns, at = n => replay.lanes.find(l => l.name === n).steps.findLast(s => s.title === t.page).t;
            return Math.abs(at(t.by_name) - t.secs); })()""")
        check("the catch falls where the hunter's route says", same < 0.6)

        # -- the same rules again, with where they are heading on show
        race = R.evaluate("S.race")
        R.evaluate("race => playAgain(race)", race)
        check("Play again fills setup in", (R.input_value("#c-start"), R.input_value("#c-turn"), R.input_value("#c-limit")), ("Coffee", "5", "20"))
        R.click("#c-settings-btn")
        R.click("#c-show-target")
        check("the rule can be turned on", R.evaluate("cfg.show_target"))
        R.click("#c-cancel")
        H1.set_viewport_size({"width": 1280, "height": 860})
        R.evaluate("""() => post("/start_race", { kind: "rabbit", start: "Coffee", lang: "en", show_target: true, time_limit: 9,
            targets: ["Chess", "Opera", "Penguin"] })""")
        for pg in pages.values():
            pg.wait_for_function("id => S.raceId && S.raceId !== id", arg=race["race_id"])
        r, h1, h2 = roles()
        pages[h1].wait_for_function("S.race.rabbit && S.race.rabbit.target")
        pages[h1].wait_for_timeout(500)
        check("then hunters see where the rabbit is heading",
              "heading for " + pages[r].evaluate("S.race.rabbit.target") in pages[h1].inner_text("#goal"))
        shot(pages[h1], "hunter-told")
        go(pages[r], "Italy")
        for pg in pages.values():
            pg.wait_for_function("stageMode === 'hub' && S.done", timeout=20000)
        check("the whole game's time runs out for everyone", pages[h1].inner_text("#results-pane h2").strip(), "Time's up")
        check("and nobody gave up", pages[h1].evaluate("Object.values(S.snap.race.results).map(r => r.finished)"), [True] * 3)
        pages[h1].click("#hub-lobby")
        pages[h1].wait_for_selector("#past-slot .past-row")
        shot(pages[h1], "lobby")
        check("the lobby gives the winner's points", bool(re.search(r"🥇 %s\s+1 point" % r, pages[h1].inner_text("#past-slot .past-row >> nth=0"))))
        check("no page errors", errs, [])
        b.close()
finally:
    proc.terminate()
    proc.wait(10)
    shutil.rmtree(tmp, ignore_errors=True)

print("\n%d failed" % len(fails) if fails else "\nall passed")
sys.exit(1 if fails else 0)
