# -*- coding: utf-8 -*-
"""Three made-up players for Foul play, so that one person can try it.

    python .claude/tools/drive_foul.py [port] [seconds between turns]

They sit in the lobby of the game on that port until somebody starts a race of
Foul play, then wander about Wikipedia's better-known articles, set traps, and
play cards on each other and on you. They never go for the target: the race is
yours to lose. Leave it running for the next race; Ctrl+C sends them home.
"""
import json
import random
import sys
import time
import urllib.request

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8477
PACE = float(sys.argv[2]) if len(sys.argv) > 2 else 7.0
PAGES = ["Tea", "Volcano", "Chess", "Vikings", "Jazz", "Coffee", "Moon", "Silk Road", "Penguin", "Cheese",
         "Photosynthesis", "Leonardo da Vinci", "Iceland", "Submarine", "Honey bee", "Opera", "Glacier", "Origami"]
WHOLE_TABLE = .25           # how often a card goes to everyone, coins allowing


class Bot:
    def __init__(self, name):
        self.name, self.sid, self.race, self.next = name, "bot-" + name.lower(), None, 0.0
        self.path, self.secs = [], 0.0
        self.api("/state")
        self.api("/name", {"name": name})

    def api(self, path, body=None):
        req = urllib.request.Request("http://127.0.0.1:%d/api%s?sid=%s" % (PORT, path, self.sid),
                                     json.dumps(body).encode() if body is not None else None, {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read())

    def foul(self, **ask):
        return self.api("/foul", dict(ask, race_id=self.race))

    def go(self, page):
        self.path.append(page)
        self.api("/progress", {"race_id": self.race, "article": page, "clicks": len(self.path) - 1, "path": self.path,
                               "times": [round(i * self.secs / max(1, len(self.path) - 1), 1) for i in range(len(self.path))],
                               "elapsed": self.secs, "seen": self.path})
        self.api("/view", {"race_id": self.race, "theme": "dark", "w": 1000, "h": 760, "x": random.random()})

    def turn(self, snap):
        race, f = snap["race"], snap["foul"]
        if random.random() < .5:
            self.go(random.choice([p for p in PAGES if p not in (race["target"], self.path[-1])]))
            return "went to " + self.path[-1]
        # Sorted out before anything else, the way a person would.
        for h in f["hits"]:
            if h["card"] in ("cookie", "captcha", "colours"):
                self.foul(do="done", id=h["id"])
            elif h["card"] == "ransom" and f["coins"] >= 3:
                self.foul(do="pay", id=h["id"])
        self.foul(do="claim", what="hidden", page=self.path[-1])
        for item in f["shop"]:
            if item["price"] >= 12 and f["coins"] >= item["price"]:
                return item["card"] if self.foul(do="buy", card=item["card"])["ok"] else "thought better of it"
        rivals = [p["id"] for p in snap["peers"] if p["in_this_race"] and p["article"] and not p["finished"] and not p["gave_up"]]
        hand = [h for h in f["hand"] if h["card"] not in ("bluff", "close", "antidote")]
        if not hand or not rivals:
            return "has nothing to play"
        h = random.choice(hand)
        on = "all" if h.get("price") is not None and h["price"] <= f["coins"] and random.random() < WHOLE_TABLE else random.choice(rivals)
        got = self.foul(do="play", id=h["id"], on=on, scheme=random.choice(["light", "wiki", "dark"]), x=random.uniform(.2, .8), y=random.uniform(.2, .8))
        return "played " + h["card"] if got["ok"] else "couldn't play %s: %s" % (h["card"], got["error"])

    def tick(self):
        """Ask how things stand, which keeps the seat, and take a turn when it is due."""
        snap = self.api("/state")
        race = snap["race"]
        if not race or race["kind"] != "foul":
            return
        run = snap["my_run"] or {}
        if race["race_id"] != self.race:
            if run.get("done"):
                return
            # When the people have had their countdown.
            if not any(p["article"] for p in snap["peers"] if p["in_this_race"]):
                return
            self.race, self.path, self.secs = race["race_id"], [], 0.0
            self.go(race["start"])
            self.next = time.time() + random.uniform(1, PACE)
        elif not run.get("done") and time.time() > self.next:
            # Nobody left to spoil things for.
            if not any(p["article"] and not p["finished"] and not p["gave_up"] and p["id"] not in BOTS for p in snap["peers"]):
                self.api("/give_up", {"race_id": self.race, "elapsed": self.secs, "clicks": len(self.path) - 1, "path": self.path})
                return
            self.secs += PACE
            self.next = time.time() + random.uniform(.6, 1.4) * PACE
            print("%-5s %s" % (self.name, self.turn(snap)), flush=True)


bots = [Bot(n) for n in ("Ada", "Ben", "Kim")]
BOTS = {b.api("/state")["me"]["id"] for b in bots}
print("Ada, Ben and Kim are in the lobby on port %d. Start a race of Foul play." % PORT, flush=True)
try:
    while True:
        for b in bots:
            b.tick()
        time.sleep(.7)
except KeyboardInterrupt:
    print("They have gone home.")
