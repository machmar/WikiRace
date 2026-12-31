# -*- coding: utf-8 -*-
"""Rabbit (issue #63), the half the server decides: catches, getting home, the
clocks, points, a second machine, and keeping the rabbit's target from hunters.

The game is played through the functions with the clock turned by hand, so
nothing here waits. Only the last part, what a browser is sent, needs a server,
and it starts its own.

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
import urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path.insert(0, ROOT)
import wikirace  # noqa: E402

fails = []
clock = [1000.0]
wikirace.now = lambda: clock[0]
wikirace.save_history = lambda st: None
SAFE, BACK, SHOW = wikirace.RABBIT_SAFE, wikirace.RABBIT_CATCH_BACK, wikirace.RABBIT_SHOW_UP


def check(label, got, want=True):
    ok = got == want
    print(("PASS " if ok else "FAIL ") + label + ("" if ok else " -> got %r want %r" % (got, want)))
    if not ok:
        fails.append(label)


class Wire(wikirace.PeerNet):
    """A machine whose messages go straight to the ones it is plugged into."""

    def __init__(self, state):
        self.state, self.process_id, self.others = state, "host-" + state.seed_name, []
        self.on_change = lambda: None

    def send(self, msg, to=None):
        if to:                  # answers to one machine: a hello is answered with a hello
            return
        for other in self.others:
            other.handle(json.loads(json.dumps(dict({"from": "x"}, **msg))), ("1.1.1.1", 1))


class Game:
    def __init__(self, names="Ada Ben Kim", away="", **rules):
        self.net, self.far = Wire(wikirace.GameState("a", 0)), Wire(wikirace.GameState("b", 0))
        self.net.others, self.far.others = [self.far], [self.net]
        self.p = {}
        for net, who in ((self.net, names), (self.far, away)):
            for n in who.split():
                self.p[n] = (net, net.state.player(n))
                self.p[n][1].name, self.p[n][1].streams = n, 1
        self.far.send_hello()
        self.race = dict({"race_id": "r", "kind": "rabbit", "start": "Start", "target": "", "created": clock[0],
                          "results": {}, "turn_limit": 300, "time_limit": 0, "show_target": False,
                          "targets": ["T%d" % i for i in range(40)], "turns": [], "over": False, "rv": 0,
                          "host": "host-a"}, **rules)
        st = self.net.state
        st.races["r"], st.active_race_id = self.race, "r"
        st.new_turn(self.race, self.p["Ada"][1].id, "Ada")
        self.net.send({"type": "race_start", "race": self.race, "from": "x", "name": "Ada"})
        for n in self.p:
            self.go(n, "Start")

    def go(self, name, page, goal=None):
        net, p = self.p[name]
        p.run = p.run or {"race_id": "r", "clicks": 0, "path": [], "times": [], "finished": False,
                          "gave_up": False, "done": False, "elapsed": 0}
        p.run["article"] = page
        p.run["path"] = p.run["path"] + [page]
        if goal:
            p.run["goal"] = goal
        net.send_state()
        self.step()

    def quit(self, name):
        self.p[name][1].run.update(gave_up=True, done=True)
        self.p[name][0].send_state()
        self.step()

    def step(self, secs=0):
        clock[0] += secs
        self.net.rabbit_step()
        self.far.rabbit_step()

    @property
    def rabbit(self):
        return (self.race["rabbit"] or {}).get("name")

    def last(self, *keys):
        return tuple(self.race["turns"][-1][k] for k in keys)

    def points(self, race=None):
        ids = {p.id: n for n, (_, p) in self.p.items()}
        return {ids[i]: s["points"] for i, s in wikirace.rabbit_scores(race or self.race).items()}


# -- being caught --------------------------------------------------------------
g = Game()
check("everyone on the start page, and nobody is caught yet", g.rabbit, "Ada")
g.step(SAFE - 1)
check("a new rabbit is safe for a while", g.rabbit, "Ada")
g.go("Ada", "Italy")
g.step(2)
check("and gets away by moving", g.rabbit, "Ada")
g.go("Ben", "Italy")
check("caught when a hunter arrives, who runs next", (g.rabbit, g.last("how", "name", "by_name", "page")),
      ("Ben", ("caught", "Ada", "Ben", "Italy")))
check("with a target of their own", g.race["rabbit"]["choices"] != [] and g.race["rabbit"]["turn"], 2)
g.step(BACK - 1)
check("the one who was caught can't catch back yet", g.rabbit, "Ben")
g.go("Kim", "Italy")
check("though anyone else can by then", g.rabbit, "Kim")
g = Game("Ada Ben")
g.step(SAFE + 1)
check("caught by staying put, too", g.rabbit, "Ben")
g.step(SAFE + 1)
check("two players don't just swap back and forth", g.rabbit, "Ben")
g.step(BACK - SAFE)
check("until the wait is over", g.rabbit, "Ada")
g = Game()
g.go("Ada", "Italy")
g.go("Ben", "Rome")
g.step(SAFE + 1)
g.go("Ada", "Rome")
check("caught by walking onto a hunter's page", g.last("how", "by_name"), ("caught", "Ben"))

# -- choosing a target and getting home ----------------------------------------
g = Game()
second = g.race["rabbit"]["choices"][1]
g.go("Ada", "Italy", goal={"turn": 1, "title": "Chess"})
check("a target the game never offered is ignored", g.race["rabbit"]["target"], "")
g.go("Ada", "Rome", goal={"turn": 1, "title": second})
check("the rabbit's browser picks from the three", g.race["rabbit"]["target"], second)
g.go("Ada", second)
check("getting home ends the game", (g.race["over"], g.race["rabbit"], g.last("how", "target")), (True, None, ("home", second)))
res = g.race["results"]
check("everyone has a result", sorted((r["name"], r["finished"]) for r in res.values()),
      [("Ada", True), ("Ben", True), ("Kim", True)])
g = Game()
g.go("Ada", "Italy")
g.step(wikirace.RABBIT_CHOOSE + 1)
home = g.race["rabbit"]["target"]
check("the game picks when the browser doesn't", home, g.race["rabbit"]["choices"][0])
g.go("Ben", home)
g.step(SAFE)
g.go("Ada", home)
check("a hunter standing on the target catches the rabbit there", (g.race["over"], g.last("how", "by_name")), (False, ("caught", "Ben")))
g = Game()
g.go("Ada", "Italy")
g.step(wikirace.RABBIT_CHOOSE + 1)
home = g.race["rabbit"]["target"]
g.go("Ben", home)
g.go("Ada", home)
check("unless the rabbit is still safe", g.last("how"), ("home",))

# -- the clocks ----------------------------------------------------------------
g = Game()
g.go("Ada", "Italy")
g.step(299)
check("still running at 4:59", g.race["over"], False)
g.step(1)
check("out of time at 5:00", (g.race["over"], g.last("how")), (True, ("time",)))
g = Game(time_limit=60)
g.go("Ada", "Italy")
g.step(40)
g.go("Ben", "Italy")
g.go("Ben", "Rome")
g.step(19)
check("the whole game's limit runs across turns", g.race["over"], False)
g.step(2)
check("and ends it", (g.race["over"], g.last("how", "name")), (True, ("time", "Ben")))

# -- leaving -------------------------------------------------------------------
g = Game()
g.go("Ada", "Italy")
g.quit("Ada")
check("a rabbit who gives up is replaced", (g.rabbit in ("Ben", "Kim"), g.last("how")), (True, ("left",)))
g.quit(g.rabbit)
check("with one player left the game ends", (g.race["over"], g.race["rabbit"]), (True, None))
g = Game()
g.go("Ada", "Italy")
g.p["Ada"][1].out = True
g.step(1)
check("a rabbit the others voted out is replaced", (g.rabbit in ("Ben", "Kim"), g.last("how")), (True, ("left",)))
g = Game()
g.p["Ada"][1].run = None
g.net.state.turn_at = None
g.step(SHOW + 1)
check("a rabbit who never turns up is replaced", g.rabbit in ("Ben", "Kim"))

# -- points --------------------------------------------------------------------
g = Game()
ada, ben, kim = (g.p[n][1].id for n in ("Ada", "Ben", "Kim"))
turn = lambda pid, n, by=None, how="caught": {"id": pid, "articles": n, "secs": 9, "how": how, "by": by, "target": "T"}
g.race.update(rabbit=None, turns=[turn(kim, 6, ada), turn(ada, 4, ben), turn(ben, 80, ada), turn(ada, 7, "x"),
                                  turn("x", 0, ada), turn(ada, 2, None, "time")])
scores = wikirace.rabbit_scores(g.race)
check("the issue's table: 43, 20 and 6", [scores[i]["points"] for i in (ada, ben, kim)], [43, 20, 6])
g = Game()
for page in ("Italy", "Rome", "Italy", "Start"):
    g.go("Ada", page)
check("an article counts once, and the one the turn began on doesn't until it is come back to",
      g.race["rabbit"]["articles"], 3)
g.go("Ada", "Oslo")
g.step(SAFE + 1)
g.go("Ben", "Oslo")
g.go("Ben", "Italy")
check("live points count the turn going on", g.points(), {"Ada": 4, "Ben": 11})
g.quit("Ben")
g.quit("Kim")
g.step(SHOW)       # a game of one is only called off once latecomers have had their chance
paid = wikirace.with_scoring(g.race)["scoring"]["players"]
check("no points in the game, none in the standings", [r["name"] for r in wikirace.rank_finishers(g.race)] == ["Ada"] and paid["Ada"]["points"] > 0)
g = Game()
g.go("Ada", "Italy")
g.step(300)
r = wikirace.with_scoring(g.race)
check("the order is by points, and nothing scored is paid nothing",
      (wikirace.rank_finishers(g.race)[0]["name"], r["scoring"]["players"]["Kim"]["points"]), ("Ada", 0))
check("a race anyone gave up in still ranks", wikirace.race_summary(g.race)["winner"]["score"], 1)

# -- two machines --------------------------------------------------------------
g = Game("Ada Ben", away="Kim Leo")
far = g.far.state.races["r"]
g.go("Ada", "Italy")
g.step(SAFE + 1)
g.go("Kim", "Italy")
same = lambda: all(far[k] == g.race[k] for k in wikirace.RABBIT_STATE)
check("a hunter on another machine makes the catch", (g.rabbit, same()), ("Kim", True))
pick = g.race["rabbit"]["choices"][2]
g.go("Kim", "Rome", goal={"turn": 2, "title": pick})
check("and picks a target from there", (g.race["rabbit"]["target"], same()), (pick, True))
old = json.loads(json.dumps({k: far[k] for k in wikirace.RABBIT_STATE}))
g.go("Ben", "Vienna")
g.step(1)
g.far.handle(dict(old, type="rabbit", race_id="r", secs=0, rv=1, **{"from": "x"}), ("1.1.1.1", 1))
check("an older account never replaces a newer one", same())
check("the turn's clock agrees", round(g.far.state.turn_secs() - g.net.state.turn_secs(), 3), 0)
g.step(SAFE)
g.go("Kim", pick)
g.step()
check("both know how it ended", (far["over"], same()), (True, True))
check("and have the same results", {k: v["order"] for k, v in far["results"].items()}, {k: v["order"] for k, v in g.race["results"].items()})
check("one for each player", len(far["results"]), 4)

g = Game("Ada Ben", away="Kim")
far = g.far.state.races["r"]
g.go("Ada", "Italy")
g.far.others, g.net.others = [], []
clock[0] += wikirace.PEER_TIMEOUT + 1
g.far.rabbit_step()
check("a host that goes quiet ends the game where it stood", (far["over"], far["results"]["kim"]["finished"]), (True, True))
g.go("Ada", "Rome")
g.go("Ada", "Oslo")
g.far.others, g.net.others = [g.net], [g.far]
g.step()
check("and it stays over when the host comes back", far["over"])
g.far.send_history()
g.step()
check("which the host then accepts", g.race["over"])

# -- the room screen -----------------------------------------------------------
def wall(g, net=None):
    """What the room screen is sent, and every target in it that a hunter may not know."""
    st = (net or g.net).state
    snap, race = st.display_snapshot(), st.races["r"]
    text, r = json.dumps(snap), race["rabbit"] or {}
    ran_for = {t["target"] for t in race["turns"]}
    secret = {r.get("target"), *r.get("choices", [])} | set(race["targets"]) - ran_for
    return snap, sorted(t for t in secret if t and json.dumps(t) in text)


for away in ("", "Leo"):
    g = Game(away=away)
    seen = []
    look = lambda: seen.extend(wall(g)[1] + wall(g, g.far)[1])
    look()
    g.go("Ada", "Italy", goal={"turn": 1, "title": g.race["rabbit"]["choices"][1]})
    look()
    snap = wall(g)[0]
    check("the room screen knows who runs and where", (snap["race"]["rabbit"]["name"], snap["race"]["turn_limit"],
          [p["article"] for p in snap["peers"] if p["id"] == snap["race"]["rabbit"]["id"]]), ("Ada", 300, ["Italy"]))
    g.step(SAFE - 5)
    snap = wall(g)[0]
    check("how long for, and how long they are safe", (round(snap["turn_secs"]), round(snap["safe_secs"])), (10, 5))
    check("and not the way there", '"path"' in json.dumps(snap), False)
    g.step(6)
    g.go("Ben", "Italy")
    look()
    snap = wall(g)[0]
    tally = {p["name"]: snap["race"]["tally"].get(p["id"], {}).get("points", 0) for p in snap["peers"]}
    check("a catch and its points reach it", ([(t["by_name"], t["name"]) for t in snap["race"]["turns"]], tally["Ben"], tally["Ada"]),
          ([("Ben", "Ada")], 10, 1))
    g.go("Ben", "Rome", goal={"turn": 2, "title": g.race["rabbit"]["choices"][0]})
    look()
    g.quit("Kim")
    look()
    check("somebody giving up does not end it", wall(g)[0]["over"], False)
    check("a secret target is never sent to it" + (", on either machine" if away else ""), seen, [])
    # A browser that opened too late to join has no run, and never will.
    g.net.state.player("late").name = "Zoe"
    g.go("Ben", g.race["rabbit"]["target"])
    snap, secret = wall(g)
    check("it is over when the game says so, whoever is looking on", (snap["over"], snap["race"]["over"], secret), (True, True, []))
told = Game(show_target=True)
told.go("Ada", "Italy", goal={"turn": 1, "title": told.race["rabbit"]["choices"][1]})
snap, sent = wall(told)
check("with the rule on, the target is sent, and nothing it could have been", (snap["race"]["rabbit"]["target"], sent),
      (told.race["rabbit"]["target"], [told.race["rabbit"]["target"]]))

# -- what a browser is sent ----------------------------------------------------
hidden = wikirace.without_secrets(dict(g.race, over=False, rabbit={"id": "a", "target": "Chess", "choices": ["Chess"]}), "b")
check("a hunter's copy has neither target nor list", ("targets" in hidden, sorted(hidden["rabbit"])), (False, ["id"]))
shown = wikirace.without_secrets(dict(g.race, show_target=True, rabbit={"id": "a", "target": "Chess", "choices": ["Chess"]}), "b")
check("with the rule on, the target but not the choices", shown["rabbit"], {"id": "a", "target": "Chess"})

tmp = tempfile.mkdtemp()
with socket.socket() as s_:
    s_.bind(("", 0))
    port = s_.getsockname()[1]
proc = subprocess.Popen([sys.executable, os.path.join(ROOT, "wikirace.py"), "--host", "--port", str(port), "--room", "rabbit",
                         "--no-discovery", "--no-browser", "--data-dir", tmp], stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
base = None
for line in proc.stdout:
    m = re.search(r"UI ready at\s+(http://\S+?)/?\s*$", line)
    if m:
        base = re.sub(r"//[^:/]+", "//127.0.0.1", m.group(1))
        break
threading.Thread(target=proc.stdout.read, daemon=True).start()


def call(sid, path, body=None):
    req = urllib.request.Request("%s/api%s%ssid=%s" % (base, path, "&" if "?" in path else "?", sid),
                                 None if body is None else json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())


try:
    call("aaaaaaaa", "/name", {"name": "Ada"})
    setup = {"kind": "rabbit", "start": "Coffee", "target": "Tea", "targets": ["Secret%d" % i for i in range(40)]}
    check("one player alone has nobody to run from", call("aaaaaaaa", "/start_race", setup).get("error"),
          "A rabbit needs somebody to run from")
    call("bbbbbbbb", "/name", {"name": "Ben"})
    reply = call("aaaaaaaa", "/start_race", setup)
    rid = reply["race"]["race_id"]
    for sid in ("aaaaaaaa", "bbbbbbbb"):
        call(sid, "/progress", {"race_id": rid, "article": "Coffee", "path": ["Coffee"], "times": [0]})
    seen = {sid: call(sid, "/state") for sid in ("aaaaaaaa", "bbbbbbbb")}
    who = {s["me"]["id"]: sid for sid, s in seen.items()}[seen["aaaaaaaa"]["race"]["rabbit"]["id"]]
    other = "bbbbbbbb" if who == "aaaaaaaa" else "aaaaaaaa"
    check("the rabbit is sent three to choose from, and no more", (len(seen[who]["race"]["rabbit"]["choices"]),
          len(set(re.findall(r"Secret\d+", json.dumps(seen[who]))))), (3, 3))
    texts = {"state": seen[other], "race": call(other, "/race?id=" + rid), "races": call(other, "/races"),
             "history": call(other, "/history")}
    if other == "aaaaaaaa":
        texts["start_race"] = reply
    call(who, "/progress", {"race_id": rid, "article": "Milk", "path": ["Coffee", "Milk"], "times": [0, 1],
                            "goal": {"turn": 1, "title": seen[who]["race"]["rabbit"]["choices"][0]}})
    check("the rabbit is told their target", call(who, "/state")["race"]["rabbit"]["target"] != "")
    texts["state once chosen"] = call(other, "/state")
    for name, text in texts.items():
        check("no target in a hunter's " + name, "Secret" in json.dumps(text), False)
    check("nobody can claim to have finished", call(other, "/finish", {"race_id": rid, "path": []})["ok"], False)
    call(who, "/give_up", {"race_id": rid})
    after = call(other, "/state")["race"]
    check("the rabbit giving up ends a game of two", (after["over"], len(after["results"])), (True, 2))
    check("a give-up after the end changes nothing", (call(other, "/give_up", {"race_id": rid})["ok"],
          call(other, "/state")["my_run"]["finished"]), (False, True))
    texts = json.dumps([call(other, p) for p in ("/race?id=" + rid, "/history")])
    check("only the target that was run for is in the finished race", len(set(re.findall(r"Secret\d+", texts))), 1)
finally:
    proc.terminate()
    proc.wait()
    shutil.rmtree(tmp, ignore_errors=True)

print("\n%d failed" % len(fails) if fails else "\nall passed")
sys.exit(1 if fails else 0)
