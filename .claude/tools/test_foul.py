# -*- coding: utf-8 -*-
"""Foul play (issue #3), the half the server decides: the deal, every card and
every refusal, traps, coins, prices, Robin Hood, the powerful cards, a second
machine, what other players are told, and points.

Played through the functions with the clock turned by hand, like
test_rabbit.py, so nothing here waits. The last part needs a server, and starts
its own.

Prints PASS/FAIL per check and exits non-zero on failure.
"""
import json
import os
import random
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path.insert(0, ROOT)
import wikirace as w  # noqa: E402

fails = []
clock = [1000.0]
w.now = lambda: clock[0]
w.save_history = lambda st: None


def check(label, got, want=True):
    ok = got == want
    print(("PASS " if ok else "FAIL ") + label + ("" if ok else " -> got %r want %r" % (got, want)))
    if not ok:
        fails.append(label)


class Wire(w.PeerNet):
    """A machine whose messages go straight to the ones it is plugged into."""

    def __init__(self, state):
        self.state, self.process_id, self.others, self.lost = state, "host-" + state.seed_name, [], 0
        self.on_change = lambda: None

    def send(self, msg, to=None):
        if to:
            return
        if self.lost:
            self.lost -= 1
            return
        for other in self.others:
            other.handle(json.loads(json.dumps(dict({"from": "x"}, **msg))), ("1.1.1.1", 1))


class Game:
    def __init__(self, names="Ada Ben Kim Leo", away="", bounties=(), **rules):
        self.net, self.far = Wire(w.GameState("a", 0)), Wire(w.GameState("b", 0))
        self.net.others, self.far.others = [self.far], [self.net]
        self.p = {}
        for net, who in ((self.net, names), (self.far, away)):
            for n in who.split():
                self.p[n] = (net, net.state.player(n))
                self.p[n][1].name, self.p[n][1].streams = n, 1
        self.far.send_hello()
        self.net.send_hello()
        self.race = dict({"race_id": "r", "kind": "foul", "start": "Start", "target": "Target", "created": clock[0],
                          "results": {}, "time_limit": 0, "card_limit": 0, "see_state": False, "show_positions": True,
                          "stop": None, "was": None, "plays": [], "host": "host-a"}, **rules)
        st = self.net.state
        st.races["r"], st.active_race_id = self.race, "r"
        self.foul = st.foul = w.Foul(self.race, ["T%d" % i for i in range(20)], bounties)
        self.foul.few = len(self.p) < 3
        for n, (_, p) in self.p.items():
            self.foul.seat(p.id, n)
        self.foul.robin = None                      # each check that wants him says so
        self.net.send({"type": "race_start", "race": self.race, "from": "x", "name": "Ada"})
        for n in self.p:
            self.go(n, "Page " + n, 0)

    def id(self, n):
        return self.p[n][1].id

    def f(self, n):
        return self.foul.players[self.id(n)]

    def go(self, n, page, click=1):
        net, p = self.p[n]
        p.run = p.run or {"race_id": "r", "clicks": 0, "path": [], "times": [], "finished": False,
                          "gave_up": False, "done": False, "elapsed": 0, "view": {"theme": "dark"}}
        p.run.update(article=page, clicks=p.run["clicks"] + click, path=p.run["path"] + [page], times=p.run["times"] + [1.0])
        net.send_state()
        self.step()

    def quit(self, n):
        self.p[n][1].run.update(gave_up=True, done=True)
        self.p[n][0].send_state()
        self.step()

    def step(self, secs=0.0):
        clock[0] += secs
        self.net.foul_step()

    def do(self, n, do, **ask):
        """What came of it: "ok", or the reason why not."""
        if isinstance(ask.get("on"), str) and ask["on"] in self.p:
            ask["on"] = self.id(ask["on"])
        got = self.net.settle(self.foul, self.id(n), dict(ask, do=do))
        self.step()
        return "ok" if got["ok"] else got["error"]

    def play(self, n, card, on=None, **ask):
        """Put a card in somebody's hand and have them play it."""
        held = self.foul.held(card, **ask.pop("held", {}))
        self.f(n)["hand"] = [held]
        return self.do(n, "play", id=held["id"], on=on, **ask)

    def on(self, n):
        return [h["card"] for h in self.f(n)["hits"]]

    def coins(self, **set_to):
        for n, c in set_to.items():
            self.f(n)["coins"] = c
        return {n: self.f(n)["coins"] for n in self.p}

    def seen(self, viewer, n):
        """A player as another one's browser is told about them."""
        net, me = self.p[viewer]
        return next(p for p in net.state.snapshot(viewer)["peers"] if p["name"] == n)

    def last(self):
        return self.race["plays"][-1]


