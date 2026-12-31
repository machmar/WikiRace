# -*- coding: utf-8 -*-
"""Foul play (issue #3), the half players see: setup, the hand, every card on an
article, on a player's box and on the room screen, coins, a reload, a phone, and
the results.

Three browsers and a room screen play through a server of this test's own, with
Wikipedia stubbed. The server is started with one thing added: a way to deal a
player the cards a check is about. Needs Playwright, like test_typeahead.py; set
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
import time
import urllib.parse
import urllib.request

from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SHOTS = os.environ.get("WIKIRACE_SHOTS")
fails = []


def check(label, got, want=True):
    ok = got == want
    print(("PASS " if ok else "FAIL ") + label + ("" if ok else " -> got %r want %r" % (got, want)), flush=True)
    if not ok:
        fails.append(label)


LINKS = ["Italy", "Rome", "Oslo", "Vienna", "Fog", "Whale", "Cheese", "Volcano", "Moss", "Pulsar"]


def wikipedia(route):
    q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(route.request.url).query))
    if q.get("action") == "parse":
        t = q["page"]
        # Only Pulsar links to the target.
        links = [x for x in LINKS if x != t] + (["Neutron star"] if t == "Pulsar" else [])
        para = "<p>%s is a page with a good many ordinary words on it. It was first written down in the year 1897 by somebody in a hurry. " % t
        body = {"parse": {"title": t, "text": {"*": '<div class="mw-parser-output">' + para + "See " + ", ".join(
            '<a href="/wiki/%s">%s</a>' % (x.replace(" ", "_"), x) for x in links) + ".</p>" +
            "".join('<h2 id="s%d">Section %d</h2><p>Plenty more words to read here about nothing in particular, and then some.</p>' % (i, i) * 1 + "<p>Filling.</p>" * 6
                    for i in range(12)) + "</div>"}}}
    else:
        pages = {}
        for i, t in enumerate(q.get("titles", "").split("|")):
            p = pages[str(i)] = {"title": t, "length": 1000 + len(t), "description": "Thing called " + t[::-1]}
            if q.get("prop") == "links":
                p["links"] = [{"title": q["pltitles"]}] if t == "Pulsar" and q.get("pltitles") == "Neutron star" else []
            if q.get("prop") == "linkshere":
                p["linkshere"] = [{"title": "Pulsar"}, {"title": "Moss"}]
        body = {"query": {"pages": pages}}
    route.fulfill(status=200, content_type="application/json", body=json.dumps(body))


GIVE = r"""
import sys; sys.path.insert(0, %r); import wikirace as w
act = w.Foul.act
def give(self, field, pid, ask):
    if ask.get("do") == "give":
        f = self.players[pid]
        f["hand"] = [dict(self.held(c.strip("*")), **({"table": True} if "*" in c else {})) for c in ask["card"].split(",") if c]
        if ask.get("what"): f["coins"] = int(ask["what"])
        return {"ok": True}
    if ask.get("do") == "robin": self.robin = pid; return {"ok": True}
    if ask.get("do") == "wipe":
        for f in self.players.values(): f.update(hits=[], trap=None, cloak=0.0, bluff=None)
        return {"ok": True}
    return act(self, field, pid, ask)
