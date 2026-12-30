# -*- coding: utf-8 -*-
"""The race's top bar fits the window, and the target in it is whole (issues #48, #49).

Needs a game on 8477 - see workflows.md - and Playwright with a Chromium:

    pip install playwright && playwright install chromium
    python .claude/tools/test_topbar.py [port]

Set WIKIRACE_CHROME to a Chromium binary if Playwright's own is not where it
expects. Wikipedia is stubbed, with headings in the article so that the contents
button is on the bar, because that is the button that pushed Give up off.

Prints PASS/FAIL per check and exits non-zero on failure.
"""
import json
import os
import sys

from playwright.sync_api import sync_playwright

PORT = sys.argv[1] if len(sys.argv) > 1 else "8477"
BASE = "http://127.0.0.1:" + PORT
CHROME = os.environ.get("WIKIRACE_CHROME") or None
SHOTS = os.environ.get("WIKIRACE_SHOTS")

BODY = '<div class="mw-parser-output">' + "".join(
    '<h2 id="s%d">Part %d</h2><p>See <a href="/wiki/Physics" title="Physics">Physics</a>.</p>' % (i, i)
    for i in range(4)) + "</div>"

LONG = "List of World Heritage Sites in the United Kingdom"
ROUTES = {
    "short": ("Chess", ["Physics"], "Pulsar"),
    "issue 49": ("Chess", ["Physics"], "Neutron star"),
    "no stops": ("Chess", [], LONG),
    "six stops": ("Holy Roman Emperor", ["Physics", "Mathematics", "Astronomy", "Vltava", "Prague", "Chemistry"], "Neutron star"),
    "all long": (LONG, [LONG, "Physics"], LONG),
}
WIDTHS = [1600, 1280, 1279, 1200, 1000, 900, 761, 760, 390, 360]

# Drawn and measured in one go, so a snapshot cannot redraw the bar in between.
MEASURE = """([start, stops, target, tally]) => {
  S.startPage = start; S.path = [start];
  renderGoalBar(Object.assign({}, S.race, { start, target, checkpoints: stops }));
  $("hud-time").textContent = "12:34.5"; $("hud-clicks").textContent = "48";
  if (tally) $("btn-peek").innerHTML = '<span class="ico">👁</span><span class="cnt">1/6</span>';
  const box = e => e.getBoundingClientRect();
  // On a phone the route is laid out by the bar itself, the buttons are in the
  // dock along the bottom, and the start is the first page of the trail below.
  const phone = PHONE.matches;
  const bar = $("topbar"), goal = $(phone ? "topbar" : "goal"), t = goal.querySelector(".target");
  const inside = e => box(e).left >= 0 && box(e).right <= innerWidth + .5;
  const shown = [...bar.querySelectorAll("button")].filter(b => box(b).width > 0);
  const problems = [];
  if (bar.scrollWidth > innerWidth) problems.push("bar is " + bar.scrollWidth);
  for (const b of shown) if (!inside(b)) problems.push((b.id || b.title) + " is off screen");
  if (!shown.some(b => b.id === "btn-giveup")) problems.push("no Give up");
  if (t.scrollWidth > t.clientWidth) problems.push("target is shortened");
  if (box(t).right > box(goal).right + .5 || box(t).left < box(goal).left - .5) problems.push("target is cut");
  if (goal.scrollWidth > goal.clientWidth) problems.push("route is " + goal.scrollWidth + " in " + goal.clientWidth);
  if (!phone && box($("goal").children[1]).width < 24) problems.push("start is gone");
  const strip = goal.querySelector(".cps");
  if (stops.length && (!strip || strip.clientWidth < 40)) problems.push("stops are gone");
  const rows = new Set((phone ? shown : shown.concat(t)).map(e => Math.round((box(e).top + box(e).bottom) / 20)));
  if (rows.size > (phone ? 1 : 2)) problems.push("bar takes " + rows.size + " rows");
  return problems;
}"""


def stub(route):
    body = ({"parse": {"title": "Chess", "text": {"*": BODY}}}
            if "action=parse" in route.request.url else {"query": {"pages": {}}})
    route.fulfill(status=200, content_type="application/json", body=json.dumps(body))


fails = 0


def check(label, got, want):
    global fails
    fails += got != want
    print(("PASS " if got == want else "FAIL ") + label + " -> " + repr(got))


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME)
    context = browser.new_context(viewport={"width": 1280, "height": 750})
    context.route("**/w/api.php*", stub)
    context.add_init_script("localStorage.setItem('wr_name', 'Tester')")
    pg = context.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(BASE)
    pg.wait_for_function("() => S.snap")
    # The theme switch's knob slides to its new size, and would be measured on the way.
    pg.add_style_tag(content="* { transition: none !important }")
    pg.evaluate("""() => post("/start_race", { start: "Chess", target: "Pulsar", lang: "en",
      kind: "advanced", checkpoints: ["Physics"], toc: 3 })""")
    pg.wait_for_function("() => S.running && !!document.querySelector('#article a[data-page]')", timeout=30000)
    pg.wait_for_function("() => !$('btn-peek').hidden && !$('btn-toc').hidden", timeout=10000)
    for tally in (False, True):         # a vote in progress makes the reveal button wider
        for w in WIDTHS:
            pg.set_viewport_size({"width": w, "height": 750})
            for name, route in ROUTES.items():
                check("%d wide, %s%s" % (w, name, ", with a vote on" if tally else ""),
                      pg.evaluate(MEASURE, [*route, tally]), [])
                if SHOTS and not tally:
                    pg.screenshot(path="%s/%d-%s.png" % (SHOTS, w, name.replace(" ", "-")),
                                  clip={"x": 0, "y": 0, "width": w, "height": 150})
    check("no page errors", errors, [])
    browser.close()

print("\nALL PASS" if not fails else "\n%d FAILED" % fails)
sys.exit(1 if fails else 0)