# ---- the deal ---------------------------------------------------------------
random.seed(1)
hands, robins = [], []
for _ in range(300):
    foul = w.Foul({"race_id": "x", "results": {}, "target": "T"})
    for i in range(5):
        foul.seat(str(i), "P%d" % i)
    robins.append(foul.robin is not None)
    for pid, f in foul.players.items():
        cards = [h["card"] for h in f["hand"]] + ["robin"] * (foul.robin == pid)
        hands.append(sorted(w.FOUL_GROUP[c] for c in cards))
        assert len(set(cards)) == len(cards)
check("everyone is dealt 3 easy, 2 fancy and 1 defence", all(h == ["defence"] + ["easy"] * 3 + ["fancy"] * 2 for h in hands))
check("some races have a Robin Hood and some have none", 0 < sum(robins) < 300)
few = []
for _ in range(100):
    foul = w.Foul({"race_id": "x", "results": {}, "target": "T"})
    foul.few = True
    few += [h["card"] for i in "ab" for h in foul.seat(i, i)["hand"]]
check("no Decoy with nobody to send a card to", "decoy" not in few and "mirror" in few)
check("24 cards, each with a name", (len(w.FOUL_GROUP), set(w.FOUL_GROUP) == set(w.FOUL_NAMES)), (24, True))

# ---- playing on one person --------------------------------------------------
g = Game()
check("a card lands", (g.play("Ada", "blur", "Ben"), g.on("Ben")), ("ok", ["blur"]))
check("it leaves the hand", g.f("Ada")["hand"], [])
check("being hit pays a coin, and playing on one person is free", g.coins(), {"Ada": 3, "Ben": 4, "Kim": 3, "Leo": 3})
check("the same card twice is refused", g.play("Kim", "blur", "Ben"), "Ben has one of those already")
check("a refused card stays in the hand", len(g.f("Kim")["hand"]), 1)
g.play("Ada", "font", "Ben"), g.play("Ada", "tomato", "Ben", x=.2, y=5)
check("cards pile up", g.on("Ben"), ["blur", "font", "tomato"])
check("where a tomato lands is kept on the screen", (g.f("Ben")["hits"][2]["x"], g.f("Ben")["hits"][2]["y"]), (.2, 1.0))
check("a tomato without an aim is refused", g.play("Ada", "tomato", "Kim"), "Pick where it should land")
g.play("Ada", "hide", "Ben"), g.play("Ada", "all", "Ben")
check("of two opposites the newer one stays", g.on("Ben"), ["blur", "font", "tomato", "all"])
g.go("Ben", "Page Ben", 0)
check("going back shakes nothing off", len(g.on("Ben")), 4)
g.go("Ben", "Elsewhere")
check("clicking onwards does, but not the tomato", g.on("Ben"), ["tomato"])
g.step(41)
check("which melts by itself", g.on("Ben"), [])
check("on yourself is refused", g.play("Ada", "blur", "Ada"), "Pick somebody else")
check("on somebody who isn't there is refused", g.play("Ada", "blur", "nobody"), "That player isn't racing right now")
check("New colours to the ones they have is refused", g.play("Ada", "colours", "Ben", scheme="dark"), "Ben is on those colours already")
check("New colours lands", (g.play("Ada", "colours", "Ben", scheme="light"), g.f("Ben")["hits"][0]["scheme"]), ("ok", "light"))
check("and goes when they change it back", (g.do("Ben", "done", id=g.f("Ben")["hits"][0]["id"]), g.on("Ben")), ("ok", []))

