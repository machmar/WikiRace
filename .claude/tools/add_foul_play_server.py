# -*- coding: utf-8 -*-
"""Put Foul play's rules into wikirace.py (issue #3).

Run once, from anywhere; every anchor has to be there exactly once. Kept as a
record of what changed, like the other patch scripts in this folder.
"""
import os

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "wikirace.py")
s = open(PATH, encoding="utf-8").read()


def once(old, new):
    global s
    assert s.count(old) == 1, (s.count(old), old)
    s = s.replace(old, new)


# ---- the numbers, all in one place ----------------------------------------
once('''LOCAL_PLAYER_GRACE = 45.0 ''', '''# Foul play. Starting guesses, all in one place so that an evening of playing
# can change them.
FOUL_CARDS = {
    "easy": ("colours", "invert", "font", "hide", "cookie", "captcha", "blur", "redact"),
    "fancy": ("flip", "all", "torch", "tomato", "ransom", "bluff", "close", "robin"),
    "defence": ("mirror", "pickpocket", "decoy", "cloak", "antidote"),
    "powerful": ("pull", "stop", "target"),
}
FOUL_GROUP = {card: group for group, cards in FOUL_CARDS.items() for card in cards}
FOUL_NAMES = {
    "colours": "New colours", "invert": "Inverted text", "font": "Strange font", "hide": "Hidden links",
    "cookie": "Cookie banner", "captcha": "Captcha", "blur": "Blur", "redact": "Redacted",
    "flip": "Upside down", "all": "Everything's a link", "torch": "Flashlight", "tomato": "Tomato",
    "ransom": "Ransom", "bluff": "Bluff", "close": "Am I close?", "robin": "Robin Hood",
    "mirror": "Mirror", "pickpocket": "Pickpocket", "decoy": "Decoy", "cloak": "Cloak", "antidote": "Antidote",
    "pull": "Pull to me", "stop": "Extra stop", "target": "New target",
}
FOUL_DEAL = {"easy": 3, "fancy": 2, "defence": 1}
FOUL_PRICES = {"easy": 2, "fancy": 4, "defence": 4, "pull": 12, "stop": 12, "target": 15}
FOUL_SECONDS = {"cookie": 45, "captcha": 45, "ransom": 40, "tomato": 40, "cloak": 60}
FOUL_COINS = {"start": 3, "golden": 3, "hidden": 2, "quiz": 2, "bounty": 5, "stop": 2, "hit": 1, "aim": 2}
FOUL_RANSOM = 3
FOUL_BOUNTIES = 2
FOUL_ON_PAGE = ("invert", "font", "hide", "blur", "redact", "flip", "all", "torch")   # gone when they click onwards
FOUL_COVERS = ("cookie", "captcha", "ransom")        # each covers the whole article, so one at a time
FOUL_TRAPS = ("mirror", "pickpocket", "decoy")       # wait for the next card, so one at a time
FOUL_OPPOSITES = {"hide": "all", "all": "hide"}      # the newer one replaces the older
FOUL_THEMES = ("light", "wiki", "dark")

LOCAL_PLAYER_GRACE = 45.0 ''')

once('''                "turn_limit", "show_target")     # the rule, not the target itself''',
     '''                "turn_limit", "show_target",     # the rule, not the target itself
                "stop", "card_limit", "see_state")''')
once('''"cp_done", "in_this_race", "out")
''', '''"cp_done", "in_this_race", "out",
                  "hits", "view", "coins", "hand")     # the last two only when the race shows them
''')

# ---- rules, difficulty and secrets ----------------------------------------
once('''    if body.get("kind") == "scavenger":
        # Without a limit''', '''    if body.get("kind") == "foul":
        rules.update(checkpoints=[], checkpoint_slots=[], mode="time",
                     # How many cards one player can have on them, 0 for any number.
                     card_limit=max(0, min(5, int(body.get("card_limit") or 0))),
                     # Whether everyone's hand and coins are on show.
                     see_state=bool(body.get("see_state")))
    if body.get("kind") == "scavenger":
        # Without a limit''')
once('''        ("lost", bool(race.get("lost"))),
    ) if on]''', '''        ("lost", bool(race.get("lost"))),
        ("foul", race.get("kind") == "foul"),
    ) if on]''')
once('''    the rabbit and the game, unless the race's rules say otherwise."""
    if not race or race.get("kind") != "rabbit":''', '''    the rabbit and the game, unless the race's rules say otherwise."""
    if race and race.get("plays"):
        # Robin Hood changing hands says who is poorest, which is for whoever
        # is watching the room screen at that moment and nobody else.
        race = dict(race, plays=[p for p in race["plays"] if p["how"] != "jump"])
    if not race or race.get("kind") != "rabbit":''')

