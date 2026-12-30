# -*- coding: utf-8 -*-
"""A phone player is at no disadvantage (and issue #48).

Two halves. The server's: the page arrives compressed and is kept by a browser
that has it, a player whose phone was locked comes back to their run, and a
report that arrives late is not counted in the next race. The browser's, in an
emulated phone: the target and every button the race allows are on the screen
and big enough to press, the text comes before the infobox, wide tables scroll,
find and Contents are there exactly when the rules say so, the phone's own Back
stays in the race, and a win survives the Wi-Fi dropping at the finish.

Starts its own game on a free port and a fresh data folder, so it runs from any
checkout. Needs Playwright with a Chromium:

    pip install playwright && playwright install chromium
    python .claude/tools/test_phone.py

Set WIKIRACE_CHROME to a Chromium binary if Playwright's own is not where it
expects. Wikipedia is never reached.

Prints PASS/FAIL per check and exits non-zero on failure.
"""
import gzip
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
CHROME = os.environ.get("WIKIRACE_CHROME") or None
SCRATCH = tempfile.mkdtemp(prefix="wikirace-phone-")
READY = re.compile(r"UI ready at http://localhost:(\d+)/")
ME, KODY = "phoneseat1", "sidKody"

fails = []


def check(label, got, want=True):
    ok = got == want
    if not ok:
        fails.append("%s: got %r want %r" % (label, got, want))
    print(("PASS " if ok else "FAIL ") + label + " -> " + repr(got))


# ---------------------------------------------------------------- a player who was away
sys.path.insert(0, ROOT)
import wikirace  # noqa: E402

st = wikirace.GameState("host", 0)
st.races["r1"] = {"race_id": "r1", "start": "A", "target": "B", "results": {}, "created": time.time()}
st.active_race_id = "r1"
p1 = st.player("sleepy")
p1.name, p1.run = "Kody", {"race_id": "r1", "path": ["A", "C"], "clicks": 1, "done": False}
p1.last_seen -= wikirace.LOCAL_PLAYER_GRACE + 1
st.prune_locals()
check("a phone locked for a minute has left the table", "sleepy" in st.locals, False)
back = st.player("sleepy")
check("it comes back as the same player", back.id == p1.id and back.name, "Kody")
check("with the run it was on", (back.run or {}).get("path"), ["A", "C"])
back.last_seen -= wikirace.LOCAL_PLAYER_GRACE + 1
st.prune_locals()
other = st.player("other")
other.name, other.run = "Kody", {"race_id": "r1", "path": ["A"], "clicks": 0, "done": False}
check("but not if somebody took the name into the race meanwhile", st.player("sleepy").run, None)


# ---------------------------------------------------------------- the game
def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


lines, said, port = [], threading.Event(), []
proc = subprocess.Popen([sys.executable, os.path.join(ROOT, "wikirace.py"), "--host", "--port", str(free_port()),
                         "--room", "phone", "--no-discovery", "--data-dir", SCRATCH],
                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                        env=dict(os.environ, WIKIRACE_NO_BROWSER="1", PYTHONUNBUFFERED="1"))


def drain():
    for line in proc.stdout:
        lines.append(line)
        m = READY.search(line)
        if m and not port:
            port.append(int(m.group(1)))
            said.set()
    said.set()


threading.Thread(target=drain, daemon=True).start()
said.wait(12)
if not port:
    proc.kill()
    sys.exit("server did not start: " + "".join(lines)[-1500:])
BASE = "http://127.0.0.1:%d" % port[0]


def post(path, sid, body=None):
    req = urllib.request.Request("%s/api%s?sid=%s" % (BASE, path, sid), data=json.dumps(body or {}).encode(),
                                 headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=10).read())


def get(path, **headers):
    try:
        r = urllib.request.urlopen(urllib.request.Request(BASE + path, headers=headers), timeout=10)
    except urllib.error.HTTPError as e:      # urllib calls a 304 an error
        r = e
    return r.status if hasattr(r, "status") else r.code, r.headers, r.read()


stop = threading.Event()


def keep_kody():
    while not stop.wait(3):
        try:
            urllib.request.urlopen("%s/api/state?sid=%s" % (BASE, KODY), timeout=10).read()
        except Exception:
            pass


# ---------------------------------------------------------------- a Wikipedia of our own
# An infobox first, as Wikipedia has it, a phrase half inside a link, a table
# wider than any phone with a link in its last cell, and enough text to scroll.
FILLER = "<p>" + "Words about nothing much, one after another. " * 40 + "</p>"