g.play("Ada", "cookie", "Kim")
check("one cover at a time", g.play("Ben", "captcha", "Kim"), "Something is covering Kim's page already")
g.go("Kim", "Page Kim 2")
check("a cover isn't shaken off by a click", g.on("Kim"), ["cookie"])
g.do("Kim", "done", id=g.f("Kim")["hits"][0]["id"])
g.play("Ben", "captcha", "Kim")
g.step(46)
check("a cover gives up in the end", g.on("Kim"), [])
g.play("Ada", "blur", "Kim")
g.do("Kim", "done", id=g.f("Kim")["hits"][0]["id"])
check("saying a Blur is dealt with doesn't make it so", g.on("Kim"), ["blur"])

g.quit("Leo")
check("somebody who is out can't be hit", g.play("Ada", "blur", "Leo"), "Leo isn't racing right now")
check("nor play", g.play("Leo", "blur", "Ada"), "You can only do that while you're racing")

g = Game(card_limit=2)
g.play("Ada", "blur", "Ben"), g.play("Ada", "hide", "Ben")
check("the race's limit holds", g.play("Ada", "font", "Ben"), "Ben has enough to deal with")
check("an opposite takes a place rather than another", g.play("Ada", "all", "Ben"), "ok")
check("New colours doesn't count", g.play("Ada", "colours", "Ben", scheme="wiki"), "ok")

# ---- the whole table --------------------------------------------------------
want = {3: (4, 8), 4: (5, 10), 5: (4, 8), 6: (4, 8), 7: (4, 7), 8: (4, 8)}
got = {}
for n in want:
    foul = w.Foul({"race_id": "x", "results": {}, "target": "T"})
    for i in range(n):
        foul.seat(str(i), str(i))
    got[n] = (foul.table_price("blur", n - 1), foul.table_price("flip", n - 1))
check("the sliding price", got, want)
g = Game()
g.coins(Ada=4)
check("it has to be paid", g.play("Ada", "blur", "all"), "That costs 5 coins, and you have 4")
g.coins(Ada=6)
g.play("Kim", "blur", "Leo")
check("everyone else gets it", (g.play("Ada", "blur", "all"), [g.on(n) for n in g.p]), ("ok", [[], ["blur"], ["blur"], ["blur"]]))
check("and whoever can't be hit isn't paid for", g.coins()["Ada"], 6 - (2 + 2))
check("Ransom is for one person", g.play("Ada", "ransom", "all"), "That one is for one person")

# ---- defence ----------------------------------------------------------------
g = Game()
g.play("Ben", "mirror")
check("only one trap at a time", g.play("Ben", "decoy"), "You already have a Mirror set")
check("nobody is told of a trap", "trap" in json.dumps(g.seen("Ada", "Ben")) or g.race["plays"], [])
g.play("Ada", "blur", "Ben")
check("a Mirror sends it back", (g.on("Ben"), g.on("Ada"), g.f("Ben")["trap"]), ([], ["blur"], None))
check("good aim pays 2, and the one hit 1", (g.coins()["Ben"], g.coins()["Ada"]), (5, 4))
g.play("Ben", "mirror"), g.play("Ada", "blur", "Ben")
check("a card they have already isn't bounced on to them twice", g.on("Ada"), ["blur"])
g.play("Ada", "mirror"), g.play("Ben", "mirror"), g.play("Ada", "font", "Ben")
check("a bounced card can't be bounced again", (g.on("Ada"), g.f("Ada")["trap"]), (["blur", "font"], "mirror"))
g.go("Ada", "Onwards")
check("a trap lasts for the page it was set on", g.f("Ada")["trap"], None)

g = Game()
g.play("Ben", "pickpocket"), g.play("Ada", "tomato", "Ben", x=.5, y=.5)
check("a Pickpocket keeps the card", (g.on("Ben"), [h["card"] for h in g.f("Ben")["hand"]]), ([], ["tomato"]))
g.play("Ben", "pickpocket"), g.coins(Ada=9), g.play("Ada", "blur", "all")
stolen = g.f("Ben")["hand"][0]
g.coins(Ben=0)
check("a stolen whole-table card stays whole-table, for free",
      (g.do("Ben", "play", id=stolen["id"]), g.on("Ada"), g.coins()["Ben"]), ("ok", ["blur"], 0))