# ---- the cards ------------------------------------------------------------
once('''# --------------------------------------------------------------------------
# Shared game state.  Guarded by one lock''', '''# --------------------------------------------------------------------------
# Foul play: an ordinary race with cards for spoiling somebody else's
# --------------------------------------------------------------------------

class Refused(Exception):
    """A card that can't be played, with the reason a player is told."""


def foul_line(play):
    """A play as the log says it. A Decoy's victim isn't named: the attacker
    only hears that it missed."""
    who, card, how = play["by_name"], FOUL_NAMES[play["card"]], play["how"]
    if how == "told":
        return f"{who} was bluffing"
    if how == "paid":
        return f"{who} paid {play['on'][0]['name']} a ransom"
    if how == "wiped":
        return f"{who} took an Antidote"
    if how == "bounty":
        return f"{who} found a bounty: {play['page']}"
    if play["card"] == "stop":
        return f"{who} put a stop at {play['page']}"
    if play["card"] == "target":
        return f"{who} changed the target to {play['page']}"
    if play["card"] == "robin":
        return f"{who} played Robin Hood: {play['on'][0]['name']} lost {play['took']} coins"
    hit = [v["name"] for v in play["on"] if v["how"] == "hit"]
    said = []
    if hit:
        on = "everyone" if play["table"] and len(hit) == len(play["on"]) else ", ".join(hit)
        said.append(f"{who} pulled {on} to {play['page']}" if play["card"] == "pull" else f"{who} played {card} on {on}")
    said += [{"mirror": f"{v['name']}'s Mirror sent {who}'s {card} back",
              "pickpocket": f"{v['name']} pickpocketed {who}'s {card}",
              "decoy": f"{who}'s {card} missed {v['name']}"}[v["how"]] for v in play["on"] if v["how"] != "hit"]
    return "; ".join(said)


class Foul:
    """The cards of one race: who holds what, who has what on them, and coins.

    Traps, coins, one Extra stop and one New target all depend on the order
    things happen in, so the machine that started the race settles every play,
    as it does in Rabbit, and the others hold the copy it sends them.

    Kept beside the race rather than in it, because most of it is secret. What
    everyone may know - `plays`, `stop`, and `was`, the target before a New
    target - is in the race. Call everything here with the state's lock held.
    """

    def __init__(self, race, spare=(), bounties=()):
        self.race = race
        self.players = {}           # player id -> what they hold, and what is on them
        self.robin = None           # who holds Robin Hood
        self.robin_out = False      # it has been dealt, so nobody else gets one
        self.spare = list(spare)    # what a New target is picked from
        self.bounties = [dict(b, by=None) for b in bounties]
        self.version = 0
        self.told = 0               # the last play the log has heard of
        self.answers = {}           # question from another machine -> what came of it
        self.few = False            # nobody for a Decoy to send a card to

    # -- dealing ------------------------------------------------------------

    def seat(self, pid, name):
        """This player's cards, dealt the first time they are asked for."""
        f = self.players.get(pid)
        if f is None:
            hand = []
            for group, n in FOUL_DEAL.items():
                bag = [c for c in FOUL_CARDS[group]
                       if not (c == "robin" and self.robin_out) and not (c == "decoy" and self.few)]
                hand += random.sample(bag, n)
            f = self.players[pid] = {
                "coins": FOUL_COINS["start"], "hand": [], "had": [c for c in hand if FOUL_GROUP[c] == "defence"],
                "hits": [], "trap": None, "cloak": 0.0, "bluff": None, "bluffed": False, "pulled": None,
                "clicks": 0, "seen": [], "claims": [], "live": False, "made": False}
            if "robin" in hand:
                self.robin, self.robin_out = pid, True
                hand.remove("robin")
            f["hand"] = [self.held(c) for c in hand]
        f["name"] = name
        return f

    @staticmethod
    def held(card, **more):
        return dict({"id": uuid.uuid4().hex[:6], "card": card}, **more)

    # -- time passing -------------------------------------------------------

    def tick(self, field):
        """Look at where everyone is, and settle what that decides. `field` is
        everyone still racing: player id -> (name, their run or peer)."""
        self.version += 1
        for pid, (name, r) in field.items():
            f = self.seat(pid, name)
            f["live"] = True
            # Only following a link counts one up: going back doesn't, and
            # neither does being pulled somewhere.
            if r.get("clicks", 0) > f["clicks"]:
                f["hits"] = [h for h in f["hits"] if h["card"] not in FOUL_ON_PAGE]
                f["trap"] = f["bluff"] = None
            f["clicks"] = r.get("clicks", 0)
            page = norm_name(r["article"])
            if page not in f["seen"]:
                f["seen"].append(page)
                stop = self.race.get("stop")
                if stop and stop["by"] != pid and norm_name(stop["page"]) == page:
                    f["coins"] += FOUL_COINS["stop"]
                for b in self.bounties:
                    if b["by"] is None and norm_name(b["title"]) == page:
                        b["by"] = name
                        f["coins"] += FOUL_COINS["bounty"]
                        self.record(pid, "stop", "bounty", page=b["title"])
        for pid, f in self.players.items():
            stop = self.race.get("stop")
            f["made"] = bool(stop) and (stop["by"] == pid or norm_name(stop["page"]) in f["seen"])
            f["hits"] = [h for h in f["hits"] if not h["until"] or h["until"] > now()]
            if f["cloak"] < now():
                f["cloak"] = 0.0
            if f["live"] and pid not in field:
                f["live"], f["hits"], f["trap"], f["cloak"], f["bluff"] = False, [], None, 0.0, None
                if f["bluffed"]:
                    f["bluffed"] = False
                    self.record(pid, "bluff", "told")
        self.jump()

    def jump(self):
        """Robin Hood is always with the poorest player. A tie moves nothing."""
        live = [pid for pid, f in self.players.items() if f["live"]]
        if self.robin is None or not live:
            return
        least = min(self.players[pid]["coins"] for pid in live)
        if self.robin in live and self.players[self.robin]["coins"] <= least:
            return
        to = random.choice([pid for pid in live if self.players[pid]["coins"] == least])
        self.record(self.robin, "robin", "jump", on=[self.tag(to)])
        self.robin = to

    def record(self, pid, card, how, on=(), table=False, **more):
        """Write down what everyone may know about a play."""
        plays = self.race.setdefault("plays", [])
        plays.append(dict({
            "n": plays[-1]["n"] + 1 if plays else 1, "t": round(now() - self.race.get("created", now()), 1),
            "card": card, "how": how, "by": pid, "by_name": self.players[pid]["name"], "on": list(on),
            "table": table}, **more))
        if how != "jump":
            plays[-1]["line"] = foul_line(plays[-1])

    def tag(self, pid, how="hit", **more):
        return dict({"id": pid, "name": self.players[pid]["name"], "how": how}, **more)

    # -- prices -------------------------------------------------------------

    @staticmethod
    def price(card):
        return FOUL_PRICES.get(card) or FOUL_PRICES[FOUL_GROUP[card]]

    def table_price(self, card, hit):
        """What a card costs on the whole table: its price, and a part of it for
        each person hit, which gets smaller as the table gets bigger."""
        share = 2 if len(self.players) <= 4 else 5 if len(self.players) <= 6 else 8
        return self.price(card) - (-self.price(card) * hit // share)

    @staticmethod
    def for_table(card):
        return FOUL_GROUP[card] in ("easy", "fancy") and card not in ("ransom", "bluff", "close", "robin")

    # -- what may be done to whom -------------------------------------------

    def cant(self, field, pid, card, ask):
        """Why this card can't land on this player, or nothing if it can."""
        f = self.players.get(pid)
        if f is None or pid not in field:
            return f"{f['name'] if f else 'That player'} isn't racing right now"
        on = [h["card"] for h in f["hits"]]
        if card == "colours":
            theme = (field[pid][1].get("view") or {}).get("theme")
            return f"{f['name']} is on those colours already" if theme and theme == ask.get("scheme") else None
        if card == "pull":
            return f"{f['name']} is on that page already" if norm_name(field[pid][1]["article"]) == norm_name(ask["page"]) else None
        if card in on:
            return f"{f['name']} has one of those already"
        if card in FOUL_COVERS and any(c in FOUL_COVERS for c in on):
            return f"Something is covering {f['name']}'s page already"
        limit = self.race.get("card_limit") or 0
        # The newer of two opposites takes the older one's place.
        if limit and len([c for c in on if c not in ("colours", FOUL_OPPOSITES.get(card))]) >= limit:
            return f"{f['name']} has enough to deal with"
        return None

    def land(self, field, pid, card, by, ask):
        f = self.players[pid]
        f["coins"] += FOUL_COINS["hit"]
        if card == "pull":
            f["pulled"] = {"n": (f["pulled"] or {"n": 0})["n"] + 1, "page": ask["page"], "by": self.players[by]["name"]}
            return
        f["hits"] = [h for h in f["hits"] if h["card"] not in (card, FOUL_OPPOSITES.get(card))]
        secs = FOUL_SECONDS.get(card)
        hit = self.held(card, by=by, by_name=self.players[by]["name"], until=now() + secs if secs else 0)
        if card == "colours":
            hit["scheme"] = ask["scheme"]
        if card == "tomato":
            hit.update(x=ask["x"], y=ask["y"])
        f["hits"].append(hit)

    def attack(self, field, by, card, victims, table, ask):
        """Play a card on people, letting their traps have a say. Returns what
        became of each."""
        out = []
        # Decoys last, so that one never sends a card to somebody it is about
        # to hit anyway.
        for pid in sorted(victims, key=lambda v: self.players[v]["trap"] == "decoy"):
            f = self.players[pid]
            trap, f["trap"] = f["trap"], None
            if trap:
                f["coins"] += FOUL_COINS["aim"]
            if trap == "mirror":
                # Whatever they have on them already: they asked for it. Back
                # is back to where the owner of the mirror is.
                back = dict(ask, page=field[pid][1]["article"]) if card == "pull" else ask
                on = [h["card"] for h in self.players[by]["hits"]]
                clash = card in on or card in FOUL_COVERS and any(c in FOUL_COVERS for c in on)
                if not clash:
                    self.land(field, by, card, pid, back)
                out.append(self.tag(pid, "mirror", landed=not clash))
            elif trap == "pickpocket":
                f["hand"].append(self.held(card, table=table, stolen=True))
                out.append(self.tag(pid, "pickpocket"))
            elif trap == "decoy":
                others = [v for v in field if v not in (by, pid) and not self.cant(field, v, card, ask)]
                to = random.choice(others) if others else None
                if to:
                    self.land(field, to, card, by, ask)
                out.append(self.tag(pid, "decoy", to=to))
            else:
                self.land(field, pid, card, by, ask)
                out.append(self.tag(pid))
        return out

    # -- what a player can do -----------------------------------------------

    def act(self, field, pid, ask):
        """One thing a player asks for. Raises Refused with the reason."""
        f, do = self.players.get(pid), ask.get("do")
        if f is None or pid not in field:
            raise Refused("You can only do that while you're racing")
        # Whoever just clicked may have shaken a card off, or reached a page.
        self.tick(field)
        if do == "play":
            self.play(field, pid, f, ask)
        elif do == "buy":
            self.buy(field, pid, f, ask)
        elif do == "sell":
            held = self.find(f, ask)
            f["hand"].remove(held)
            f["coins"] += self.price(held["card"]) // 2
        elif do == "claim":
            what, key = ask.get("what"), f"{ask.get('what')}|{norm_name(ask.get('page'))}"
            if what not in ("golden", "hidden", "quiz") or key in f["claims"]:
                raise Refused("You've had that one")
            f["claims"].append(key)
            f["coins"] += FOUL_COINS[what]
        elif do in ("done", "pay"):
            hit = next((h for h in f["hits"] if h["id"] == ask.get("id")), None)
            if hit and do == "pay" and hit["card"] == "ransom":
                if f["coins"] < FOUL_RANSOM:
                    raise Refused(f"You only have {f['coins']}")
                f["coins"] -= FOUL_RANSOM
                self.players[hit["by"]]["coins"] += FOUL_RANSOM
                f["hits"].remove(hit)
                self.record(pid, "ransom", "paid", on=[self.tag(hit["by"])])
            elif hit and do == "done" and hit["card"] in ("cookie", "captcha", "colours"):
                f["hits"].remove(hit)
        else:
            raise Refused("There's no such card")
        self.jump()
        return {"ok": True, "coins": f["coins"]}

    def find(self, f, ask):
        held = next((h for h in f["hand"] if h["id"] == ask.get("id")), None)
        if held is None:
            raise Refused("You don't have that card any more")
        return held

    def spend(self, f, price):
        if f["coins"] < price:
            raise Refused(f"That costs {price} coins, and you have {f['coins']}")
        f["coins"] -= price

    def buy(self, field, pid, f, ask):
        card = ask.get("card")
        if FOUL_GROUP.get(card) == "defence":
            if card in f["had"]:
                raise Refused("You've had that one this race")
            if any(FOUL_GROUP[h["card"]] == "defence" for h in f["hand"]):
                raise Refused("Use the defence card you have first")
            self.spend(f, self.price(card))
            f["had"].append(card)
            f["hand"].append(self.held(card))
        elif FOUL_GROUP.get(card) == "powerful":
            # Played as it is bought. The price is taken last, so that a card
            # that turns out to be no use costs nothing.
            if f["coins"] < self.price(card):
                self.spend(f, self.price(card))
            getattr(self, "play_" + card)(field, pid, f, ask)
            self.spend(f, self.price(card))
        else:
            raise Refused("That one isn't for sale")

    def play(self, field, pid, f, ask):
        if ask.get("id") == "robin":
            self.play_robin(pid)
            return
        held = self.find(f, ask)
        card = held["card"]
        if FOUL_GROUP[card] == "powerful":          # a stolen one
            getattr(self, "play_" + card)(field, pid, f, ask)
        elif card in FOUL_TRAPS:
            if f["trap"]:
                raise Refused(f"You already have a {FOUL_NAMES[f['trap']]} set")
            f["trap"] = card
        elif card == "cloak":
            f["cloak"] = now() + FOUL_SECONDS["cloak"]
        elif card == "antidote":
            if not f["hits"]:
                raise Refused("There's nothing on you to clear")
            f["hits"] = []
            self.record(pid, card, "wiped")
        elif card == "bluff":
            page = (ask.get("page") or "").strip()[:200]
            if not page or norm_name(page) == norm_name(self.race["target"]):
                raise Refused("Couldn't find a page to bluff with")
            # One more click than they have, as if they had just got there.
            f["bluff"], f["bluffed"] = {"page": page, "clicks": f["clicks"] + 1}, True
        elif card != "close":                       # only their own browser knows the answer to that
            self.play_on(field, pid, f, held, ask)
        f["hand"].remove(held)

    def play_on(self, field, pid, f, held, ask):
        """Play an easy or a fancy card on one person, or on the whole table."""
        card, table = held["card"], bool(held.get("table")) or ask.get("on") == "all"
        if card == "colours" and ask.get("scheme") not in FOUL_THEMES:
            raise Refused("Pick a colour scheme")
        if card == "tomato":
            try:
                ask = dict(ask, **{k: min(1.0, max(0.0, float(ask[k]))) for k in ("x", "y")})
            except (KeyError, TypeError, ValueError):
                raise Refused("Pick where it should land")
        if table:
            if not self.for_table(card):
                raise Refused("That one is for one person")
            victims = [v for v in field if v != pid and not self.cant(field, v, card, ask)]
            if not victims:
                raise Refused("There's nobody to play it on")
            if not held.get("table"):               # stolen from somebody who had paid already
                self.spend(f, self.table_price(card, len(victims)))
        else:
            victims = [ask.get("on")]
            if victims[0] == pid:
                raise Refused("Pick somebody else")
            why = self.cant(field, victims[0], card, ask)
            if why or self.players[victims[0]]["cloak"]:
                raise Refused(why or "There's nobody by that name on your list")
        self.record(pid, card, "played", self.attack(field, pid, card, victims, table, ask), table)

    def play_pull(self, field, pid, f, ask):
        ask = dict(ask, page=field[pid][1]["article"])
        victims = [v for v in field if v != pid and not self.cant(field, v, "pull", ask)]
        if not victims:
            raise Refused("There's nobody to pull")
        self.record(pid, "pull", "played", self.attack(field, pid, "pull", victims, True, ask), True, page=ask["page"])

    def play_stop(self, field, pid, f, ask):
        page, old = field[pid][1]["article"], self.race.get("stop")
        if norm_name(page) == norm_name(self.race.get("start")):
            raise Refused("Everyone has been to the starting page")
        if norm_name(page) == norm_name(self.race["target"]):
            raise Refused("That's the target")
        if old and norm_name(old["page"]) == norm_name(page):
            raise Refused("That's the stop already")
        self.race["stop"] = {"page": page, "by": pid, "by_name": f["name"]}
        self.record(pid, "stop", "played", table=True, page=page)

    def play_target(self, field, pid, f, ask):
        if self.race.get("was"):
            raise Refused("The target has changed once already")
        if any(r.get("finished") for r in self.race["results"].values()):
            raise Refused("Somebody has reached the target already")
        taken = {norm_name(t) for t in [self.race["target"], self.race.get("start"), (self.race.get("stop") or {}).get("page"),
                                        *(b["title"] for b in self.bounties), *(r["article"] for _, r in field.values())]}
        free = [t for t in self.spare if norm_name(t) not in taken]
        if not free:
            raise Refused("Couldn't find a new target")
        self.race["was"], self.race["target"] = self.race["target"], random.choice(free)
        self.record(pid, "target", "played", table=True, page=self.race["target"])

    def play_robin(self, pid):
        """The richest drops to the average of everyone, themselves included,
        and what they lose is shared among the rest: they lose the lead but
        never end up last."""
        if self.robin != pid:
            raise Refused("Robin Hood has gone to somebody poorer")
        live = {p: f["coins"] for p, f in self.players.items() if f["live"]}
        rich = max(live, key=live.get)
        took = live[rich] + -sum(live.values()) // len(live)
        if took < 1:
            raise Refused("Nobody has more than their share")
        rest = sorted((p for p in live if p != rich), key=live.get)
        got = {p: took // len(rest) + (i < took % len(rest)) for i, p in enumerate(rest)}
        self.players[rich]["coins"] -= took
        for p, n in got.items():
            self.players[p]["coins"] += n
        self.robin = None
        self.record(pid, "robin", "played", [self.tag(rich)], took=took, got=got)

    # -- between machines ---------------------------------------------------

    def pack(self):
        """Everything another machine needs. Clocks differ, so times go as
        seconds left. Machines may know secrets; browsers may not."""
        left = lambda t: max(0.1, round(t - now(), 1)) if t else 0
        return {"v": self.version, "robin": self.robin, "answers": self.answers,
                "bounties": [{"hint": b["hint"], "by": b["by"]} for b in self.bounties],
                "players": {pid: dict(f, seen=[], claims=[], cloak=left(f["cloak"]),
                                      hits=[dict(h, until=left(h["until"])) for h in f["hits"]])
                            for pid, f in self.players.items()},
                "race": {k: self.race.get(k) for k in ("target", "was", "stop")},
                # The latest are enough: each machine keeps those it has heard of.
                "plays": (self.race.get("plays") or [])[-12:]}

    def unpack(self, msg):
        """Take the account of the machine that decides. Says what is new."""
        if msg["v"] <= self.version:
            return []
        at = lambda left: now() + left if left else 0
        self.version, self.robin, self.answers, self.bounties = msg["v"], msg["robin"], msg["answers"], msg["bounties"]
        self.players = {pid: dict(f, cloak=at(f["cloak"]), hits=[dict(h, until=at(h["until"])) for h in f["hits"]])
                        for pid, f in msg["players"].items()}
        self.race.update({k: v for k, v in msg["race"].items() if v is not None})
        plays = self.race.setdefault("plays", [])
        new = [p for p in msg["plays"] if not plays or p["n"] > plays[-1]["n"]]
        plays += new
        return new

    # -- what a browser is told ---------------------------------------------

    def disguise(self, p):
        """A player as the others see them: with what is on them, and without
        what they are hiding."""
        f = self.players.get(p["id"])
        if not f:
            return p
        left = lambda h: max(0.0, round(h["until"] - now(), 1)) if h["until"] else 0
        p = dict(p, cp_done=int(f["made"]), hits=[dict({k: h[k] for k in ("id", "card", "scheme", "x", "y") if k in h}, left=left(h)) for h in f["hits"]])
        if self.race.get("see_state"):
            p.update(coins=f["coins"], hand=self.hand_of(p["id"]))
        if f["cloak"] > now():
            p.update(cloaked=True, article=None, path=[], times=[], hits=[])
        elif f["bluff"]:
            page = f["bluff"]["page"]
            p.update(article=page, clicks=f["bluff"]["clicks"], path=p["path"] + [page],
                     times=p["times"] + p["times"][-1:], path_len=p["path_len"] + 1)
        return p

    def hand_of(self, pid):
        """A hand as the others may see it. A trap that is set, or a Bluff whose
        run isn't over, is still in it, or its going would give it away."""
        f = self.players[pid]
        return [h["card"] for h in f["hand"]] + [f["trap"]] * bool(f["trap"]) + ["bluff"] * f["bluffed"] + \
            ["robin"] * (self.robin == pid)

    def view(self, field, pid):
        """A player's own cards, as their browser is sent them."""
        f = self.players.get(pid)
        if f is None:
            return None
        left = lambda t: max(0.0, round(t - now(), 1)) if t else 0
        hand = []
        for h in f["hand"]:
            card, more = h["card"], {}
            if FOUL_GROUP[card] in ("easy", "fancy") and card not in ("bluff", "close"):
                # Why each of the others can't be hit, so the page needn't work
                # it out, and the price of hitting all who can.
                others = [v for v in self.players if v != pid]
                no = {v: why for v in others for why in [self.cant(field, v, card, {})] if why}
                more = {"no": no}
                if self.for_table(card) and len(others) > 1:
                    more["price"] = 0 if h.get("table") else self.table_price(card, max(1, len(others) - len(no)))
            hand.append(dict(h, group=FOUL_GROUP[card], sells=self.price(card) // 2, **more))
        if self.robin == pid:
            hand.append({"id": "robin", "card": "robin", "group": "fancy"})
        busy = any(FOUL_GROUP[h["card"]] == "defence" for h in f["hand"])
        shop = [{"card": c, "price": self.price(c)} for c in FOUL_CARDS["powerful"]] + \
               [{"card": c, "price": self.price(c), "no": "Use the one you have first" if busy else ""}
                for c in FOUL_CARDS["defence"] if c not in f["had"] and not (c == "decoy" and self.few)]
        return {"coins": f["coins"], "hand": hand, "shop": shop, "trap": f["trap"], "cloak": left(f["cloak"]),
                "bluff": bool(f["bluff"]), "pulled": f["pulled"],
                "hits": [dict(h, until=None, left=left(h["until"])) for h in f["hits"]],
                "bounties": [{"hint": b["hint"], "by": b["by"]} for b in self.bounties]}


# --------------------------------------------------------------------------
# Shared game state.  Guarded by one lock''')

