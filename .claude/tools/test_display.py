# -*- coding: utf-8 -*-
"""The room screen, /display, issue #61.

It watches without a seat, a Rabbit game and a Scavenger one included; while anyone races, nothing it is sent names a page
the race keeps to itself; it goes from lobby to race to results and on without
being touched; eight players and the longest titles fit a 1920 by 1080 screen;
and a real decoder reads its QR code. With it, what the results on a wall made
matter: a locked phone is still racing for five minutes, the others can say
that somebody has left, and whoever arrives after the end lands on the results.

Starts its own game on a free port and a fresh data folder. Needs Playwright
with a Chromium, and a QR decoder:

    pip install playwright zxing-cpp pillow && playwright install chromium
    python .claude/tools/test_display.py

Set WIKIRACE_CHROME to a Chromium binary if Playwright's own is not where it
expects, and WIKIRACE_SHOTS to a folder to keep a picture of each screen.
Wikipedia is never reached. Prints PASS/FAIL per check and exits non-zero on
failure.
"""
import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

import zxingcpp
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
SCRATCH = tempfile.mkdtemp(prefix="wikirace-display-")
SHOTS = os.environ.get("WIKIRACE_SHOTS")
CODE = "fig tree"
fails = []


def check(label, got, want=True):
    ok = got == want
    if not ok:
        fails.append(label)
    print(("PASS " if ok else "FAIL ") + label + " -> " + repr(got))


# ---------------------------------------------------------------- when a race is over
sys.path.insert(0, ROOT)
import wikirace  # noqa: E402

RID = "r1"


def game(*names):
    st = wikirace.GameState("host", 0)
    st.races[RID] = {"race_id": RID, "start": "A", "target": "B", "results": {}, "created": time.time()}
    st.active_race_id = RID
    for n in names:
        p = st.player("sid" + n)
        p.name, p.run = n, {"race_id": RID, "path": ["A", "Secret"], "clicks": 1, "done": False}
    return st, st.races[RID], [st.locals["sid" + n] for n in names]


def finish(race, p):
    p.run.update(done=True, finished=True)
    race["results"][p.name.lower()] = {"name": p.name, "finished": True, "clicks": 1, "elapsed": 9.0,
                                       "path": ["A", "B"], "times": [0, 9]}


st, race, (ada, kody) = game("Ada", "Kody")
finish(race, ada)
check("one still racing: not over", st.race_over(race), False)
kody.run = None
check("one still in the countdown: not over", st.race_over(race), False)
kody.name = "Ada"
check("a second browser under a finisher's name holds nothing up", st.race_over(race))

for phone, wait in ((True, wikirace.QUIET_PHONE), (False, wikirace.QUIET_RACER)):
    st, race, (ada, kody) = game("Ada", "Kody")
    finish(race, ada)
    kody.phone, who = phone, "a phone" if phone else "a laptop"
    kody.last_seen -= wait - 5
    st.prune_locals()
    check("%s quiet for just under %d s is still racing" % (who, wait), st.race_over(race), False)
    kody.last_seen -= 10
    st.prune_locals()
    check("and just over, is not", st.race_over(race))
    st.player("sidKody")
    check("coming back, they are racing again, and the routes go", st.race_over(race), False)

st, race, (ada, kody) = game("Ada", "Kody")
finish(race, ada)
kody.run.update(done=True, gave_up=True)
late = st.player("sidLate")
check("somebody who arrives after the end does not reopen it", st.race_over(race))
check("and has a run that is already over", late.run["done"] and late.run["late"])


# ---------------------------------------------------------------- the game
def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


PORT = free_port()
BASE = "http://127.0.0.1:%d" % PORT
QCODE = CODE.replace(" ", "%20")
log = open(os.path.join(SCRATCH, "log.txt"), "w", encoding="utf-8")
# A rabbit's head start is shortened, so that nobody has to wait for a catch.
FAST = "import sys; sys.path.insert(0, %r); import wikirace as w; w.RABBIT_SAFE = w.RABBIT_CATCH_BACK = 1; w.main()" % ROOT
proc = subprocess.Popen([sys.executable, "-c", FAST, "--host", "--port", str(PORT), "--code", CODE,
                         "--room", "display", "--no-discovery", "--no-browser", "--data-dir", SCRATCH],
                        stdout=log, stderr=subprocess.STDOUT)