g = Game("Ada Ben Kim")
g.play("Ben", "decoy"), g.play("Ada", "blur", "Ben")
check("a Decoy sends it to somebody else, never the attacker", (g.on("Ada"), g.on("Ben"), g.on("Kim")), ([], [], ["blur"]))
check("the log doesn't say who", w.foul_line(g.last()), "Ada's Blur missed Ben")
g.play("Ben", "decoy"), g.play("Ada", "blur", "Ben")
check("with nobody left to hit it just misses", (g.on("Ben"), g.last()["on"][0]["to"]), ([], None))

g.play("Ben", "cloak")
check("a cloaked player can't be picked", g.play("Ada", "font", "Ben"), "There's nobody by that name on your list")
check("and is nowhere to be seen", (g.seen("Ada", "Ben").get("cloaked"), g.seen("Ada", "Ben")["article"]), (True, None))
check("not on the room screen either", [p["name"] for p in g.net.state.display_snapshot()["peers"]], ["Ada", "Kim"])
g.coins(Ada=9)
check("but the whole table still includes them", (g.play("Ada", "font", "all"), g.on("Ben")), ("ok", ["font"]))
g.step(61)
check("a Cloak lasts a minute", g.seen("Ada", "Ben").get("cloaked"), None)
g.play("Ada", "tomato", "Ben", x=0, y=0), g.play("Ben", "antidote")
check("an Antidote clears the lot", g.on("Ben"), [])
check("with nothing on you it stays in the hand", g.play("Ben", "antidote"), "There's nothing on you to clear")

# ---- Bluff and Am I close? --------------------------------------------------
g = Game(show_positions=False)
check("Bluff needs a page", g.play("Ada", "bluff"), "Couldn't find a page to bluff with")
g.play("Ada", "bluff", page="Pulsar")
a = g.seen("Ben", "Ada")
check("the others see the fake page", (a["article"], a["clicks"], a["path"][-1], a["path_len"]), ("Pulsar", 1, "Pulsar", 2))
g.race["show_positions"] = True
check("so does the room screen", next(p["article"] for p in g.net.state.display_snapshot()["peers"] if p["name"] == "Ada"), "Pulsar")
check("nothing says it is a bluff", g.race["plays"], [])
g.step(300)
check("it lasts until they click on", g.seen("Ben", "Ada")["article"], "Pulsar")
g.go("Ada", "Real page")
check("and then the real page is back", (g.seen("Ben", "Ada")["article"], g.race["plays"]), ("Real page", []))
g.quit("Ada")
check("it comes out when their run is over", w.foul_line(g.last()), "Ada was bluffing")
check("Am I close? is used up without a word", (g.play("Ben", "close"), g.f("Ben")["hand"], g.last()["how"]), ("ok", [], "told"))

# ---- coins ------------------------------------------------------------------
g = Game(bounties=[{"title": "Volcano", "hint": "Mountain"}, {"title": "Cheese", "hint": "Food"}])
check("golden link, hidden coin and quiz", [g.do("Ada", "claim", what=x, page="P") for x in ("golden", "hidden", "quiz")] + [g.coins()["Ada"]],
      ["ok", "ok", "ok", 3 + 3 + 2 + 2])
check("each pays once a page", (g.do("Ada", "claim", what="golden", page="p "), g.do("Ada", "claim", what="gold", page="P")),
      ("You've had that one", "You've had that one"))
g.go("Kim", "Volcano"), g.go("Leo", "Volcano")
check("a bounty pays the first one there", (g.coins()["Kim"], g.coins()["Leo"]), (8, 3))
check("browsers are told the hint and never the title", (g.net.state.snapshot("Ada")["foul"]["bounties"],
      "Cheese" in json.dumps(g.net.state.snapshot("Ada"))), ([{"hint": "Mountain", "by": "Kim"}, {"hint": "Food", "by": None}], False))
g.f("Ada")["hand"] = [g.foul.held(c) for c in ("blur", "flip", "mirror", "pull")]
for h in list(g.f("Ada")["hand"]):
    g.do("Ada", "sell", id=h["id"])
check("the pawn shop pays half", g.coins()["Ada"], 10 + 1 + 2 + 2 + 6)