# ---- state ----------------------------------------------------------------
once('''        self.rabbit_seen = {}       # player id -> pages already scored with

    # -- local''', '''        self.rabbit_seen = {}       # player id -> pages already scored with

        self.foul = None            # the cards of the race going on, if it has any

    # -- local''')
once('''    def hunting(self, race):
        """Everyone still in a rabbit game, on any machine, and where they are:
        player id -> (name, page, the target their browser picked)."""
        runs = [(p.id, p.name, p.run or {}) for p in self.locals.values() if not p.out]
        runs += [(pid, q.get("name", "?"), q) for pid, q in self.peers.items()]
        return {pid: (name, r["article"], r.get("goal")) for pid, name, r in runs
                if r.get("race_id") == race["race_id"] and r.get("article")
                and not r.get("gave_up") and not r.get("finished")}
''', '''    def field(self, race):
        """Everyone still racing, on any machine: player id -> (name, their run)."""
        runs = [(p.id, p.name, p.run or {}) for p in self.locals.values() if not p.out]
        runs += [(pid, q.get("name", "?"), q) for pid, q in self.peers.items()]
        return {pid: (name, r) for pid, name, r in runs
                if r.get("race_id") == race["race_id"] and r.get("article")
                and not r.get("gave_up") and not r.get("finished")}

    def hunting(self, race):
        """Everyone still in a rabbit game, and where they are: player id ->
        (name, page, the target their browser picked)."""
        return {pid: (name, r["article"], r.get("goal")) for pid, (name, r) in self.field(race).items()}
''')
once('''        live.sort(key=lambda x: x["name"].lower())
        return live
''', '''        if self.foul and race and self.foul.race is race:
            live = [self.foul.disguise(p) for p in live]
        live.sort(key=lambda x: x["name"].lower())
        return live
''')
once('''                "peek_vote": q.peek_vote,
                # Counted against''', '''                "peek_vote": q.peek_vote, "view": run.get("view"),
                # Counted against''')