def article(title):
    cells = "".join("<td>%s</td>" % ("wide cell %d" % i) for i in range(14))
    return ('<div class="mw-parser-output"><table class="infobox"><tbody>' +
            "<tr><th>Fact</th><td>Figure</td></tr>" * 40 + "</tbody></table>"
            '<p>%s is a page with a <a href="/wiki/Middle" title="Middle">midd</a>le of its own, and the caf\u00e9 is next to '
            '<a href="/wiki/Goal" title="Goal">the end</a>.</p>' % title + FILLER +
            '<div class="mw-heading"><h2 id="One">One</h2></div>' + FILLER * 3 +
            '<table class="plain"><tbody><tr>%s<td><a id="last" href="/wiki/Goal">last</a></td></tr></tbody></table>' % cells +
            '<div class="mw-heading"><h2 id="Two">Two</h2></div><p>The middle again.</p>' + FILLER * 3 + "</div>")


def wikipedia(route):
    q = {k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlparse(route.request.url).query).items()}
    if q.get("action") == "parse":
        d = {"parse": {"title": q["page"], "text": {"*": article(q["page"])}}}
    elif q.get("meta") == "siteinfo":
        d = {"query": {"namespaces": {}, "namespacealiases": []}}
    else:
        d = {"query": {"pages": {"1": {"pageid": 1, "title": (q.get("titles") or "X").split("|")[0]}}}}
    route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body=json.dumps(d))


STOPS = ["Middle"]


def begin(pg, **rules):
    """A race the page has entered and drawn the first article of."""
    before = pg.evaluate("() => S.raceId")
    post("/start_race", KODY, dict({"start": "Start", "target": "Goal", "lang": "en", "kind": "advanced"}, **rules))
    pg.wait_for_function("old => S.raceId !== old && S.running && !S.loading && S.path.length", arg=before, timeout=20000)


def visible(pg, sel):
    return pg.locator(sel).is_visible()


DOCK = """() => [...document.querySelectorAll('#dock > button')].filter(b => b.getClientRects().length).map(b => {
  const r = b.getBoundingClientRect();
  return { name: b.innerText.trim(), w: r.width, h: r.height, on: r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight };
})"""


def dock(pg):
    return [b["name"].split("\n")[-1] for b in pg.evaluate(DOCK)]