g.play("Ada", "ransom", "Ben")
g.coins(Ada=0, Ben=2)
rid = g.f("Ben")["hits"][0]["id"]
check("a ransom you can't afford", g.do("Ben", "pay", id=rid), "You only have 2")
g.coins(Ben=5)
check("paid, it goes to whoever took the article", (g.do("Ben", "pay", id=rid), g.coins()["Ben"], g.coins()["Ada"], g.on("Ben")), ("ok", 2, 3, []))
g.play("Ada", "ransom", "Ben"), g.step(41)
check("or it can be waited out", g.on("Ben"), [])

g.coins(Ada=8)
g.f("Ada")["hand"], g.f("Ada")["had"] = [g.foul.held("mirror")], ["mirror"]
check("no second defence while holding one", g.do("Ada", "buy", card="cloak"), "Use the defence card you have first")
g.f("Ada")["hand"] = []
check("then one costs 4, and not the one you had", (g.do("Ada", "buy", card="mirror"), g.do("Ada", "buy", card="cloak"), g.coins()["Ada"]),
      ("You've had that one this race", "ok", 4))
check("nothing else is for sale", g.do("Ada", "buy", card="blur"), "That one isn't for sale")

# ---- Robin Hood -------------------------------------------------------------
g = Game()
g.foul.robin = g.id("Ada")
g.step()
check("on a tie he stays put", g.foul.robin, g.id("Ada"))
g.coins(Ada=4, Ben=14, Kim=3, Leo=2)
g.step()
check("he is always with the poorest", g.foul.robin, g.id("Leo"))
check("only the holder and the room screen know", ("robin" in json.dumps(g.net.state.snapshot("Ada")["foul"]["hand"]),
      "jump" in json.dumps(g.net.state.snapshot("Leo")["race"]), "jump" in json.dumps(g.net.state.display_snapshot())), (False, False, True))
check("somebody who has lost him can't play him", g.do("Ada", "play", id="robin"), "Robin Hood has gone to somebody poorer")
check("he can't be sold", g.do("Leo", "sell", id="robin"), "You don't have that card any more")
check("the richest drops to the average, the rest share it",
      (g.do("Leo", "play", id="robin"), g.coins()), ("ok", {"Ada": 6, "Ben": 6, "Kim": 6, "Leo": 5}))
check("and he is gone", g.foul.robin, None)
bad = 0
for _ in range(500):
    c = {n: random.randint(0, 30) for n in g.p}
    g.coins(**c)
    g.foul.robin = g.id(min(c, key=c.get))
    if g.do(min(c, key=c.get), "play", id="robin") == "ok":
        now, rich = g.coins(), max(c, key=c.get)
        bad += sum(now.values()) != sum(c.values()) or now[rich] < max(min(now.values()), 1) or min(v for n, v in now.items() if n != rich) > now[rich]
check("nobody robbed ends up last on their own, and no coin is lost", bad, 0)
g.coins(Ada=1, Ben=9, Kim=9, Leo=9)
g.foul.robin = g.id("Ada")
g.quit("Ada")
check("when his holder is done he goes to the poorest still racing", g.foul.robin != g.id("Ada"))

# ---- the powerful cards -----------------------------------------------------
g = Game()
g.coins(Ada=11)
check("Pull to me costs 12", g.do("Ada", "buy", card="pull"), "That costs 12 coins, and you have 11")
g.coins(Ada=30)
g.play("Ben", "blur", "Kim"), g.play("Leo", "mirror")
check("it pulls everyone", (g.do("Ada", "buy", card="pull"), g.f("Ben")["pulled"], g.f("Kim")["pulled"]["page"], g.coins()["Ada"]),
      ("ok", {"n": 1, "page": "Page Ada", "by": "Ada"}, "Page Ada", 30 - 12 + 1))
check("except whoever has a Mirror, who pulls back", (g.f("Leo")["pulled"], g.f("Ada")["pulled"]), (None, {"n": 1, "page": "Page Leo", "by": "Leo"}))
g.go("Kim", "Page Ada", 0)
check("being pulled is no click, so what was on you stays", g.on("Kim"), ["blur"])
g.go("Ben", "Page Ada", 0), g.go("Leo", "Page Ada", 0)
g.coins(Ada=12)
check("with everyone there it is refused, and costs nothing", (g.do("Ada", "buy", card="pull"), g.coins()["Ada"]), ("There's nobody to pull", 12))