once('''                "peek_vote": p.get("peek_vote"),
                "race_id"''', '''                "peek_vote": p.get("peek_vote"), "view": p.get("view"),
                "race_id"''')
once('''            race = self.active_race()
            return {
                "version": self.version,''', '''            race = self.active_race()
            shown = with_scoring(race, me.id)
            if shown and shown.get("plays") and not (me.run or {}).get("done"):
                shown["plays"] = shown["plays"][-12:]       # Results wants them all, a race only the news
            return {
                "version": self.version,''')
once('''                "race": with_scoring(race, me.id),''', '''                "race": shown,''')
once('''                "my_run": me.run,
''', '''                "foul": self.foul.view(self.field(race), me.id) if self.foul and race and self.foul.race is race else None,
                "my_run": me.run,
''')
once('''            shown = with_scoring(race)
            if race and not over:''', '''            shown = with_scoring(race)
            peers = [p for p in self.everyone(race) if not p.get("cloaked")]
            if race and not over:''')
once('''                "peers": [{k: p.get(k) for k in fields} for p in self.everyone(race)],
''', '''                "peers": [{k: p.get(k) for k in fields} for p in peers],
                # Robin Hood changing hands included: only this screen shows it.
                "plays": (race.get("plays") or [])[-12:] if race else [],
''')

