# -*- coding: utf-8 -*-
"""The room screen, /display, issue #61.

It watches without a seat; while anyone races, nothing it is sent names a page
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
proc = subprocess.Popen([sys.executable, os.path.join(ROOT, "wikirace.py"), "--host", "--port", str(PORT), "--code", CODE,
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