g.go("Ben", "Fog"), g.coins(Ben=30, Kim=30)
check("Extra stop", (g.do("Ben", "buy", card="stop"), g.race["stop"]["page"], g.coins()["Ben"]), ("ok", "Fog", 18))
check("not twice in one place", g.do("Ben", "buy", card="stop"), "That's the stop already")
g.go("Leo", "Fog"), g.go("Leo", "Fog")
check("getting there pays 2, once", g.coins()["Leo"], 3 + 2 + 2)
g.go("Kim", "Whale"), g.do("Kim", "buy", card="stop")
check("somebody else's takes its place", (g.race["stop"]["page"], g.race["stop"]["by_name"]), ("Whale", "Kim"))
g.go("Kim", "Start")
check("never on the starting page", g.do("Kim", "buy", card="stop"), "Everyone has been to the starting page")

g.coins(Ada=40)
check("New target", (g.do("Ada", "buy", card="target"), g.race["was"], g.race["target"] in g.foul.spare, g.coins()["Ada"]), ("ok", "Target", True, 25))
check("once a race", g.do("Ada", "buy", card="target"), "The target has changed once already")
g = Game()
g.coins(Ada=40)
g.race["results"]["leo"] = {"name": "Leo", "finished": True}
check("and not once somebody has finished", g.do("Ada", "buy", card="target"), "Somebody has reached the target already")

# ---- what the others are told -----------------------------------------------
g = Game()
g.foul.robin = g.id("Ben")
hidden = json.dumps([g.seen("Ada", "Ben"), g.net.state.display_snapshot()["peers"]])
check("hands and coins are secret", ('"coins": 3' in hidden, '"hand": [' in hidden), (False, False))
g.race["see_state"] = True
g.f("Ben")["hand"] = [g.foul.held("blur")]
g.f("Ben")["trap"], g.f("Ben")["bluffed"] = "mirror", True
check("unless the race shows them, traps and bluffs as if unplayed",
      (g.seen("Ada", "Ben")["coins"], g.seen("Ada", "Ben")["hand"]), (3, ["blur", "mirror", "bluff", "robin"]))

# ---- two machines -----------------------------------------------------------
g = Game("Ada Ben", away="Kim")
far = g.far.state
check("a player on another machine is dealt in", (len(far.foul.players), far.foul.view(far.field(far.active_race()), g.id("Kim"))["coins"]), (3, 3))
g.play("Ada", "tomato", "Kim", x=.5, y=.5)
check("and can be hit", [(h["card"], h["left"]) for h in far.snapshot("Kim")["foul"]["hits"]], [("tomato", 40.0)])
clock[0] += 10
check("each machine counts down by itself", far.snapshot("Kim")["foul"]["hits"][0]["left"], 30.0)
held = g.f("Kim")["hand"] = [g.foul.held("blur")]
g.step()
me = g.p["Kim"][1]
me.run["asks"] = [{"n": "q1", "do": "play", "id": held[0]["id"], "on": g.id("Ada")}]
g.far.lost = 1
g.far.send_state(), g.step()
check("a lost packet loses nothing yet", g.on("Ada"), [])
g.far.send_state(), g.far.send_state(), g.step(), g.step()
check("asking again lands it, once", (g.on("Ada"), far.foul.answers["q1"]["ok"], g.coins()["Ada"]), (["blur"], True, 4))
check("both logs tell it", [s.state.events[-1]["text"] for s in (g.net, g.far)], ["Kim played Blur on Ada"] * 2)
g.coins(Ada=40)
g.do("Ada", "buy", card="target")
check("a new target reaches the other machine", far.active_race()["target"], g.race["target"])
check("which is told no bounty titles", "title" in json.dumps(g.foul.pack()), False)

copy = Wire(w.GameState("c", 0))
copy._merge_race(json.loads(json.dumps(g.race)))
check("a race learnt later has its cards' story", (copy.state.races["r"]["plays"] == g.race["plays"], copy.state.races["r"]["was"]), (True, "Target"))

# ---- points -----------------------------------------------------------------
plain = {"kind": "classic", "allow_tables": True, "toc": 3, "results": {}}
check("Foul play is one step harder", (w.race_difficulty(plain), w.race_difficulty(dict(plain, kind="foul"))), ([], ["foul"]))
check("setup can't sneak stops in", w.rules_from({"kind": "foul", "checkpoints": ["A"], "mode": "clicks", "card_limit": 9})["checkpoints"], [])