# ---- network --------------------------------------------------------------
once('''                              "path", "times", "path_len", "scroll", "cp_done", "goal", "found_n"):''',
     '''                              "path", "times", "path_len", "scroll", "cp_done", "goal", "found_n",
                              "view", "asks"):''')
once('''                          "cp_done", "peek_vote", "guest", "goal", "found_n"):''',
     '''                          "cp_done", "peek_vote", "guest", "goal", "found_n", "view", "asks"):''')
once('''                    st.active_race_id = race["race_id"]
                    st.turn_at, st.host_heard = None, now()
''', '''                    st.active_race_id = race["race_id"]
                    st.turn_at, st.host_heard = None, now()
                    st.foul = Foul(race) if race.get("kind") == "foul" else None
''')
once('''            elif kind == "digest":''', '''            elif kind == "foul":
                if st.foul and st.foul.race["race_id"] == msg.get("race_id") and \\
                        st.foul.race["host"] != self.process_id:
                    st.host_heard = now()
                    for play in st.foul.unpack(msg):
                        if play["how"] != "jump":
                            st.add_event(play["line"], "race")
                    changed = True

            elif kind == "digest":''')
once('''                race["turns"] = race["turns"] or []
''', '''                race["turns"] = race["turns"] or []
            if race["kind"] == "foul":
                race.update({k: incoming.get(k) for k in ("host", "card_limit", "see_state", "stop", "was")})
                race["plays"] = list(incoming.get("plays") or [])
''')
once('''                    "goal": run.get("goal"),
                    # How far down''', '''                    "goal": run.get("goal"), "view": run.get("view"), "asks": run.get("asks") or [],
                    # How far down''')
