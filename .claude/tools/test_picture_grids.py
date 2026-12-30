# -*- coding: utf-8 -*-
"""A box of several pictures in an article keeps them inside it (issue #60).

It takes the game's own styles out of ui.html and lays out the markup Wikipedia
sends for such a box, with the styles Wikipedia sends along with it, so it needs
Playwright with a Chromium but neither a server nor the internet:

    pip install playwright && playwright install chromium
    python .claude/tools/test_picture_grids.py

Set WIKIRACE_CHROME to a Chromium binary if Playwright's own is not where it
expects. Prints PASS/FAIL per check and exits non-zero on failure.
"""
import os
import re
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
CHROME = os.environ.get("WIKIRACE_CHROME") or None
with open(os.path.join(HERE, "..", "..", "ui.html"), encoding="utf-8") as f:
    CSS = "\n".join(re.findall(r"<style>(.*?)</style>", f.read(), re.S))

# These arrive inside the article, after the game's own, so they win a tie.
THEIRS = """<style>.mw-parser-output .tmulti .multiimageinner{display:flex;flex-direction:column}
.mw-parser-output .tmulti .trow{display:flex;flex-direction:row;clear:left;flex-wrap:wrap;width:100%;box-sizing:border-box}
.mw-parser-output .tmulti .tsingle{margin:1px;float:left}
@media all and (max-width:720px){
.mw-parser-output .tmulti .thumbinner{width:100%!important;box-sizing:border-box;max-width:none!important;align-items:center}
.mw-parser-output .tmulti .trow{justify-content:center}
.mw-parser-output .tmulti .tsingle{float:none!important;max-width:100%!important;box-sizing:border-box;text-align:center}}</style>"""
# A picture with a shape of its own, since height: auto goes by that.
PICTURE = "data:image/svg+xml,%%3Csvg xmlns='http://www.w3.org/2000/svg' width='%d' height='%d'/%%3E"


def grid(rows, height):
    """Rows of picture widths, all the pictures in a row `height` tall."""
    wide = max(sum(w + 4 for w in row) for row in rows)
    out = '<div class="thumb tmulti tright"><div class="thumbinner multiimageinner" style="width:%dpx;max-width:%dpx">' % (wide, wide)
    for row in rows:
        out += '<div class="trow">' + "".join(
            '<div class="tsingle" style="width:%dpx;max-width:%dpx"><div class="thumbimage" style="height:%dpx;overflow:hidden">'
            '<span><a href="#"><img src="%s" width="%d" height="%d"></a></span></div></div>' % (w + 2, w + 2, height, PICTURE % (w, height), w, height)
            for w in row) + "</div>"
    return out + '<div class="trow"><div class="thumbcaption">Nine pictures of different things</div></div></div></div>'


GRIDS = {
    "nine, too wide": grid([[122, 115, 114], [125, 114, 112], [115, 123, 113]], 114),
    "two, too wide": grid([[200, 150]], 140),
    "two, narrow": grid([[90, 80]], 80),
}
MEASURE = """() => {
  const box = document.querySelector(".thumb").getBoundingClientRect(), problems = [];
  for (const i of document.querySelectorAll("img, .thumbcaption")) {
    const r = i.getBoundingClientRect();
    if (r.right > box.right + .5 || r.left < box.left - .5) problems.push("runs out by " + Math.round(r.right - box.right));
    if (i.tagName !== "IMG") continue;
    const want = i.getAttribute("width") / i.getAttribute("height");
    if (Math.abs(r.width / r.height - want) > .04) problems.push("a picture is stretched");
  }
  for (const t of document.querySelectorAll(".thumbimage"))
    if (t.getBoundingClientRect().bottom - t.querySelector("img").getBoundingClientRect().bottom > 1) problems.push("a gap under a picture");
  return problems;
}"""
ROWS = """() => [...document.querySelectorAll(".trow")].filter(t => t.querySelector("img")).map(t =>
  new Set([...t.querySelectorAll("img")].map(i => Math.round(i.getBoundingClientRect().top))).size)"""

fails = 0


def check(label, got, want):
    global fails
    fails += got != want
    print(("PASS " if got == want else "FAIL ") + label + " -> " + repr(got))


with sync_playwright() as p:
    b = p.chromium.launch(**({"executable_path": CHROME} if CHROME else {}))
    for where, width, holder in [("race", 1280, '<div id="article"><div class="wiki">%s</div></div>'),
                                 ("watching", 1280, '<div class="spec-view" style="width:480px"><div class="inner"><div class="wiki">%s</div></div></div>'),
                                 ("phone", 390, '<div id="article"><div class="wiki">%s</div></div>')]:
        pg = b.new_page(viewport={"width": width, "height": 800})
        for name, html in GRIDS.items():
            pg.set_content("<!doctype html><style>" + CSS + "</style>" + 
                           holder % ('<div class="mw-parser-output">' + THEIRS + html + "<p>Words beside it.</p></div>"))
            pg.wait_for_function("() => [...document.images].every(i => i.complete && i.naturalWidth)")
            check("%s: %s: inside its box" % (where, name), pg.evaluate(MEASURE), [])
            if where != "phone":
                check("%s: %s: each row stays one row" % (where, name), set(pg.evaluate(ROWS)), {1})
        pg.close()
    b.close()
sys.exit(1 if fails else 0)