w.Foul.act = give
w.main()
""" % ROOT

tmp = tempfile.mkdtemp(prefix="wikirace-foul-")
with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
proc = subprocess.Popen([sys.executable, "-c", GIVE, "--host", "--port", str(port), "--room", "foul", "--no-discovery", "--data-dir", tmp],
                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                        env=dict(os.environ, WIKIRACE_NO_BROWSER="1", PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8"))
for line in proc.stdout:
    m = re.search(r"UI ready at http://localhost:(\d+)/", line)
    if m:
        break
else:
    sys.exit("server did not start")
server_said = []
threading.Thread(target=lambda: [server_said.append(x) for x in proc.stdout], daemon=True).start()
BASE = "http://127.0.0.1:" + m.group(1)

try:
    with sync_playwright() as p:
        chrome = os.environ.get("WIKIRACE_CHROME")
        b = p.chromium.launch(**({"executable_path": chrome} if chrome else {}))
        errs, pages = [], {}

        def open_page(name, path="/", **ctx):
            pg = b.new_context(**dict({"viewport": {"width": 1280, "height": 860}}, **ctx)).new_page()
            pg.on("pageerror", lambda e: errs.append(name + ": " + str(e)))
            if path == "/":
                pg.add_init_script("localStorage.setItem('wr_sid','foulseat%s');localStorage.setItem('wr_name','%s');" % (name, name))
            pg.set_default_timeout(8000)
            pg.route("**/*.wikipedia.org/**", wikipedia)
            pg.goto(BASE + path)
            pages[name] = pg
            return pg

        def shot(pg, name):
            if SHOTS:
                os.makedirs(SHOTS, exist_ok=True)
                pg.screenshot(path=os.path.join(SHOTS, "foul-%s.png" % name))

        ada, ben, kim = open_page("Ada"), open_page("Ben"), open_page("Kim")
        for pg in (ada, ben, kim):
            pg.wait_for_function("S.snap && S.snap.peers.length === 2")
        tv = open_page("TV", "/display", viewport={"width": 1706, "height": 960})

        # ---- setting one up -------------------------------------------------
        ada.click("#btn-new")
        check("six games to pick from", ada.locator(".mode").count(), 6)
        shot(ada, "modes")
        ada.click('[data-mode="foul"]')
        check("no checkpoints and no argument about winning", ada.evaluate("[...document.querySelectorAll('#config-overlay .race')].every(e => e.offsetParent === null)"))
        ada.fill("#c-start", "Italy"), ada.fill("#c-target", "Neutron star")
        ada.click("#c-settings-btn"), ada.click("#c-state")
        ada.click("#c-cards .dd-btn"), ada.wait_for_timeout(450), ada.click("#c-cards .dd-item >> nth=5")
        check("the settings are said on the fold", all(t in ada.inner_text("#c-settings-sum") for t in ("cards shown", "at most 5 cards on you")))
        shot(ada, "setup")
        ada.click("#c-state"), ada.click("#c-cards .dd-btn"), ada.wait_for_timeout(450), ada.click("#c-cards .dd-item >> nth=0")
        ada.click("#c-go") if ada.locator("#c-go:not([disabled])").count() else ada.click("#c-anyway a")
        for pg in (ada, ben, kim):
            pg.wait_for_selector("#cd-hand .pill")
        check("your hand is there in the countdown", ben.locator("#cd-hand .pill:not(.fp-coins)").count() in (5, 6, 7))
        check("and the two bounties", ben.locator("#cd-hand .fp-coins").count(), 2)
        shot(ben, "countdown")
        for pg in (ada, ben, kim):
            pg.wait_for_function("S.running && S.current === 'Italy' && S.snap.foul", timeout=15000)
        for pg in (ada, ben, kim):
            pg.wait_for_function("S.snap.peers.length === 2 && S.snap.peers.every(p => p.article && p.view && p.view.w)")
        ids = ada.evaluate("Object.fromEntries([[S.snap.me.name, S.snap.me.id], ...S.snap.peers.map(p => [p.name, p.id])])")

        def give(pg, cards, coins=3):
            pg.evaluate("([card, what]) => post('/foul', { race_id: S.raceId, do: 'give', card, what })", [cards, str(coins)])
            pg.wait_for_function("n => S.snap.foul.hand.filter(h => h.id !== 'robin').length === n", arg=len(cards.split(",")) if cards else 0)

        def wipe():
            ada.evaluate("post('/foul', { race_id: S.raceId, do: 'wipe' })")
            for q in (ada, ben, kim):
                q.wait_for_function("!S.snap.foul.hits.length && S.snap.peers.every(p => !(p.hits || []).length)")

        def play(pg, card, on=None, then=None):
            """Play a card the way a player does: open the hand, press it, press who."""
            give(pg, card)
            pg.click("#btn-cards")
            pg.click(".fp-card[data-id]")
            if on:
                pg.click('[data-on="%s"]' % (ids[on] if on in ids else on))
            else:
                pg.click('[data-do="play"]')
            if then:
                pg.click(then)
            pg.wait_for_selector("#cards-overlay", state="detached")

        box = lambda pg, who: '%s [data-p="%s"]' % ("#room-race" if pg is tv else "#racers", ids[who])
        cls = lambda pg, sel: pg.evaluate("s => (document.querySelector(s) || {}).className || ''", sel)
        has = lambda pg, who, c: pg.wait_for_selector(box(pg, who) + "." + c, timeout=6000) is not None

        # ---- the easy cards -------------------------------------------------
        check("a racer has a box of their own", " fp" in cls(ada, box(ada, "Ben")))
        ada.click("#btn-cards")
        shot(ada, "hand")
        ada.keyboard.press("Escape")
        check("Escape puts the hand away", ada.locator("#cards-overlay").count(), 0)
        for card in ("blur", "font", "redact", "hide", "invert"):
            play(ada, card, "Ben")
            ben.wait_for_selector("#article-wrap.fx-" + card)
            check(card + " is on Ben's page, list and the room screen", (has(ada, "Ben", "fx-" + card), has(tv, "Ben", "fx-" + card)), (True, True))
        check("and not on anybody else's", (cls(kim, "#article-wrap"), "fx-" in cls(tv, box(tv, "Kim"))), ("", False))
        shot(ben, "piled-up"), shot(tv, "tv-piled-up")
        wipe()
        play(ada, "hide", "Ben")
        ben.wait_for_selector(".fx-hide")
        colour = "e => getComputedStyle(document.querySelector(e)).color"
        check("hidden links look like the text", ben.evaluate(colour, '.wiki a[data-page]') == ben.evaluate(colour, ".wiki p"))
        wipe(), play(ada, "invert", "Ben")
        ben.wait_for_selector(".fx-invert .fw")
        check("inverted links are only underlined", ben.evaluate("(() => { const a = getComputedStyle(document.querySelector('.wiki a[data-page] .fw')), p = getComputedStyle(document.querySelector('.wiki p .fw')); return a.color === p.color && a.backgroundColor === p.backgroundColor && getComputedStyle(document.querySelector('.wiki a[data-page]')).textDecorationLine === 'underline'; })()"))
        wipe(), play(ada, "redact", "Ben")
        ben.wait_for_selector(".fx-redact .fw.r")
        part = ben.evaluate("document.querySelectorAll('.wiki .fw.r').length / document.querySelectorAll('.wiki .fw').length")
        check("about a third of the words are barred, and no link", (.2 < part < .45, ben.locator("a .fw.r").count()), (True, 0))
        check("the article still says what it said", "It was first written down in the year 1897" in ben.evaluate("document.querySelector('.wiki').textContent"))
        ben.click('.wiki a[data-page="Rome"]')
        ben.wait_for_function("S.current === 'Rome'")
        check("clicking on shakes it off at once", cls(ben, "#article-wrap"), "")
        wipe(), play(ada, "colours", "Ben", '[data-scheme="light"]')
        ben.wait_for_function("document.body.dataset.theme === 'light'")
        check("New colours changes the box too", (has(ada, "Ben", "in-light"), has(tv, "Ben", "in-light")), (True, True))
        ben.click('#theme [data-theme="dark"]')
        ada.wait_for_function("!document.querySelector('.in-light')")
        check("until they change it back, and then it stays back", (ben.wait_for_timeout(900), ben.evaluate("document.body.dataset.theme"))[1], "dark")

        # ---- the ones that cover the page -----------------------------------
        def clock(pg):
            return pg.evaluate("elapsed()")
        for left, cost in ((0, 0), (3, 10), (6, 20)):
            wipe(), play(ada, "cookie", "Ben")
            ben.wait_for_selector("#fp-cover .toggle")
            if left == 6:
                shot(ben, "cookie")
                check("the page behind is out of reach, the top bar isn't", ben.evaluate("[document.getElementById('article-wrap').inert, document.getElementById('btn-giveup').offsetParent !== null]"), [True, True])
            for i in range(6 - left):
                ben.locator("#fp-cover .toggle").nth(i).click()
            before = clock(ben)
            ben.click("#fp-save")
            check("%d cookies left on cost %d seconds" % (left, cost), round(clock(ben) - before) in (cost, cost + 1))
            check("and the page is back", (ben.locator("#fp-cover").is_visible(), ben.evaluate("document.getElementById('article-wrap').inert")), (False, False))
        ben.wait_for_timeout(300)
        t = clock(ben)
        ben.reload()
        ben.wait_for_function("S.running && S.current === 'Rome'")
        check("a reload doesn't give the time back", clock(ben) > t - 2)
        wipe(), play(ada, "captcha", "Ben")
        ben.wait_for_selector(".fp-nine")
        shot(ben, "captcha"), has(tv, "Ben", "fp") and tv.wait_for_selector(box(tv, "Ben") + " .fp-cap")
        solve = "() => { const want = document.querySelector('#fp-cover h2').textContent.replace('Pick every ', ''); document.querySelectorAll('.fp-nine button').forEach(b => { if (PICTURES[want].some(x => x[0] === b.textContent)) b.click(); }); document.getElementById('fp-check').click(); }"
        ben.click("#fp-check")
        check("a wrong answer gets another grid", ben.inner_text("#fp-cover p"), "Not quite. Try this one.")
        ben.evaluate(solve)
        check("a right one gets one more", ben.inner_text("#fp-cover p"), "One more to be sure.")
        ben.evaluate(solve)
        check("and then it's over", ben.locator("#fp-cover").is_visible(), False)
        wipe(), play(ada, "ransom", "Ben")
        ben.wait_for_selector("#fp-pay")
        tv.wait_for_selector(box(tv, "Ben") + " .fp-bars")
        shot(ben, "ransom"), shot(tv, "tv-ransom")
        had = ada.evaluate("S.snap.foul.coins")
        ben.click("#fp-pay")
        ben.wait_for_selector("#fp-cover", state="hidden")
        ada.wait_for_function("n => S.snap.foul.coins === n + 3", arg=had)
        check("a paid ransom goes to whoever asked for it", True)

        # ---- the fancy cards ------------------------------------------------
        wipe(), play(ada, "flip", "Ben")
        ben.wait_for_selector("#article-wrap.fx-flip")
        check("upside down, here and on the boxes", (has(ada, "Ben", "fx-flip"), has(tv, "Ben", "fx-flip")), (True, True))
        ben.evaluate("S.race.toc = 1; S.snap.race.toc = 1; renderToc()")
        ben.evaluate("document.getElementById('article-wrap').style.scrollBehavior = 'auto'; document.querySelector('#toc-panel a[data-to=s6]').click()")
        ben.wait_for_timeout(100)
        gap = ben.evaluate("document.getElementById('article-wrap').getBoundingClientRect().bottom - document.getElementById('s6').getBoundingClientRect().bottom")
        check("a contents jump lands on its heading, upside down", 0 <= gap <= 60)
        shot(ben, "upside-down")
        wipe(), play(ada, "all", "Ben")
        ben.wait_for_selector(".fx-all")
        ben.click(".wiki p >> nth=0", position={"x": 5, "y": 8})
        check("most words aren't links", (ben.inner_text("#toast"), ben.evaluate("S.current")), ("That isn't really a link", "Rome"))
        play(ada, "hide", "Ben")
        ben.wait_for_selector(".fx-hide")
        check("Hidden links takes its place", "fx-all" in cls(ben, "#article-wrap"), False)
        wipe(), play(ada, "torch", "Ben")
        ben.wait_for_selector("#fp-dark:not([hidden])")
        ben.evaluate("document.getElementById('article-wrap').scrollTop = 0")
        ben.mouse.move(900, 700), ben.wait_for_timeout(100)
        a = ben.locator('.wiki a[data-page="Oslo"]').bounding_box()
        ben.evaluate("([x, y]) => document.elementFromPoint(x, y).dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, clientX: x, clientY: y, detail: 1 }))", [a["x"] + 5, a["y"] + 5])
        check("a link in the dark can't be clicked", (ben.inner_text("#toast"), ben.evaluate("S.current")), ("Too dark to click there", "Rome"))
        lamp = lambda pg: pg.evaluate("s => new DOMMatrix(document.querySelector(s + ' .fp-lamp').style.transform.replace('%', 'px')).m41", box(pg, "Ben"))
        ben.mouse.move(300, 500), tv.wait_for_function("s => { const l = document.querySelector(s + ' .fp-lamp'); return l && parseFloat(l.style.transform.slice(11)) < -8; }", arg=box(tv, "Ben"))
        ben.mouse.move(880, 500), tv.wait_for_function("s => { const l = document.querySelector(s + ' .fp-lamp'); return l && parseFloat(l.style.transform.slice(11)) > 8; }", arg=box(tv, "Ben"))
        check("the light on the box follows the mouse sideways", True)
        shot(ben, "flashlight"), shot(tv, "tv-flashlight")
        ben.mouse.move(a["x"] + 5, a["y"] + 5), ben.mouse.click(a["x"] + 5, a["y"] + 5)
        ben.wait_for_function("S.current === 'Oslo'")
        check("one in the light can, and it's light again", ben.locator("#fp-dark").is_visible(), False)
        wipe(), give(ada, "tomato")
        ada.click("#btn-cards"), ada.click(".fp-card[data-id]"), ada.click('[data-on="%s"]' % ids["Ben"])
        shape = ada.evaluate("(() => { const b = document.getElementById('fp-blank'), v = S.snap.peers.find(p => p.name === 'Ben').view; return Math.abs(b.offsetWidth / b.offsetHeight - v.w / v.h) < .02; })()")
        check("the aim has the shape of their screen", shape)
        shot(ada, "aim")
        blank = ada.locator("#fp-blank").bounding_box()
        ada.mouse.click(blank["x"] + blank["width"] * .25, blank["y"] + blank["height"] * .25)
        ben.wait_for_selector("#fp-splats .fp-tom")
        check("it lands where it was aimed", ben.evaluate("(() => { const t = document.querySelector('#fp-splats .fp-tom').style; return [Math.round(parseFloat(t.left)), Math.round(parseFloat(t.top))]; })()"), [25, 25])
        ada.wait_for_selector(box(ada, "Ben") + " .fp-tom"), tv.wait_for_selector(box(tv, "Ben") + " .fp-tom")
        ben.wait_for_timeout(500)
        shot(ben, "tomato"), shot(tv, "tv-tomato"), shot(ada, "list-tomato")
        a = ben.locator('.wiki a[data-page="Italy"]').bounding_box()
        ben.mouse.click(a["x"] + 5, a["y"] + 5)
        check("a link under it can't be clicked", (ben.inner_text("#toast"), ben.evaluate("S.current")), ("There's a tomato on that link", "Oslo"))
        ben.reload()
        ben.wait_for_selector("#fp-splats .fp-tom")
        check("a reload doesn't wipe it off", ben.evaluate("S.running"))

        # ---- Bluff and Am I close? ------------------------------------------
        wipe(), play(ada, "bluff")
        kim.wait_for_function("S.snap.peers.find(p => p.name === 'Ada').article === 'Pulsar'")
        kim.wait_for_selector(box(kim, "Ada") + ".near .pip")
        kim.wait_for_function("document.getElementById('toast').textContent.includes('Ada is one click from Neutron star!')")
        check("the others are told Ada is one click away", True)
        check("Ada knows better, and nothing says so on the room screen", (ada.evaluate("S.current"), "bluff" in tv.inner_text("#room-race").lower()), ("Italy", False))
        ada.click('.wiki a[data-page="Fog"]')
        kim.wait_for_function("S.snap.peers.find(p => p.name === 'Ada').article === 'Fog'")
        check("it is over with the next click", True)
        play(ada, "close")
        ada.wait_for_function("document.getElementById('toast').textContent.startsWith('No: this page')")
        ada.click('.wiki a[data-page="Pulsar"]'), ada.wait_for_function("S.current === 'Pulsar'")
        play(ada, "close")
        ada.wait_for_function("document.getElementById('toast').textContent.startsWith('Yes: this page')")
        check("Am I close? tells the truth", True)

        # ---- defence --------------------------------------------------------
        wipe(), play(ben, "mirror")
        ben.wait_for_selector(box(ben, "Ben") + " .fp-pip")
        check("only Ben can see the Mirror", ("mirror" in ada.inner_text("#racers").lower(), "mirror" in tv.inner_text("#room-race").lower()), (False, False))
        give(ada, "flip")
        ada.click("#btn-cards"), ada.click(".fp-card[data-id]"), ada.click('[data-on="%s"]' % ids["Ben"])
        ada.wait_for_selector(".fp-glass")
        shot(ada, "mirror")
        ada.wait_for_selector("#article-wrap.fx-flip")
        check("it goes to pieces and the card comes back", (cls(ben, "#article-wrap"), has(tv, "Ada", "fx-flip")), ("", True))
        ada.wait_for_selector(".fp-glass", state="detached")
        check("nothing is left flying about", ada.locator(".fp-fly").count(), 0)
        wipe(), play(ben, "pickpocket"), play(ada, "blur", "Ben")
        ben.wait_for_function("S.snap.foul.hand.some(h => h.card === 'blur' && h.stolen)")
        check("a Pickpocket has the card", True)
        play(ben, "cloak")
        ada.wait_for_function("id => !document.querySelector('#racers [data-p=\"' + id + '\"]')", arg=ids["Ben"])
        tv.wait_for_function("id => !document.querySelector('#room-race [data-p=\"' + id + '\"]')", arg=ids["Ben"])
        give(ada, "blur"), ada.click("#btn-cards"), ada.click(".fp-card[data-id]")
        check("a cloaked player is on nobody's list", (ada.locator('[data-on="%s"]' % ids["Ben"]).count(), ada.locator('[data-on="%s"]' % ids["Kim"]).count()), (0, 1))
        ada.keyboard.press("Escape")
        wipe(), play(ada, "font", "Ben"), play(kim, "torch", "Ben")
        ben.wait_for_selector(".fx-font"), ben.wait_for_selector("#fp-dark:not([hidden])")
        play(ben, "antidote")
        ben.wait_for_function("document.getElementById('article-wrap').className === '' && document.getElementById('fp-dark').hidden")
        check("an Antidote clears the lot", True)

        # ---- the whole table, coins and the shop ----------------------------
        wipe(), give(ada, "blur", 9)
        ada.click("#btn-cards"), ada.click(".fp-card[data-id]")
        check("the price is there before you pay it", ada.inner_text('[data-on="all"] small'), "4 coins")
        shot(ada, "who")
        ada.click('[data-on="all"]')
        ben.wait_for_selector(".fx-blur"), kim.wait_for_selector(".fx-blur")
        check("everyone but Ada", cls(ada, "#article-wrap"), "")
        ada.wait_for_function("S.snap.foul.coins === 5")
        wipe(), give(ada, "blur,flip", 3)
        ada.click("#btn-cards"), ada.click(".fp-card[data-id] >> nth=1"), ada.click('[data-do="sell"]')
        ada.wait_for_function("S.snap.foul.coins === 5 && S.snap.foul.hand.filter(h => h.id !== 'robin').length === 1")
        check("the pawn shop", ada.locator("#cards-overlay").count(), 1)
        check("what you can't afford can't be pressed", ada.evaluate("['pull', 'mirror'].map(c => document.querySelector('[data-buy=' + c + ']').disabled)")[0])
        ada.keyboard.press("Escape")

        seeds = ada.evaluate("Object.fromEntries(['golden', 'hidden', 'quiz'].map((w, i) => [w, Array.from({ length: 60 }, (_, n) => 'Page ' + n).filter(t => pageSeed(t, w) % [3, 4, 4][i] === 0)]))")
        check("gold on about a third of pages, the others a quarter", all(6 <= len(v) <= 34 for v in seeds.values()))
        only = lambda w: next(t for t in seeds[w] if all(t not in seeds[o] for o in seeds if o != w))
        for pg in (ada, kim):
            pg.evaluate("t => navigate(t, true)", only("golden"))
            pg.wait_for_selector("a.fp-gold")
        gold = [pg.get_attribute("a.fp-gold", "data-page") for pg in (ada, kim)]
        check("everyone sees the same golden link", (gold[0] == gold[1], gold[0] != "Neutron star"), (True, True))
        shot(ada, "golden")
        was = ada.evaluate("S.snap.foul.coins")
        ada.click("a.fp-gold"), ada.wait_for_function("n => S.snap.foul.coins >= n + 3", arg=was)
        check("and it pays 3", True)
        ada.evaluate("t => navigate(t, true)", only("hidden")), ada.wait_for_selector(".fp-coin")
        shot(ada, "hidden-coin")
        was = ada.evaluate("S.snap.foul.coins")
        ada.click(".fp-coin"), ada.wait_for_function("n => S.snap.foul.coins === n + 2", arg=was)
        check("a hidden coin pays 2 and is gone", ada.locator(".fp-coin").count(), 0)
        ada.evaluate("t => navigate(t, true)", only("quiz")), ada.wait_for_selector("#fp-quiz:not([hidden])")
        shot(ada, "quiz")
        check("the quiz hides its year among four", ("____" in ada.inner_text("#fp-quiz p"), "1897" in ada.inner_text("#fp-quiz p"), ada.locator("#fp-quiz .hstack button").count()), (True, False, 4))
        was = ada.evaluate("S.snap.foul.coins")
        ada.click('#fp-quiz .hstack button:has-text("1897")'), ada.wait_for_function("n => S.snap.foul.coins === n + 2", arg=was)
        kim.evaluate("t => navigate(t, true)", only("quiz")), kim.wait_for_selector("#fp-quiz:not([hidden])")
        was = kim.evaluate("S.snap.foul.coins")
        kim.click('#fp-quiz .hstack button:not(:has-text("1897"))'), kim.wait_for_timeout(500)
        check("a wrong answer pays nothing", kim.evaluate("S.snap.foul.coins"), was)

        # ---- Robin Hood -----------------------------------------------------
        give(ada, "", 1), give(ben, "", 20), give(kim, "", 5)
        ada.evaluate("post('/foul', { race_id: S.raceId, do: 'robin' })")
        ada.wait_for_function("S.snap.foul.hand.some(h => h.card === 'robin')")
        check("only the holder can tell", kim.evaluate("JSON.stringify(S.snap)").count('"robin"'), 0)
        tv.evaluate("window.flew = []; new MutationObserver(ms => ms.forEach(m => m.addedNodes.forEach(n => n.className && n.className.includes('fp-fly') && window.flew.push(n.textContent)))).observe(document.body, { childList: true })")
        give(kim, "", 0)
        kim.wait_for_function("S.snap.foul.hand.some(h => h.card === 'robin')")
        tv.wait_for_function("window.flew.includes('Robin Hood')")
        check("he jumps to whoever is poorest, for the room to see", True)
        kim.click("#btn-cards"), kim.click(".fp-card.robin"), kim.click('[data-do="play"]')
        ben.wait_for_function("S.snap.foul.coins === 7")
        tv.wait_for_function("window.flew.filter(t => t.startsWith('+')).length === 2")
        for pg in (ada, kim):
            pg.wait_for_function("S.snap.foul.coins === 7")
        check("and robs the richest", [pg.evaluate("S.snap.foul.coins") for pg in (ada, ben, kim)], [7, 7, 7])

        # ---- the powerful cards ---------------------------------------------
        wipe(), give(ada, "", 60)
        ada.evaluate("navigate('Moss', true)"), ada.wait_for_function("S.current === 'Moss' && S.snap.my_run.article === 'Moss'")
        clicks, length = ben.evaluate("[S.clicks, S.path.length]")
        ada.click("#btn-cards"), ada.click('[data-buy="pull"]')
        check("Pull to me costs 12, on everybody", ada.inner_text('[data-do="play"]'), "Buy it for 12 coins")
        ada.click('[data-do="play"]')
        for pg in (ben, kim):
            pg.wait_for_function("S.current === 'Moss'")
        check("a pull is a step on the route but no click", ben.evaluate("[S.clicks, S.path.length]"), [clicks, length + 1])
        check("and there is no way back past it", ben.is_disabled("#btn-back"))
        ben.click('.wiki a[data-page="Whale"]'), ben.wait_for_function("S.current === 'Whale'")
        check("going back says its price", ben.inner_text("#btn-back").strip(), "← Back −5s")
        before = clock(ben)
        ben.click("#btn-back"), ben.wait_for_function("S.current === 'Moss' && !S.loading")
        check("which it costs, and doubles", (round(clock(ben) - before) in (5, 6), ben.inner_text("#btn-back").strip()), (True, "← Back −10s"))
        check("and stops at the pull again", ben.is_disabled("#btn-back"))
        ben.wait_for_function("S.snap.my_run.backs === 1")
        ben.reload(), ben.wait_for_function("S.running && S.current === 'Moss'")
        check("also after a reload, without being pulled twice", (ben.is_disabled("#btn-back"), ben.evaluate("S.backs"), ben.evaluate("S.path.filter(t => t === 'Moss').length")), (True, 1, 1))

        ada.click("#btn-cards"), ada.click('[data-buy="stop"]'), ada.click('[data-do="play"]')
        tv.wait_for_selector(".room-route .stop")
        ben.wait_for_function("document.querySelector('#goal .cp.hit')")
        check("Extra stop: made already by whoever has been there", ada.locator("#goal .cp").count(), 0)
        ben.evaluate("navigate('Cheese', true)"), ben.wait_for_function("S.current === 'Cheese'")
        give(ben, "", 60)
        ben.click("#btn-cards"), ben.click('[data-buy="stop"]'), ben.click('[data-do="play"]')
        ada.wait_for_function("document.querySelector('#goal .cp:not(.hit)') && document.querySelector('#goal .cp').textContent.includes('Cheese')")
        check("somebody else's takes its place, and Ada owes that one", ben.locator("#goal .cp").count(), 0)
        ada.evaluate("navigate('Neutron star', true)"), ada.wait_for_function("S.current === 'Neutron star'")
        ada.wait_for_function("document.getElementById('toast').textContent === 'Still to visit: Cheese'")
        check("the target doesn't count without it", ada.evaluate("S.running"))
        def overlap(w):
            ada.set_viewport_size({"width": w, "height": 860})
            return ada.evaluate('''() => {
              const r = s => document.querySelector(s).getBoundingClientRect(), t = r("#goal .target"), all = ["#hud", "#btn-cards", "#btn-giveup"].map(r);
              return all.some(b => t.left < b.right && b.left < t.right && t.top < b.bottom && b.top < t.bottom) || Math.max(t.right, ...all.map(b => b.right)) > innerWidth || t.width < 20; }''')
        check("the target and every button fit, whatever the window", [w for w in (1600, 1280, 1000, 800, 390, 360) if overlap(w)], [])
        ada.set_viewport_size({"width": 1280, "height": 860})
        shot(ada, "extra-stop"), shot(tv, "tv-extra-stop")
        ada.evaluate("navigate('Cheese', true)"), ada.wait_for_selector("#goal .cp.hit")
        ada.click("#btn-back"), ada.wait_for_function("S.current === 'Neutron star' && !S.loading", timeout=8000)
        ada.wait_for_function("S.done")
        check("made, it stays made after going back", True)
        ada.wait_for_selector("#results-pane .award, #results-pane .awards")
        give(kim, "", 60)
        kim.click("#btn-cards"), kim.click('[data-buy="target"]'), kim.click('[data-do="play"]')
        kim.wait_for_function("document.getElementById('toast').textContent === 'Somebody has reached the target already'")
        check("New target is too late now, and cost nothing", kim.evaluate("S.snap.foul.coins"), 60)

        # ---- the end --------------------------------------------------------
        play(kim, "blur", "Ben")
        ben.wait_for_selector(".fx-blur")
        for pg in (ben, kim):
            pg.once("dialog", lambda d: d.accept())
            pg.click("#btn-giveup")
        check("nothing stays on a page once the run is over", (cls(ben, "#article-wrap"), ben.locator("#btn-cards").is_visible()), ("", False))
        ada.wait_for_function("Object.keys(S.snap.race.results).length === 3")
        ada.wait_for_function("document.getElementById('results-pane').textContent.includes('Dirtiest player')")
        text = ada.evaluate("document.getElementById('results-pane').textContent")
        check("Results has the honours", ("Dirtiest player" in text, "favourite target" in text), (True, True))
        shot(ada, "results"), tv.wait_for_selector("#room-over:not([hidden])"), shot(tv, "tv-over")
        rid = ada.evaluate("S.raceId")
        ada.evaluate("location.hash = '#races?kind=foul'"), ada.wait_for_selector("#racelist:not([hidden])")
        ada.wait_for_function("document.getElementById('rl-list').textContent.includes('Italy')")
        ada.wait_for_function("rid => document.getElementById('rl-list').innerHTML.includes(rid)", arg=rid)
        kim.evaluate("rid => { location.hash = '#race=' + rid; }", rid), kim.wait_for_selector("#racepage-steps table")
        check("a pull is told apart in the steps, with its race's rules above", ("pulled to Moss" in kim.inner_text("#racepage-steps"), "Extra stop at Cheese" in kim.evaluate("document.getElementById('racepage').textContent")), (True, True))
        kim.evaluate("setStage('lobby')")
        check("found again under Every race", ada.inner_text("#rl-kind .on"), "Foul play")

        # ---- New target, on a phone too -------------------------------------
        fona = open_page("Leo", viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, reduced_motion="reduce")
        fona.wait_for_function("S.snap && S.snap.peers.length === 3")
        ada.evaluate("post('/start_race', { kind: 'foul', start: 'Italy', target: 'Neutron star', lang: 'en', targets: ['Volcano'], show_positions: false, see_state: true })")
        for pg in (ada, ben, kim, fona):
            pg.wait_for_function("S.running && S.current === 'Italy' && S.snap.foul && S.raceId !== %r" % rid, timeout=20000)
        for pg in (ada, fona):
            pg.wait_for_function("S.snap.peers.length === 3 && S.snap.peers.every(p => p.article && p.view)")
        ids.update(ada.evaluate("Object.fromEntries(S.snap.peers.map(p => [p.name, p.id]))"))
        check("cards and coins are on show when the race says so", "coins" in ada.inner_text(box(ada, "Leo")) and tv.locator("#room-race .co").count() == 4)
        shot(tv, "tv-state"), shot(ada, "list-state")
        play(ada, "bluff")
        ben.wait_for_selector(box(ben, "Ada") + ".near .pip")
        check("with positions hidden, one click away is still said, and not where", "Pulsar" in ben.inner_text("#racers") or "Pulsar" in ben.inner_text("#ticker"), False)
        check("everything fits a phone", fona.evaluate("document.documentElement.scrollWidth"), 390)
        fona.tap("#btn-cards"), fona.wait_for_selector("#cards-overlay .fp-card")
        check("the hand fills the screen, every button big enough", fona.evaluate("[...document.querySelectorAll('#cards-overlay button')].every(b => b.offsetHeight >= 44)"))
        shot(fona, "phone-hand")
        fona.tap('[data-do="close"]')
        for c in ("torch", "tomato"):
            give(kim, c)
            kim.evaluate("([c, on]) => foulDo({ do: 'play', id: S.snap.foul.hand[0].id, on, x: .5, y: .7 })", [c, ids["Leo"]])
        fona.wait_for_selector("#fp-dark:not([hidden])"), fona.wait_for_selector("#fp-splats .fp-tom")
        shot(fona, "phone-dark")
        # Real touches, so that the page scrolls under them as it does in a hand.
        cdp = fona.context.new_cdp_session(fona)
        def drag(x0, y0, x1, y1):
            for i in range(11):
                cdp.send("Input.dispatchTouchEvent", {"type": "touchMove" if i else "touchStart", "touchPoints": [{"x": x0 + (x1 - x0) * i / 10, "y": y0 + (y1 - y0) * i / 10}]})
                fona.wait_for_timeout(16)
            cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        light = "(() => { const r = document.getElementById('article-box').getBoundingClientRect(); return foul.light && [foul.light[0] + r.left, foul.light[1] + r.top].map(Math.round); })()"
        near = lambda a, b: bool(a) and abs(a[0] - b[0]) < 12 and abs(a[1] - b[1]) < 12
        kim.evaluate("foulDo({ do: 'wipe' })"), fona.wait_for_selector("#fp-dark", state="hidden")
        play(ada, "torch", "Leo"), fona.wait_for_selector("#fp-dark:not([hidden])")
        r = fona.locator('.wiki a[data-page="Oslo"]').bounding_box()
        x, y = r["x"] + r["width"] / 2, r["y"] + r["height"] / 2
        fona.touchscreen.tap(x, y), fona.wait_for_timeout(100)
        check("a tap in the dark brings the light, and isn't a click", (near(fona.evaluate(light), [x, y]), fona.inner_text("#toast"), fona.evaluate("S.current")), (True, "It was dark there. Tap it again", "Italy"))
        drag(200, 550, 200, 400), fona.wait_for_timeout(300)
        check("the light stays with a finger while the page scrolls", (near(fona.evaluate(light), [200, 400]), fona.evaluate("document.getElementById('article-wrap').scrollTop > 50")), (True, True))
        fona.evaluate("document.getElementById('article-wrap').scrollTop = 0"), fona.wait_for_timeout(300)
        fona.touchscreen.tap(x, y), fona.wait_for_timeout(100), fona.touchscreen.tap(x, y)
        fona.wait_for_function("S.current === 'Oslo'")
        check("a second tap follows the link", fona.locator("#fp-dark").is_visible(), False)
        fona.evaluate("post('/foul', { race_id: S.raceId, do: 'give', card: 'tomato', what: '3' })")
        fona.wait_for_function("S.snap.foul.hand.some(h => h.card === 'tomato')")
        fona.tap("#btn-cards"), fona.tap(".fp-card[data-id]"), fona.tap('[data-on="%s"]' % ids["Ben"])
        fona.wait_for_timeout(300)                                          # the sheet slides up
        blank = fona.locator("#fp-blank").bounding_box()
        at = lambda fx, fy: (blank["x"] + blank["width"] * fx, blank["y"] + blank["height"] * fy)
        drag(*at(.5, .5), *at(.25, .3))
        ben.wait_for_selector("#fp-splats .fp-tom")
        check("a tomato dragged with a finger is thrown by letting go", ben.evaluate("(() => { const t = document.querySelector('#fp-splats .fp-tom').style; return [Math.round(parseFloat(t.left)), Math.round(parseFloat(t.top))]; })()"), [25, 30])
        fona.wait_for_timeout(300)
        check("and doesn't press what was behind it", (fona.locator("#cards-overlay").count(), fona.evaluate("S.current")), (0, "Oslo"))
        fona.set_viewport_size({"width": 844, "height": 390})
        fona.evaluate("foul.ui = {}; openCards(); aim(foul.ui, %s)" % json.dumps(ids["Ben"])), fona.wait_for_timeout(300)
        check("the whole aim fits a phone on its side", fona.evaluate("document.getElementById('fp-blank').getBoundingClientRect().bottom <= document.getElementById('fp-middle').getBoundingClientRect().top"))
        shot(fona, "phone-side-aim")
        fona.evaluate("closeCards()"), fona.set_viewport_size({"width": 390, "height": 844})
        kim.evaluate("foulDo({ do: 'wipe' })"), play(ada, "cookie", "Leo")
        fona.wait_for_selector("#fp-cover .toggle")
        shot(fona, "phone-cookie")
        check("the banner can be answered on a phone", fona.evaluate("(() => { const r = document.getElementById('fp-save').getBoundingClientRect(), d = document.getElementById('dock').getBoundingClientRect(); document.getElementById('fp-cover').scrollTop = 9999; return document.getElementById('fp-save').getBoundingClientRect().bottom <= d.top; })()"))
        fona.tap("#fp-yes"), fona.wait_for_selector("#fp-cover", state="hidden")
        give(ada, "", 15), ada.click("#btn-cards"), ada.click('[data-buy="target"]'), ada.click('[data-do="play"]')
        for pg in (ada, ben, kim, fona):
            pg.wait_for_function("S.targetCanon === 'volcano' && document.querySelector('#goal .target').textContent === 'Volcano'")
        check("New target reaches everyone, coins spent", ada.evaluate("S.snap.foul.coins"), 0)
        ada.evaluate("navigate('Neutron star', true)"), ada.wait_for_function("S.current === 'Neutron star'")
        ada.wait_for_timeout(300)
        check("the old one is just a page now", ada.evaluate("S.running"))
        ada.evaluate("navigate('Volcano', true)"), ada.wait_for_function("S.done")
        check("and the new one wins", ada.evaluate("S.snap.race.target"), "Volcano")

        # ---- the other games are as they were --------------------------------
        ada.evaluate("post('/start_race', { kind: 'classic', start: 'Italy', target: 'Whale', lang: 'en' })")
        ada.wait_for_function("S.running && S.race.kind === 'classic'", timeout=20000)
        ada.wait_for_function("S.snap.race.kind === 'classic'")
        check("a Classic race has none of it", ada.evaluate("[document.getElementById('btn-cards').offsetParent === null, document.querySelectorAll('.fp-gold, .fp-coin, .racer.fp').length, document.getElementById('back-cost').textContent]"), [True, 0, ""])
        check("no script errors", errs, [])
        check("no server errors", [x for x in server_said if "error" in x.lower()], [])
        b.close()
finally:
    proc.terminate()
    proc.wait()
    shutil.rmtree(tmp, ignore_errors=True)

print("\n%d failed" % len(fails) if fails else "\nall passed")
sys.exit(1 if fails else 0)