# ---- through a server -------------------------------------------------------
tmp = tempfile.mkdtemp(prefix="wikirace-foul-")
with socket.socket() as sock:
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
proc = subprocess.Popen([sys.executable, os.path.join(ROOT, "wikirace.py"), "--host", "--port", str(port), "--room", "foul",
                         "--no-discovery", "--data-dir", tmp], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                        encoding="utf-8", env=dict(os.environ, WIKIRACE_NO_BROWSER="1", PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8"))
try:
    for line in proc.stdout:
        m = re.search(r"UI ready at http://localhost:(\d+)/", line)
        if m:
            break
    threading.Thread(target=proc.stdout.read, daemon=True).start()

    def api(sid, path, body=None):
        req = urllib.request.Request("http://127.0.0.1:%s/api%s?sid=%s" % (m.group(1), path, sid),
                                     json.dumps(body).encode() if body is not None else None, {"Content-Type": "application/json"})
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read())

    for n in ("Ada", "Ben"):
        api(n, "/state")
        api(n, "/name", {"name": n})
    r = api("Ada", "/start_race", {"kind": "foul", "start": "A", "target": "B", "targets": ["X", "Y", "Z"], "toc": 3, "allow_tables": True,
                                   "bounties": [{"title": "Secret%d" % i, "hint": "h"} for i in range(5)] + [{"title": "B", "hint": "no"}, 7]})
    rid = r["race"]["race_id"]
    go = lambda n, page, clicks: api(n, "/progress", {"race_id": rid, "article": page, "clicks": clicks, "path": ["A", page], "times": [0, 1], "elapsed": 2})
    check("a hand is there before anyone has moved", len(api("Ada", "/state")["foul"]["hand"]) in (5, 6))
    check("but can't be played yet", api("Ada", "/foul", {"race_id": rid, "do": "play", "id": "x"})["error"], "You can only do that while you're racing")
    go("Ada", "Fog", 1), go("Ben", "Rain", 1)
    api("Ben", "/view", {"race_id": rid, "theme": "wiki", "w": 800, "h": 600.123, "x": 7})
    check("a screen's shape and colours are passed on", api("Ada", "/state")["peers"][0]["view"], {"theme": "wiki", "w": 800, "h": 600.12, "x": 1})
    check("two bounties, titles kept back", (len(api("Ada", "/state")["foul"]["bounties"]), "Secret" in json.dumps(api("Ada", "/state"))), (2, False))
    check("a card that isn't there", api("Ada", "/foul", {"race_id": rid, "do": "sell", "id": "x"})["error"], "You don't have that card any more")
    for i in range(4):
        api("Ada", "/foul", {"race_id": rid, "do": "claim", "what": "golden", "page": "P%d" % i})
    check("a stop bought", api("Ada", "/foul", {"race_id": rid, "do": "buy", "card": "stop"})["ok"])
    fin = lambda n, path: api(n, "/finish", {"race_id": rid, "elapsed": 9, "clicks": 2, "path": path, "times": [0, 1, 2]})
    check("has to be made before finishing", fin("Ben", ["A", "Rain", "B"]), {"ok": False, "error": "checkpoints missed", "missing": ["Fog"]})
    go("Ben", "Fog", 2), go("Ben", "Rain", 2)
    check("and stays made after going back out of it", fin("Ben", ["A", "Rain", "B"])["ok"])
    check("whoever put it there needn't", fin("Ada", ["A", "B"])["ok"])
    done = api("Ada", "/state")["race"]
    check("the finished race pays 20% more, and keeps its plays", (done["scoring"]["hard"], done["plays"][-1]["card"]), (["foul"], "stop"))
    api("Ada", "/start_race", {"kind": "classic", "start": "A", "target": "B"})
    check("the next race has no cards", (api("Ada", "/state")["foul"], api("Ada", "/foul", {"do": "sell"})["error"]), (None, "There are no cards in this race"))
finally:
    proc.terminate()
    proc.wait()
    shutil.rmtree(tmp, ignore_errors=True)

print("\n%d failed" % len(fails) if fails else "\nall passed")
sys.exit(1 if fails else 0)