once('''    def beacon_loop(self):
        last_digest = 0.0
        while self.running:
            st = self.state
            hunt = self.rabbit_step()
''', '''    def foul_step(self):
        """Move a Foul play race on, if it's ours to decide: answer what the
        other machines' players have asked for, and send everyone how it stands.
        All of it every time, so a lost packet is made good by the next one."""
        st = self.state
        with st.lock:
            foul, race = st.foul, st.active_race()
            if not foul or foul.race is not race or race["host"] != self.process_id:
                return
            foul.tick(st.field(race))
            for pid, q in list(st.peers.items()):
                for ask in q.get("asks") or []:
                    if ask["n"] not in foul.answers:
                        foul.answers[ask["n"]] = self.settle(foul, pid, ask)
            # An answer is asked for until it has been heard, which takes no time at all.
            foul.answers = dict(list(foul.answers.items())[-60:])
            for play in race.get("plays") or []:
                if play["n"] > foul.told and play["how"] != "jump":
                    st.add_event(play["line"], "race")
            foul.told = (race.get("plays") or [{"n": 0}])[-1]["n"]
            msg = dict(foul.pack(), type="foul", race_id=race["race_id"], **{"from": self.process_id})
        self.send(msg)

    def settle(self, foul, pid, ask):
        try:
            return foul.act(self.state.field(foul.race), pid, ask)
        except Refused as why:
            return {"ok": False, "error": str(why)}

    def beacon_loop(self):
        last_digest = 0.0
        while self.running:
            st = self.state
            hunt = self.rabbit_step()
            self.foul_step()
''')
once('''        """The beacon's job minus the network: keep the browsers fed."""
        while self.running:
            st = self.state
            hunt = self.rabbit_step()
''', '''        """The beacon's job minus the network: keep the browsers fed."""
        while self.running:
            st = self.state
            hunt = self.rabbit_step()
            self.foul_step()
''')