def get(path):
    return urllib.request.urlopen(BASE + path + ("&" if "?" in path else "?") + "code=" + QCODE, timeout=10)


def post(where, sid, **body):
    req = urllib.request.Request("%s/api%s?sid=%s&code=%s" % (BASE, where, sid.split()[0], QCODE), data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=10).read())


def frame():
    """The first thing the room screen is sent, as text."""
    with get("/api/display") as r:
        return r.readline().decode()


def seats():
    return json.loads(urllib.request.urlopen(BASE + "/healthz", timeout=10).read())["players"]


for _ in range(100):
    try:
        seats()
        break
    except OSError:
        time.sleep(.1)

LONG = "List of the longest place names in the United Kingdom of Great Britain and Northern Ireland"
NAMES = ["Ada", "Boris", "Cleopatra the Magnificen", "Dev", "Eli", "Fay", "Gus", "Kody"]
ROUTE = ["Octopus", "Secret squid", "Venice", "Secret glass"]


def start(sid="Ada", **rules):
    race = dict({"start": "Octopus", "target": "Isaac Newton", "kind": "advanced", "checkpoints": ["Venice"]}, **rules)
    return post("/start_race", sid, **race)["race"]


def progress(sid, path):
    post("/progress", sid, path=path, article=path[-1], clicks=len(path) - 1, elapsed=len(path) * 9.5,
         times=[i * 9.5 for i in range(len(path))])


def rabbit_game(target="Burrow %d", **rules):
    """Start one, with everybody on the first page. Returns the rabbit and the hunters."""
    start(kind="rabbit", checkpoints=[], time_limit=1200, turn_limit=300,
          targets=[target % i for i in range(40)], **rules)
    for n in NAMES:
        progress(n, ["Octopus"])
    return runner()


def runner():
    who = json.loads(frame().removeprefix("data: "))["race"]["rabbit"]["name"]
    return who, [n for n in NAMES if n != who]


def pick(who):
    """The rabbit's browser chooses its target, as pickGoal does."""
    r = json.loads(get("/api/state?sid=" + who.split()[0]).read())["race"]["rabbit"]
    post("/progress", who, path=["Octopus"], article="Octopus", times=[0], clicks=0, elapsed=1,
         goal={"turn": r["turn"], "title": r["choices"][0]})
    return r["choices"][0]


def splash(pg):
    """What the splash says, once it has landed, and whether all of it is on the screen."""
    pg.wait_for_selector("#fanfare .ff-page", state="visible", timeout=8000)
    pg.wait_for_timeout(700)
    return pg.evaluate("""() => {
      const f = document.getElementById("fanfare"), fits = [...f.querySelectorAll(".pill")].every(e => {
        const r = e.getBoundingClientRect();
        return r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight;
      });
      return [f.querySelector(".ff-page span:last-child").innerText, f.innerText.split("\\n"), fits];
    }""")


def finish_by(sid, path, secs):
    return post("/finish", sid, path=path, clicks=len(path) - 1, elapsed=secs,
                times=[secs * i / (len(path) - 1) for i in range(len(path))])


def cut(pg):
    """Whatever sticks out of the screen, or out of the box it is in."""
    return pg.evaluate("""() => {
      const out = [], room = document.getElementById("room"), all = room.getBoundingClientRect();
      if (room.scrollHeight > room.clientHeight + 1 || room.scrollWidth > room.clientWidth + 1) out.push("room");
      for (const c of room.querySelectorAll(".card, .room-route, .room-rules, .awards")) {
        const r = c.getBoundingClientRect();
        if (!r.width) continue;
        if (r.bottom > all.bottom + 1 || r.right > all.right + 1 || r.left < all.left - 1) out.push("outside: " + c.className);
        if (c.scrollHeight > c.clientHeight + 1 || c.scrollWidth > c.clientWidth + 1) out.push("cut: " + c.className + " " + c.id + " " + c.textContent.slice(0, 30));
      }
      return out;
    }""")