try:
    code, head, body = get("/", **{"Accept-Encoding": "gzip"})
    plain = get("/")[2]
    check("the page comes compressed", head.get("Content-Encoding"), "gzip")
    check("and is the same page", gzip.decompress(body) == plain)
    check("in under a third of the size", len(body) * 3 < len(plain) + 30000)
    code, head2, body = get("/", **{"If-None-Match": head["ETag"]})
    check("a browser that has it is told to keep it", (code, len(body)), (304, 0))
    check("something else that can't unzip still gets the page", plain[:15], b"<!DOCTYPE html>")

    post("/name", KODY, {"name": "Kody"})
    threading.Thread(target=keep_kody, daemon=True).start()

    with sync_playwright() as p:
        b = p.chromium.launch(**({"executable_path": CHROME} if CHROME else {}))
        ctx = b.new_context(viewport={"width": 360, "height": 640}, device_scale_factor=2, is_mobile=True, has_touch=True)
        ctx.route("**/*.wikipedia.org/**", wikipedia)
        pg = ctx.new_page()
        errs, asked = [], []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("dialog", lambda d: (asked.append(d.message), d.dismiss()))
        pg.add_init_script("localStorage.setItem('wr_sid','%s'); localStorage.setItem('wr_name','Phoebe');" % ME)
        pg.goto(BASE)
        pg.wait_for_function("() => S.snap && S.snap.me.name === 'Phoebe'")

        # ---- the lobby
        check("lobby: the dock sets up a race and lists the players", dock(pg), ["Set up race", "Players"])
        pg.tap("#btn-new")
        pg.tap(".mode[data-mode=advanced]")
        check("setup: Start is on the screen without scrolling",
              pg.evaluate("() => { const r = $('c-go').getBoundingClientRect(); return r.top > 0 && r.bottom <= innerHeight; }"))
        check("setup: the keyboard waits to be asked for", pg.evaluate("document.activeElement.tagName") != "INPUT")
        check("setup: fields are big enough that iOS doesn't zoom",
              pg.evaluate("[...document.querySelectorAll('input')].every(i => parseFloat(getComputedStyle(i).fontSize) >= 16)"))
        pg.tap("#c-cancel")

        # ---- a race that allows everything
        begin(pg, checkpoints=STOPS, checkpoint_slots=[0], toc=3, allow_tables=True, time_limit=1200)
        post("/progress", KODY, {"article": "Elsewhere", "clicks": 3, "path": ["Start", "Elsewhere"], "times": [0, 5], "elapsed": 6})
        pg.wait_for_selector(".mp .at")
        check("race: every button has its name", dock(pg), ["Back", "Contents", "Find", "Reveal", "Give up", "Players"])
        buttons = pg.evaluate(DOCK)
        check("race: every button is on the screen", all(x["on"] for x in buttons))
        check("race: and big enough for a thumb", all(x["h"] >= 44 and x["w"] >= 44 for x in buttons))
        check("race: the target is on the screen in full",
              pg.evaluate("() => { const t = document.querySelector('#goal .target'), r = t.getBoundingClientRect(); "
                          "return r.left >= 0 && r.right <= innerWidth && t.scrollWidth <= t.clientWidth && t.textContent; }"), "Goal")
        check("race: so is the stop", visible(pg, ".cps .cp") and visible(pg, ".cpcount"))
        check("race: and where the others are", pg.inner_text(".mp .at"), "Elsewhere")
        check("race: nothing makes the page wider than the phone", pg.evaluate("document.documentElement.scrollWidth"), 360)
        check("race: the article has most of the screen",
              pg.evaluate("$('article-wrap').clientHeight / innerHeight > .6"))

        # ---- the article
        check("article: the text comes before the infobox",
              pg.evaluate("() => { const w = document.querySelector('#article .wiki'); "
                          "return w.querySelector('p').getBoundingClientRect().top < w.querySelector('.infobox').getBoundingClientRect().top; }"))
        check("article: a wide table scrolls, so its last link can be reached",
              pg.evaluate("() => { $('last').scrollIntoView({ block: 'center', inline: 'center', behavior: 'instant' }); "
                          "const r = $('last').getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth; }"))

        # ---- contents
        pg.tap("#btn-toc")
        pg.wait_for_function("getComputedStyle($('toc-panel')).transform === 'none'")
        check("contents: opens with the sections", pg.locator("#toc-panel a").all_inner_texts(), ["One", "Two"])
        pg.tap("#toc-panel a >> nth=1")
        pg.wait_for_function("Math.abs($('Two').getBoundingClientRect().top - $('article-wrap').getBoundingClientRect().top) < 40")
        check("contents: goes there and gets out of the way",
              pg.evaluate("!$('toc-panel').classList.contains('open') && $('scrim').hidden"))

        # ---- find on page
        pg.evaluate("$('article-wrap').scrollTo({ top: 0, behavior: 'instant' })")
        pg.tap("#btn-find")
        check("find: ready to type", pg.evaluate("document.activeElement.id"), "find-q")
        pg.fill("#find-q", "middle")
        check("find: a word half inside a link still counts", pg.inner_text("#find-n"), "1/2")
        pg.tap("#find-next")
        check("find: the next one is brought into view",
              pg.evaluate("() => { const r = find.hits[1].getBoundingClientRect(); return r.top > 0 && r.bottom < innerHeight; }"))
        pg.fill("#find-q", "CAFE")
        check("find: accents and capitals don't matter", pg.inner_text("#find-n"), "1/1")
        pg.fill("#find-q", "zebra")
        check("find: says when there is nothing", pg.inner_text("#find-n"), "none")
        pg.tap("#find-close")

        # ---- holding a link
        link = pg.locator("#article a[data-page=Middle]").first
        box = link.bounding_box()
        cdp = ctx.new_cdp_session(pg)
        at = [{"x": box["x"] + box["width"] / 2, "y": box["y"] + box["height"] / 2}]
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": at})
        pg.wait_for_function("$('toast').classList.contains('show') && /Middle/.test($('toast').textContent)", timeout=3000)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        pg.wait_for_timeout(300)
        check("holding a link names its page", pg.inner_text("#toast"), "Goes to Middle")
        check("and is not a click", pg.evaluate("S.clicks"), 0)

        # ---- the phone's own Back
        link.tap()
        pg.wait_for_function("!S.loading && S.path.length === 2")
        check("the checkpoint splash leaves the top of the page to read, and the dock to press",
              pg.evaluate("() => { const r = document.querySelector('.ff-page').getBoundingClientRect(), "
                          "l = document.querySelector('.ff-line').getBoundingClientRect(); "
                          "return r.top > innerHeight / 2 && l.bottom <= $('dock').getBoundingClientRect().top; }"))
        check("a tap is a click", pg.evaluate("[S.clicks, S.current]"), [1, "Middle"])
        pg.tap("#btn-menu")
        pg.evaluate("history.back()")
        pg.wait_for_function("!$('side').classList.contains('open')")
        check("Back closes the drawer first", pg.evaluate("S.path.length"), 2)
        pg.evaluate("history.back()")
        pg.wait_for_function("!S.loading && S.path.length === 1")
        check("then goes back a page, still in the race", pg.evaluate("[S.current, S.running]"), ["Start", True])

        # ---- giving up is asked about
        pg.tap("#btn-giveup")
        check("Give up asks first", asked, ["Give up on this race?"])
        check("and no means no", pg.evaluate("S.running"))

        # ---- the Wi-Fi goes at the finish
        pg.evaluate("navigate('Middle', true)")
        pg.wait_for_function("!S.loading && S.path.length === 2")
        dropped = []
        pg.route("**/api/finish*", lambda r: (dropped.append(1), r.abort()) if len(dropped) < 3 else r.continue_())
        pg.evaluate("navigate('Goal', true)")
        pg.wait_for_function("stageMode === 'hub'", timeout=15000)
        check("a finish the Wi-Fi swallowed is sent again until it lands", len(dropped), 3)
        won = json.loads(get("/api/state?sid=" + ME)[2])
        check("and it counted", [r["finished"] for r in won["race"]["results"].values() if r["name"] == "Phoebe"], [True])
        old = won["race"]["race_id"]
        pg.evaluate("dismissFanfare()")

        # ---- a race that allows nothing
        begin(pg, allow_back=False, allow_find=False, allow_peek=False, show_positions=False, toc=0)
        post("/progress", KODY, {"article": "Secret", "clicks": 1, "path": ["Start", "Secret"], "times": [0, 5], "elapsed": 6})
        pg.wait_for_selector(".mp")
        check("strict race: what isn't allowed isn't there", dock(pg), ["Give up", "Players"])
        check("strict race: nobody's page is given away", "Secret" in pg.inner_text("#miniplayers"), False)
        pg.evaluate("navigate('Middle', true)")
        pg.wait_for_function("!S.loading && S.path.length === 2")
        pg.evaluate("history.back()")
        pg.wait_for_function("/No going back/.test($('toast').textContent)")
        check("strict race: the phone's Back can't get round the rule", pg.evaluate("[S.current, S.running]"), ["Middle", True])

        # ---- late reports
        late = post("/give_up", ME, {"race_id": old, "elapsed": 1, "clicks": 1, "path": ["Start"], "times": [0]})
        check("a report for the last race isn't counted in this one", late.get("error"), "that race is over")

        # ---- coming back to a dead connection
        pg.evaluate("() => { window.oldStream = stream; stream.onmessage = null; stream.onerror = null; }")
        pg.evaluate("window.dispatchEvent(new Event('online'))")
        pg.wait_for_function("stream && stream !== oldStream && stream.readyState === 1")
        check("waking up opens a new connection and closes the dead one", pg.evaluate("oldStream.readyState"), 2)

        # ---- sideways
        pg.set_viewport_size({"width": 740, "height": 330})
        pg.wait_for_timeout(200)
        side = pg.evaluate("() => { const r = $('dock').getBoundingClientRect(); return r.left > innerWidth / 2 && r.height === innerHeight; }")
        check("sideways: the dock stands along the edge", side)
        pg.set_viewport_size({"width": 844, "height": 390})
        pg.wait_for_timeout(200)
        check("sideways: a wide phone is still a phone", pg.evaluate("PHONE.matches") and visible(pg, "#btn-menu"))
        check("sideways: the article has the room", pg.evaluate("$('article-wrap').clientWidth > 700"))
        check("no errors on the page", errs, [])
        ctx.close()

        # ---- a desktop has none of it
        pg = b.new_page(viewport={"width": 1280, "height": 800})
        pg.route("**/*.wikipedia.org/**", wikipedia)
        pg.add_init_script("localStorage.setItem('wr_name','Desk')")
        pg.goto(BASE)
        pg.wait_for_function("() => S.snap && S.snap.me.name === 'Desk' && S.running && !S.loading && S.path.length", timeout=20000)
        check("desktop: no phone buttons", [s for s in ("#btn-menu", "#btn-toc", "#btn-find", "#miniplayers", "#theme-sec") if visible(pg, s)], [])
        check("desktop: the infobox stays where Wikipedia puts it",
              pg.evaluate("() => { const k = document.querySelector('#article .mw-parser-output').children; return k[0].className; }"), "infobox")
        check("desktop: the theme switch is in the top bar", pg.evaluate("$('theme').parentNode.id"), "dock")
        b.close()
finally:
    stop.set()
    proc.kill()
    proc.wait()
    shutil.rmtree(SCRATCH, ignore_errors=True)

print("\n" + ("ALL PASS" if not fails else "%d FAILED:\n  " % len(fails) + "\n  ".join(fails)))
sys.exit(1 if fails else 0)