# ---- actions --------------------------------------------------------------
once('''                "/api/score_rules": self.act_score_rules,
            }''', '''                "/api/score_rules": self.act_score_rules,
                "/api/foul": self.act_foul,
                "/api/view": self.act_view,
            }''')
once('''            if body.get("kind") == "rabbit" and len(targets) < 3:
                raise ValueError("a rabbit needs somewhere to go")
''', '''            if body.get("kind") == "rabbit" and len(targets) < 3:
                raise ValueError("a rabbit needs somewhere to go")
            bounties = [{"title": b["title"].strip()[:200], "hint": b["hint"].strip()[:200]} for b in body.get("bounties") or []
                        if isinstance(b, dict) and isinstance(b.get("title"), str) and isinstance(b.get("hint"), str)
                        and norm_name(b["title"]) not in (norm_name(start), norm_name(target))]
''')
once('''in ("classic", "advanced", "lost") + NO_TARGET''', '''in ("classic", "advanced", "lost", "foul") + NO_TARGET''')
once('''                elif body.get("handicap"):
                    race["handicaps"] = state.compute_handicaps()
''', '''                elif body.get("handicap"):
                    race["handicaps"] = state.compute_handicaps()
                state.foul = None
                if race["kind"] == "foul":
                    race.update(host=net.process_id, plays=[], stop=None, was=None)
                    # Picked here, so whoever set the race up doesn't know which.
                    random.shuffle(bounties)
                    state.foul = Foul(race, targets, bounties[:FOUL_BOUNTIES])
                    here = [(p.id, p.name) for p in state.locals.values()]
                    here += [(pid, p.get("name", "?")) for pid, p in state.peers.items()]
                    state.foul.few = len(here) < 3
                    for pid, name in here:
                        state.foul.seat(pid, name)
''')
once('''                goal = body.get("goal")
                run["goal"] = goal if isinstance(goal, dict) else None
''', '''                goal = body.get("goal")
                run["goal"] = goal if isinstance(goal, dict) else None
                if race.get("kind") == "foul":
                    # Apart from the route, which Back takes pages out of: a
                    # stop somebody has been to stays made.
                    run["seen"] = list(dict.fromkeys((run.get("seen") or []) + [norm_name(run["article"])]))
                    for k in ("backs", "pulled"):       # so that a reload picks up where it was
                        run[k] = max(run.get(k) or 0, int(body.get(k) or 0))
''')
once('''            net.rabbit_step()       # a catch shouldn't wait for the next tick
''', '''            net.rabbit_step()       # a catch shouldn't wait for the next tick
            net.foul_step()
''')
once('''                    skipped = missing_checkpoints(race, route)
''', '''                    skipped = missing_checkpoints(race, route)
                    stop = race.get("stop")
                    if stop and stop["by"] != me.id and norm_name(stop["page"]) not in \\
                            {norm_name(t) for t in route} | set((me.run or {}).get("seen") or []):
                        skipped.append(stop["page"])
''')
once('''            net.send_state()
            net.rabbit_step()
            save_history(state)
''', '''            net.send_state()
            net.rabbit_step()
            net.foul_step()
            save_history(state)
''')
once('''        def act_clock(self, body, me):''', '''        def act_view(self, body, me):
            """What the others need to know of a player's screen in Foul play:
            its shape, to aim a tomato at, its colours, and where along it
            their light is."""
            with state.lock:
                run = me.run
                if not run or run.get("race_id") != body.get("race_id"):
                    return {"ok": False}
                view = run.setdefault("view", {})
                if body.get("theme") in FOUL_THEMES:
                    view["theme"] = body["theme"]
                for k, most in (("w", 9999), ("h", 9999), ("x", 1)):
                    if isinstance(body.get(k), (int, float)):
                        view[k] = min(most, max(0, round(body[k], 2)))

        def act_foul(self, body, me):
            """Play, buy, sell or deal with a card."""
            with state.lock:
                race, foul = state.active_race(), state.foul
                if not race or race.get("kind") != "foul" or not foul or foul.race is not race:
                    return {"ok": False, "error": "There are no cards in this race"}
                if self.for_another_race(body, race, me) or (me.run or {}).get("race_id") != race["race_id"]:
                    return {"ok": False, "error": "You can only do that while you're racing"}
                ask = {k: body[k] for k in ("do", "id", "card", "on", "scheme", "x", "y", "page", "what") if k in body}
                if race["host"] == net.process_id:
                    answer = net.settle(foul, me.id, ask)
                    state.bump()
                else:
                    ask["n"] = uuid.uuid4().hex[:8]
                    me.run.setdefault("asks", []).append(ask)
            if race["host"] == net.process_id:
                net.foul_step()
                return answer
            # Asked with everything this player's machine sends, again and again
            # until the machine that decides has said what came of it.
            net.send_state()
            for _ in range(60):
                with state.lock:
                    answer = foul.answers.get(ask["n"])
                if answer:
                    break
                time.sleep(0.05)
            with state.lock:
                me.run["asks"] = [a for a in me.run.get("asks") or [] if a["n"] != ask["n"]]
            return answer or {"ok": False, "error": "The computer that started this race isn't answering"}

        def act_clock(self, body, me):''')
q = [l for l in s.split("\n") if l.startswith("QUIET_ACTIONS")]
assert len(q) == 1, q
print(q[0])
once(q[0], q[0].replace('"/api/scroll"', '"/api/scroll", "/api/view"'))

open(PATH, "w", encoding="utf-8", newline="\n").write(s)
print("done")