def shot(pg, name):
    png = pg.screenshot()
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        open(os.path.join(SHOTS, name + ".png"), "wb").write(png)
    return [b.text for b in zxingcpp.read_barcodes(Image.open(io.BytesIO(png)))]


def showing(pg, section):
    try:
        pg.wait_for_selector("#room-" + section, state="visible", timeout=8000)
        return True
    except Exception:
        return False


def wikipedia(route):
    route.fulfill(json={"parse": {"title": "Page", "text": {"*": "<p>Some words.</p>"}, "links": [], "sections": []},
                        "query": {"pages": []}}, headers={"Access-Control-Allow-Origin": "*"})


try:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("WIKIRACE_CHROME") or None)
        ctx = b.new_context(viewport={"width": 1920, "height": 1080})
        ctx.route("**/*.wikipedia.org/**", wikipedia)
        tv = ctx.new_page()
        errors = []
        tv.on("pageerror", lambda e: errors.append(str(e)))

        # -------------------------------------------------------- opening it
        tv.goto(BASE + "/display")
        check("without the code, it asks for one", tv.locator("input[name=code]").count(), 1)
        tv.fill("input[name=code]", CODE)
        tv.click("button")
        check("typing it opens the room screen", showing(tv, "lobby"))
        tv.wait_for_selector("#room-lobby .room-qr")
        check("and seats nobody", seats(), 0)

        for n in NAMES:
            post("/name", n, name=n)
        for n in NAMES[:5]:
            post("/ready", n, value=True)
        tv.wait_for_function("document.querySelectorAll('#room-lobby .row').length === 8")
        check("the lobby fits", cut(tv), [])
        found = shot(tv, "lobby")
        check("a decoder reads one address", len(found), 1)
        check("and it carries the code", found[0].endswith("/?code=" + QCODE))
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            check("at the address this machine is reached at", "//%s:" % s.getsockname()[0] in found[0])

        # -------------------------------------------------------- positions hidden
        start(show_positions=False, lost=True, starts=["Secret start %d" % i for i in range(9)], time_limit=300)
        check("a race takes the screen over by itself", showing(tv, "race"))
        for n in NAMES[1:]:
            post("/start_page", n)
            progress(n, ["Secret start 1", "Secret squid"])
        finish_by("Ada", ["Secret start 0", "Venice", "Secret glass", "Isaac Newton"], 40.0)
        said = frame()
        check("hidden: no page anyone was on is sent", "Secret" in said, False)
        check("nor anything a route could be read from", [k for k in ("path", "times", "starts", "scroll", "article") if '"%s"' % k in said], [])
        check("the finisher's place and time are", '"elapsed": 40.0' in said)
        tv.wait_for_function("document.body.innerText.includes('1st')")
        check("the race fits", cut(tv), [])
        check("its QR code reads", shot(tv, "race-hidden"), found)

        # -------------------------------------------------------- positions shown, and everything long
        stops = [LONG[:-2] + " %d" % i for i in range(6)]
        start(start=LONG, target=LONG + " (disambiguation)", checkpoints=stops, checkpoint_slots=[1, 2, 3, 4, 5, 6], time_limit=600, ban_hubs=True,
              allow_back=False, allow_find=False, allow_peek=False, toc=3)
        for n in NAMES:
            progress(n, ["Octopus", LONG + " again"])
        said = frame()
        check("shown: where they are is sent", LONG + " again" in said)
        check("but not where they have been", "Octopus" in said, False)
        tv.wait_for_function("document.querySelector('#room-race .at')?.innerText.startsWith('List of')")
        check("the longest race fits", cut(tv), [])
        shot(tv, "race-long")

        # -------------------------------------------------------- Rabbit
        r, hunters = rabbit_game()
        burrow = pick(r)
        tv.wait_for_selector(".room-chase")
        progress(r, ["Octopus", "Secret squid"])
        progress(r, ["Octopus", "Secret squid", "Venice"])
        tv.wait_for_function("document.querySelector('.room-chase .page').innerText === 'Venice'")
        said = frame()
        check("the target is not sent to the wall", "Burrow" in said, False)
        check("nor where the rabbit has been", "Secret squid" in said, False)
        check("it names the rabbit", tv.inner_text(".room-chase .who").startswith("🐇 %s is the rabbit, and is on" % r))
        check("and counts for them", "2 points · 2 articles this turn" in tv.inner_text(".room-chase .sub"))
        check("everybody else has a card", tv.locator("#room-race .room-cards .card").count(), 7)
        check("the turn's clock, then the game's", [t[:2] for t in tv.locator(".room-tally .figs, .room-tally b").all_inner_texts()], ["4:", "19"])
        check("the chase fits", cut(tv), [])
        check("its QR code reads", shot(tv, "rabbit"), found)
        tv.wait_for_function("!document.querySelector('.room-chase').innerText.includes('safe for')")
        progress(hunters[0], ["Octopus", "Venice"])
        progress(hunters[0], ["Octopus", "Venice", "Vienna"])     # away, or they are caught straight back
        words = splash(tv)
        shot(tv, "rabbit-catch")
        check("a catch fills the screen", (words[0].replace("\n", " "), words[2]), ("%s caught %s" % (hunters[0], r), True))
        check("saying where, and who runs now", words[1][-2:], ["on Venice", hunters[0] + " is the rabbit now"])
        tv.wait_for_selector("#fanfare", state="hidden", timeout=8000)
        check("and the turn joins the line", tv.locator(".room-route.turns .pill").count(), 2)
        tv.reload()
        tv.wait_for_selector(".room-chase")
        tv.wait_for_timeout(1500)
        check("a screen opened later doesn't announce it again", tv.locator("#fanfare .ff-page").count(), 0)
        for i in range(5):          # a longer line than fits, with the longest page there is
            r, hunters = runner()
            nxt = "Cleopatra the Magnificen" if r != "Cleopatra the Magnificen" else hunters[0]
            time.sleep(1.1)
            progress(r, ["Octopus", LONG + " %d" % i])
            progress(nxt, ["Octopus", LONG + " %d" % i])
            progress(nxt, ["Octopus", LONG + " %d" % i, LONG + " away %d" % i])
        words = splash(tv)
        check("the longest names and page fit in the splash", words[2])
        shot(tv, "rabbit-catch-long")
        tv.wait_for_selector("#fanfare", state="hidden", timeout=8000)
        check("a long chase fits", cut(tv), [])
        check("each turn in the line keeps its time and a short name", tv.evaluate("""[...document.querySelectorAll('.room-route.turns .pill .nm')]
              .filter(e => !e.innerText.includes('Cleopatra') && e.scrollWidth > e.clientWidth + 1).length"""), 0)
        check("and says how many turns came before", "3 before" in tv.inner_text(".room-route.turns"))
        shot(tv, "rabbit-long")

        r, hunters = rabbit_game(LONG + " Burrow %d", show_target=True)
        burrow = pick(r)
        tv.wait_for_function("t => document.querySelector('.room-chase .sub b')?.innerText === t", arg=burrow)
        check("when hunters may know the target, so may the wall", "heading for " + burrow in tv.inner_text(".room-chase .sub"))
        check("and still not what it could have been", len(set(re.findall(r"Burrow \d+", frame()))), 1)
        progress(r, ["Octopus", LONG])
        tv.wait_for_selector(".room-chase .page.long")
        check("the longest page and target fit together", cut(tv), [])
        shot(tv, "rabbit-target")
        progress(r, ["Octopus", LONG, burrow])
        words = splash(tv)
        check("getting home fills the screen too", (words[0], words[1][-1], words[2]), (r + " got home", "to " + burrow, True))
        check("and the results follow", showing(tv, "over"))
        tv.wait_for_selector("#fanfare", state="hidden", timeout=8000)
        check("saying how it ended", tv.inner_text("#room-route .end"), "%s got home to %s" % (r, burrow))
        check("with the winner on top", tv.inner_text("#room-order .won"), r + " won")
        check("they fit", cut(tv), [])
        shot(tv, "rabbit-results")

        # -------------------------------------------------------- Scavenger
        # The longest titles in the game's own pool, so the list is as tall as it gets in English.
        with open(os.path.join(ROOT, "ui.html"), encoding="utf-8") as f:
            pool = re.findall('"([^"]+)"', re.search(r"const POOL = \[(.*?)\];", f.read(), re.S)[1])
        things = sorted(pool, key=len)[-20:]
        start(kind="scavenger", checkpoints=[], time_limit=600, list=things)
        for i, n in enumerate(NAMES):
            post("/progress", n, path=["Octopus"] + things[:i], article="Venice", clicks=i, elapsed=30.0, times=[0] * (i + 1),
                 found=[{"title": t, "t": 5} for t in things[:i]])
        tv.wait_for_function("document.querySelector('#room-race').innerText.includes('7/20')")
        check("everyone's finds are counted", sorted(re.findall(r"(\d+)/20 found", " ".join(tv.inner_text("#room-race .room-cards").split()))),
              [str(i) for i in range(8)])
        post("/finish", "Ada", path=["Octopus"] + things, clicks=20, elapsed=90.0, times=[0] * 21, found=[{"title": t, "t": 80} for t in things])
        tv.wait_for_function("document.querySelector('#room-race .card.home')")
        check("and an early finish out of the whole list", "1st 20/20" in " ".join(tv.inner_text("#room-race .card.home").split()))
        check("the whole list is up, and doesn't say what has been found", tv.locator("#room-race .room-hunt span").all_inner_texts(), things)
        check("where they found them is not sent", '"found"' in frame(), False)
        check("it fits", cut(tv), [])
        shot(tv, "scavenger")
        start(kind="scavenger", checkpoints=[], time_limit=600, list=["%s the longer %d" % (t, i) for i, t in enumerate(things)])
        for n in NAMES:
            progress(n, ["Octopus"])
        tv.wait_for_function("document.querySelector('#room-race .room-hunt').innerText.includes('longer 19')")
        check("a list of longer titles fits too", cut(tv), [])
        shot(tv, "scavenger-long")

        # -------------------------------------------------------- saying somebody left
        start()
        for n in NAMES:
            progress(n, ROUTE[:3] if n != "Dev" else ROUTE[:2])
        tv.wait_for_function("document.querySelector('#room-race .at')?.innerText === 'Venice'")
        shot(tv, "race-shown")
        for i, n in enumerate(n for n in NAMES if n != "Dev"):
            finish_by(n, ROUTE + ["Secret %d" % i, "Isaac Newton"], 90.0 + 11 * i)
        check("Dev is still racing, so the routes wait", '"path"' in frame(), False)
        dev = next(x for x in json.loads(get("/api/state?sid=Ada").read())["peers"] if x["name"] == "Dev")["id"]
        for n in ("Ada", "Boris", "Eli"):
            post("/vote_out", n, id=dev)
        post("/vote_out", "Eli", id=dev)
        post("/vote_out", "Eli", id=dev)
        check("a vote can be taken back, and three of seven isn't enough", '"path"' in frame(), False)
        post("/vote_out", "Fay", id=dev)
        check("four is", '"path"' in frame())
        check("the results take the screen over", showing(tv, "over"))
        tv.wait_for_function("replay.playing && replay.t > replay.end * .45")
        check("the replay plays, on the timeline, and names where they are",
              tv.locator("#rp-stage svg text", has_text="Secret").count() > 0)
        check("the results fit", cut(tv), [])
        check("their QR code reads", shot(tv, "results"), found)
        progress("Dev", ROUTE[:3])
        check("Dev clicks: racing again, and the routes go", '"path"' in frame(), False)
        check("the screen goes back to the race", showing(tv, "race"))
        post("/give_up", "Dev", path=ROUTE[:3], clicks=2, elapsed=80.0, times=[0, 20, 50])
        check("and to the results when Dev gives up", showing(tv, "over"))
        tv.wait_for_timeout(600)
        check("eight lanes fit", cut(tv), [])
        shot(tv, "results-eight")

        # -------------------------------------------------------- choosing the view
        tv.mouse.move(1300, 500)
        tv.click('#rp-type button[data-v="aligned"]')
        tv.wait_for_timeout(900)
        check("a route map can be picked", tv.locator("#rp-stage .rm-map").count(), 1)
        check("and fits", cut(tv), [])
        shot(tv, "results-map")
        tv.reload()
        showing(tv, "over")
        tv.wait_for_selector("#rp-stage .rm-map")
        check("and is remembered", tv.evaluate("replay.mapType"), "aligned")
        check("without changing the player's own", tv.evaluate("localStorage.wr_routes || null"), None)

        # -------------------------------------------------------- beside a player, in one browser
        me = ctx.new_page()
        me.on("pageerror", lambda e: errors.append(str(e)))
        tv.evaluate("localStorage.setItem('wr_name', 'Laptop')")
        me.goto(BASE + "/?code=" + QCODE)
        me.wait_for_selector("#hub", state="visible")
        check("arriving after the end lands on the results", me.locator("#results-pane .result-row").count(), 8)
        check("and leaves the room screen on them", tv.locator("#room-over").is_visible())
        me.wait_for_function("S.snap.me.name === 'Laptop'")
        phone = b.new_context()
        phone.route("**/*.wikipedia.org/**", wikipedia)
        guest = phone.new_page()
        guest.goto(re.sub(r"//[^/]+", "//127.0.0.1:%d" % PORT, found[0]))
        check("scanning it lands in the game, with no code to type", guest.locator("#lobby").count(), 1)
        guest.wait_for_function("S.snap")
        guest.evaluate("post('/name', {name: 'Zoe'})")
        guest.close()
        phone.close()
        start(allow_peek=True)
        me.wait_for_function("S.running", timeout=15000)
        me.wait_for_function("S.snap.my_run && S.snap.my_run.path.length", timeout=15000)
        before = me.evaluate("[S.snap.me.name, S.snap.my_run.race_id, S.snap.peers.length]")
        tv.reload()
        check("the next race takes the screen back", showing(tv, "race"))
        check("the player beside it keeps their name and run", me.evaluate("[S.snap.me.name, S.snap.my_run.race_id, S.snap.peers.length]"), before)
        for n in NAMES:
            progress(n, ["Octopus"])
        me.evaluate("post('/peek_vote', {value: 'yes'})")
        for n in NAMES:
            post("/peek_vote", n, value="yes")
        # Zoe's page is closed and never votes, so the others say so.
        zoe = [x["id"] for x in json.loads(get("/api/state?sid=Ada").read())["peers"] if x["name"] not in NAMES + ["Laptop"]]
        me.wait_for_selector(".ask-out")
        for z in zoe:
            me.click('.ask-out[data-id="%s"]' % z)
            for n in NAMES:
                post("/vote_out", n, id=z)
        me.wait_for_function("S.snap.race.peek")
        check("a reveal vote passes with the room screen open", True)
        me.close()

        # -------------------------------------------------------- other screens, other themes
        for w, h in ((1280, 720), (3840, 2160), (1366, 768)):
            tv.set_viewport_size({"width": w, "height": h})
            tv.wait_for_timeout(150)
            box = tv.locator("#room").bounding_box()
            check("it fills %d by %d" % (w, h), abs(min(w / 853, h / 480) * 853 - box["width"]) < 3 and box["x"] > -2 and box["y"] > -2)
        check("no errors on either page", errors, [])
        b.close()
finally:
    proc.kill()
    proc.wait()
    log.close()
    shutil.rmtree(SCRATCH, ignore_errors=True)

print("\n%s" % ("FAILED: " + ", ".join(fails) if fails else "all good"))
sys.exit(bool(fails))
