# -*- coding: utf-8 -*-
"""The checkpoint and finish splashes say the right thing and nothing in them is cut (issue #59).

Needs a game on 8477 - see workflows.md - and Playwright with a Chromium:

    pip install playwright && playwright install chromium
    python .claude/tools/test_splash.py [port]

Set WIKIRACE_CHROME to a Chromium binary if Playwright's own is not where it
expects, and WIKIRACE_SHOTS to a folder to keep a picture of each splash. The
page plays one race on a stubbed Wikipedia, so the first two splashes are the
game's own; the long titles and routes after that are handed to them.

Prints PASS/FAIL per check and exits non-zero on failure.
"""
import json
import os
import sys
import urllib.parse

from playwright.sync_api import sync_playwright

PORT = sys.argv[1] if len(sys.argv) > 1 else "8477"
BASE = "http://127.0.0.1:" + PORT
CHROME = os.environ.get("WIKIRACE_CHROME") or None
SHOTS = os.environ.get("WIKIRACE_SHOTS")

LONG = "List of World Heritage Sites in the United Kingdom"
UNBREAKABLE = "Pneumonoultramicroscopicsilicovolcanoconiosis"
STOPS = ["Physics", "Mathematics", "Astronomy", "Vltava", LONG, "Chemistry"]
SIZES = [(1280, 800), (390, 780), (360, 640), (740, 360)]

# Off the screen, or wider than its own box. A small route pill is allowed its ellipsis.
CUT = """() => [...document.querySelectorAll("#fanfare .pill, #fanfare .card, #fanfare .ff-page span")].filter(e => {
  const b = e.getBoundingClientRect();
  return b.left < 0 || b.right > innerWidth || b.top < 0 || b.bottom > innerHeight ||
         (!e.matches(".chip") && e.scrollWidth > e.clientWidth + 1);
}).map(e => e.textContent)"""
SAYS = """() => ({
  page: document.querySelector("#fanfare .ff-page > span:last-child").textContent,
  pills: [...document.querySelectorAll("#fanfare .pill:not(.ff-page):not(.chip):not(.ff-time)")].map(e => e.textContent),
  route: [...document.querySelectorAll("#fanfare [aria-hidden] .chip")].map(e => e.textContent),
  gaps: document.querySelector("#fanfare").textContent.split("…").length - 1,
  cards: [...document.querySelectorAll("#fanfare .card")].map(e => e.textContent),
})"""


def stub(route):
    title = "Chess"
    for part in route.request.url.split("&"):
        if part.startswith("page="):
            title = urllib.parse.unquote(part[5:]).replace("+", " ").replace("_", " ")
    text = "".join('<p>See <a href="/wiki/Pulsar" title="Pulsar">Pulsar</a>.</p>' for _ in range(12))
    body = ({"parse": {"title": title, "text": {"*": '<div class="mw-parser-output">' + text + "</div>"}}}
            if "action=parse" in route.request.url else {"query": {"pages": {}}})
    route.fulfill(status=200, content_type="application/json", body=json.dumps(body))


fails = 0


def check(label, got, want):
    global fails
    fails += got != want
    print(("PASS " if got == want else "FAIL ") + label + " -> " + repr(got))


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME)
    context = browser.new_context(viewport={"width": 1280, "height": 800})
    context.route("**/w/api.php*", stub)
    context.add_init_script("localStorage.setItem('wr_name', 'Tester')")
    pg = context.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(BASE)
    pg.wait_for_function("() => S.snap")
    pg.evaluate("""() => post("/start_race", { start: "Chess", target: "Pulsar", lang: "en",
      kind: "advanced", checkpoints: ["Physics", "Star"] })""")
    pg.wait_for_function("() => S.running && !!document.querySelector('#article a[data-page]')", timeout=30000)

    def go(title):
        pg.evaluate("t => navigate(t, true)", title)
        pg.wait_for_function("t => !S.loading && S.current === t", arg=title)

    go("Physics")
    said = pg.evaluate(SAYS)
    check("checkpoint: names the page", said["page"], "Physics")
    check("checkpoint: says which and how many are left", said["pills"], ["Checkpoint 1 of 2", "1 to go"])
    check("checkpoint: a click goes through to the page",
          pg.evaluate("() => !document.elementFromPoint(innerWidth / 2, innerHeight / 2).closest('#fanfare')"), True)
    pg.wait_for_function("() => $('fanfare').hidden", timeout=5000)
    check("checkpoint: goes away by itself", pg.evaluate("() => $('fanfare').innerHTML"), "")
    go("Astronomy")
    check("no splash for an ordinary page", pg.evaluate("() => $('fanfare').hidden"), True)
    go("Star")
    check("last checkpoint: points at the target", pg.evaluate(SAYS)["pills"], ["Checkpoint 2 of 2", "Now for Pulsar"])
    pg.evaluate("() => { navigate('Pulsar', true); }")
    pg.wait_for_selector("#fanfare.ff-finish", timeout=10000)
    said = pg.evaluate(SAYS)
    check("finish: names the target", said["page"], "Pulsar")
    check("finish: the whole of a short route", said["route"], ["Chess", "✓ Physics", "Astronomy", "✓ Star"])
    check("finish: place and clicks", [said["cards"][0], said["cards"][2]], ["1st to arrive", "4 clicks"])
    pg.mouse.click(200, 200)
    pg.wait_for_function("() => $('fanfare').hidden", timeout=3000)
    check("finish: a tap puts it away", pg.evaluate("() => $('fanfare').hidden"), True)

    # From here on, the longest things a splash can be asked to say.
    pg.add_style_tag(content="* { animation: none !important; transition: none !important }")
    pg.evaluate("""([stops, target]) => {
      window.wide = Object.assign({}, S.race, { target, checkpoints: stops });
      window.usual = S.race;
      window.trail = ["Holy Roman Emperor"];
      for (const c of stops) trail.push("Page before " + c, c, c);
      trail.push("Neutron star", target);
      window.shortTrail = S.path;
    }""", [STOPS, LONG])

    def show(js):
        pg.evaluate("() => {" + js + "; clearTimeout(fanfare.timer); }")

    LONG_FINISH = "S.race = wide; S.path = trail; celebrateFinish(754.5)"
    show(LONG_FINISH)
    said = pg.evaluate(SAYS)
    check("long route: the start and each checkpoint once", said["route"], ["Holy Roman Emperor"] + ["✓ " + c for c in STOPS])
    check("long route: says where it skipped", said["gaps"], 7)

    for w, h in SIZES:
        pg.set_viewport_size({"width": w, "height": h})
        for name, js in (("checkpoint", "S.race = usual; S.path = shortTrail; celebrateCheckpoint('Physics', ['Physics', 'Star'])"),
                         ("long checkpoint", "S.race = wide; celebrateCheckpoint(%s, ['A'])" % json.dumps(UNBREAKABLE)),
                         ("finish", "S.race = usual; S.path = shortTrail; celebrateFinish(83.4)"),
                         ("long finish", LONG_FINISH)):
            show(js)
            if (name, h) == ("long finish", 360):       # too much for a phone on its side, so it scrolls
                check("%dx%d %s: starts at the top" % (w, h, name),
                      pg.evaluate("() => $('fanfare').querySelector('.pill').getBoundingClientRect().top >= 0"), True)
            else:
                check("%dx%d %s: nothing is cut" % (w, h, name), pg.evaluate(CUT), [])
            for theme in ("dark", "light", "wiki") if SHOTS else ():
                pg.evaluate("t => { document.body.dataset.theme = t; }", theme)
                pg.screenshot(path="%s/%d-%s-%s.png" % (SHOTS, w, name.replace(" ", "-"), theme))
    check("no page errors", errors, [])
    browser.close()

print("\nALL PASS" if not fails else "\n%d FAILED" % fails)
sys.exit(1 if fails else 0)
