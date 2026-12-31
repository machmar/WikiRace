# -*- coding: utf-8 -*-
"""Hook Foul play into ui.html (issue #3): the places outside its own block of
styles and script, which live in ui.html under "foul play".

Run once; every anchor has to be there exactly once. Kept as a record.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, "..", "..", "ui.html")
s = open(PATH, encoding="utf-8").read()


def once(old, new, n=1):
    global s
    assert s.count(old) == n, (s.count(old), old)
    s = s.replace(old, new)


css, js = (open(os.path.join(sys.argv[1], f), encoding="utf-8").read() for f in ("foul.css", "foul.js"))
once("  /* ---------- phones ----------\n", css + "  /* ---------- phones ----------\n")
once("""/* ------------------------------------------------------------------ *
 * Rabbit
 *""", js + """/* ------------------------------------------------------------------ *
 * Rabbit
 *""")

# ---- markup ---------------------------------------------------------------
once('''<div id="article-wrap"><div id="company" role="status" aria-live="polite" hidden></div><div id="article"></div></div>''',
     '''<div id="article-box">
        <div id="article-wrap"><div id="company" role="status" aria-live="polite" hidden></div><div id="article"></div></div>
        <div id="fp-quiz" class="card" hidden></div>
        <div id="fp-dark" hidden></div><div id="fp-splats"></div><div id="fp-cover" hidden></div>
      </div>''')
once('''<span><span class="wide-only">← </span>Back</span></button>''',
     '''<span><span class="wide-only">← </span>Back<span id="back-cost"></span></span></button>''')
once('''      <button id="btn-peek" hidden>Reveal target?</button>''',
     '''      <button id="btn-cards" aria-haspopup="dialog" hidden><svg class="ph-only" viewBox="0 0 16 16" aria-hidden="true"><path d="M5.500 2.500h7a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1h-7a1 1 0 0 1-1-1v-9a1 1 0 0 1 1-1zM2.500 4.500v8M9 6v4M7 8h4"/></svg><span></span></button>
      <button id="btn-peek" hidden>Reveal target?</button>''')
once('''<button data-k="rabbit">Rabbit</button>''', '''<button data-k="rabbit">Rabbit</button><button data-k="foul">Foul play</button>''')

# ---- racing ---------------------------------------------------------------
once('''  ev.preventDefault();
  if (a.classList.contains("dead")) { toast(''', '''  ev.preventDefault();
  if (a.classList.contains("dead")) { toast(''')
once('''$("article").addEventListener("click", (ev) => {
  const a = ev.target.closest("a");
  if (!a) return;
''', '''$("article").addEventListener("click", (ev) => {
  const a = ev.target.closest("a"), no = foulBlocks(ev, a);
  if (no) { ev.preventDefault(); toast(no); return; }
  if (!a) return;
''')
once('''    if (el) el.scrollIntoView({ block: "center" });
    return;''', '''    if (el && upsideDown()) $("article-wrap").scrollTop = howFarDown(el.getBoundingClientRect()) - $("article-wrap").clientHeight / 2;
    else if (el) el.scrollIntoView({ block: "center" });
    return;''')
once('''  if (!S.running) { toast("No race running"); return; }
  navigate(a.dataset.page, true);''', '''  if (!S.running) { toast("No race running"); return; }
  if (a.classList.contains("fp-gold")) claim("golden", S.current, "A golden link: 3 coins");
  navigate(a.dataset.page, true);''')
once('''async function navigate(title, countsAsClick) {
  if (S.loading) return;''', '''/* `countsAsClick` is "pull" when another player's card did it: a new page on
   the route, but no click. */
async function navigate(title, countsAsClick) {
  if (S.loading) return;''')
once('''!S.path.some(t => norm(t) === norm(canon));
      S.clicks++;
''', '''!S.path.some(t => norm(t) === norm(canon)) &&
                      !S.seen.has(norm(canon));
      if (countsAsClick !== "pull") S.clicks++;
      if (isFoul(S.race) && countsAsClick === true && !foul.stepping) foulOnwards();
''')
once('''      S.stepTimes.push(round1(elapsed()));   // when, on the fair clock
''', '''      S.stepTimes.push(round1(elapsed()));   // when, on the fair clock
      if (countsAsClick === "pull") S.floor = S.path.length - 1;
''')
once('''    showArticle(canon, html);
    renderCrumbs();
    renderGoalBar(S.race);''', '''    showArticle(canon, html);
    foulPage(canon);
    renderCrumbs();
    renderGoalBar(S.race);''')
once('''    const top = el.getBoundingClientRect().top - wrap.getBoundingClientRect().top
                + wrap.scrollTop;
    wrap.scrollTop = Math.max(0, top - 10);''', '''    wrap.scrollTop = Math.max(0, howFarDown(el.getBoundingClientRect()) - 10);''')
once('''  setFlag(back, "disabled", !S.running || backTrail().length < 2 || S.loading);
''', '''  setFlag(back, "disabled", !S.running || backTrail().length - (isFoul(S.race) ? S.floor : 0) < 2 || S.loading);
  setText($("back-cost"), isFoul(S.race) && S.running ? " −" + backCost() + "s" : "");
''')
once('''    const top = $("article-wrap").getBoundingClientRect().top;
    find.at = Math.max(0, find.hits.findIndex(r => r.getBoundingClientRect().top >= top));''',
     '''    const top = $("article-wrap").scrollTop;
    find.at = Math.max(0, find.hits.findIndex(r => howFarDown(r.getBoundingClientRect()) >= top));''')
once('''  if (jump && now) now.startContainer''', '''  if (jump && now && upsideDown()) $("article-wrap").scrollTop = howFarDown(now.getBoundingClientRect()) - $("article-wrap").clientHeight / 2;
  else if (jump && now) now.startContainer''')
once('''elapsed: elapsed(), found: S.found, goal: S.goal,
    });''', '''elapsed: elapsed(), found: S.found, goal: S.goal, backs: S.backs, pulled: S.pulled,
    });''')
once('''  trail.pop();                                   // stepping back is free, as is traditional
  const prev = trail.pop();
  if (trail === S.path) S.stepTimes.splice(-2);
  await navigate(prev, true);
''', '''  if (isFoul(S.race)) {
    if (trail.length - S.floor < 2) return;      // somebody pulled you here
    const cost = backCost();
    S.backs++;
    foulFine(cost);
    toast("Going back cost you " + cost + " seconds");
  }
  foul.stepping = true;
  trail.pop();                                   // otherwise stepping back is free, as is traditional
  const prev = trail.pop();
  if (trail === S.path) S.stepTimes.splice(-2);
  await navigate(prev, true);
  foul.stepping = false;
''')

# ---- one click away, told apart from telling where ------------------------
once('''async function linkIsOnScreen(article, target, lang) {
  const { html }''', '''async function linkIsOnScreen(article, target, lang) {
  return (await pageLinks(article, lang)).some(t => norm(t) === norm(target));
}

/* Every article a page links to that a player could click. */
async function pageLinks(article, lang) {
  const { html }''')
once('''    const want = norm(target);
    return [...probe.querySelectorAll('a[href^="/wiki/"]')].some(a => {
      const href = a.getAttribute("href");
      return norm(pageFromHref(href)) === want && linkIsPlayable(href) &&
             a.getClientRects().length > 0;
    });''', '''    return [...probe.querySelectorAll('a[href^="/wiki/"]')].filter(a =>
      linkIsPlayable(a.getAttribute("href")) && a.getClientRects().length > 0).map(a => pageFromHref(a.getAttribute("href")));''')
once('''  if (race.show_positions === false) return;       // same secrecy as everywhere else
''', '''  // Same secrecy as everywhere else, but a race with a Bluff in it says who is
  // one click away even then, or any such shout would have to be a bluff.
  const hidden = race.show_positions === false;
  if (hidden && !isFoul(race)) return;
''')
once('''      ticker.lines.push({
        t: Date.now(), name: p.name, color: p.color,
        text: "→ " + p.article, clicks: p.clicks,
      });''', '''      if (!hidden) ticker.lines.push({
        t: Date.now(), name: p.name, color: p.color,
        text: "→ " + p.article, clicks: p.clicks,
      });''')

# ---- the Extra stop, which is a checkpoint for everyone but one -----------
once('''function raceCheckpoints(race) {
  if (!race) return [];
''', '''function raceCheckpoints(race) {
  if (!race) return [];
  // Whoever put an Extra stop down doesn't owe it, while the race is on.
  if (isFoul(race)) return race.stop && !(!S.done && S.snap && S.snap.me && race.stop.by === S.snap.me.id && race.race_id === S.raceId) ? [race.stop.page] : [];
''')
once('''  const visited = new Set(S.path.map(norm));
  const done = stops''', '''  const visited = new Set([...S.path.map(norm), ...S.seen]);
  const done = stops''')
once('''  const visited = new Set(S.path.map(norm));
  const owed''', '''  const visited = new Set([...S.path.map(norm), ...S.seen]);
  const owed''')
once('''  const stops = raceCheckpoints(race), slots = raceSlots(race);
  if (stops.length) {
    const list''', '''  if (isFoul(race)) {
    hard(add("Cards", "3 easy, 2 fancy and 1 defence card each", "6 cards each"), "foul");
    add("Cards", race.card_limit ? "At most " + race.card_limit + " on one player at once" : "Any number on one player at once",
        race.card_limit && "at most " + race.card_limit + " on you");
    if (race.see_state) add("Cards", "Everyone sees everyone's cards and coins", "cards shown");
    if (race.stop) add("Cards", "Extra stop at " + race.stop.page + ", by " + race.stop.by_name);
    if (race.was) add("Cards", "The target was " + race.was + " to begin with");
  }
  const stops = isFoul(race) ? [] : raceCheckpoints(race), slots = raceSlots(race);
  if (stops.length) {
    const list''')
once('''    checkpoints: raceCheckpoints(race).slice(), checkpoint_slots: raceSlots(race).slice(),
    show_positions''', '''    checkpoints: isFoul(race) ? [] : raceCheckpoints(race).slice(), checkpoint_slots: isFoul(race) ? [] : raceSlots(race).slice(),
    show_positions''')
once('''    ...(isRabbit(race) ? { turn_limit''', '''    ...(isFoul(race) ? { card_limit: race.card_limit || 0, see_state: !!race.see_state } : {}),
    ...(isRabbit(race) ? { turn_limit''')

# ---- coming and going -----------------------------------------------------
once('''  S.found = ((mine && mine.found) || []).slice();
''', '''  S.found = ((mine && mine.found) || []).slice();
  foulEnter(race, mine);
''')
once('''    renderGoalBar(race);
    return;
  }

  S.clicks = 0;''', '''    renderGoalBar(race);
    postView();
    return;
  }

  S.clicks = 0;''')
once('''  reportProgress();
  updateHud();
  renderGoalBar(race);
}

const round1''', '''  foulPage(S.current || startPage);
  reportProgress();
  updateHud();
  renderGoalBar(race);
  if (isFoul(race)) setTimeout(postView, 150);       // once the game knows we have begun
}

const round1''')
once('''      '<div class="ph-only cd-rules">' + $("rules").innerHTML''', '''      (isFoul(race) ? '<div class="cd-hand" id="cd-hand">' + (S.snap.foul ? handPills(S.snap.foul) : "") + "</div>" : "") +
      '<div class="ph-only cd-rules">' + $("rules").innerHTML''')
once('''  renderRabbit(snap);
  const twin''', '''  renderRabbit(snap);
  renderFoul(snap);
  const twin''')
once('''  else if (!$("vote-scrim").hidden) closeVote();
''', '''  else if (!$("vote-scrim").hidden) closeVote();
  else if ($("cards-overlay")) closeCards();
''')
once('''  b.onclick = () => applyTheme(b.dataset.theme);
''', '''  b.onclick = () => {
    applyTheme(b.dataset.theme);
    // Your own colours back, so the card that changed them is dealt with.
    const card = S.running && S.snap && S.snap.foul && S.snap.foul.hits.find(h => h.card === "colours");
    if (card) foulDo({ do: "done", id: card.id });
    postView();
  };
''')

# ---- the racers list ------------------------------------------------------
once('''    me: true,
    active: !!race && !mine.late,
    out: snap.me.out,
  });''', '''    me: true,
    active: !!race && !mine.late,
    out: snap.me.out,
    ...(snap.foul ? { hits: S.running ? myHits(snap.foul) : [], view: { x: foul.x }, coins: S.running ? snap.foul.coins : null,
                      hand: isFoul(race) && race.see_state && S.running ? snap.foul.hand.map(h => h.card) : [], trap: snap.foul.trap, bluff: snap.foul.bluff } : {}),
  });''')
once('''  for (const p of snap.peers) {
    rows.push({''', '''  for (const p of snap.peers) {
    if (p.cloaked) continue;
    rows.push({
      hits: p.hits, view: p.view, coins: p.coins, hand: p.hand,''')
once('''  const stops = raceCheckpoints(race).length || hunted(race).length;

  // Visibility''', '''  const stops = isFoul(race) ? (race.stop ? 1 : 0) : raceCheckpoints(race).length || hunted(race).length;
  if (stops && isFoul(race)) rows[rows.findIndex(r => r.me)].cp_done = race.stop.by === snap.me.id || S.seen.has(norm(race.stop.page)) ? 1 : 0;

  // Visibility''')
once('''  const reveal = !(snap.race && snap.race.show_positions === false);

  setHTML(host, rows.map(r => {
    let where;''', '''  const reveal = !(snap.race && snap.race.show_positions === false), warn = reveal || isFoul(race);

  setHTML(host, rows.map(r => {
    let where;
    const fx = isFoul(race) && r.active && !r.finished && !r.gave_up && !r.out ? foulBox(r) : null;''')
once('''    else where = '<span class="at">' + esc(r.article || "loading…") + "</span>";

    // Never''', '''    else where = '<span class="at">' + (fx ? fx.text(r.article || "loading…", pageBar) : esc(r.article || "loading…")) + "</span>";

    // Never''')
once('''    const near = !r.me && r.active && reveal && ''', '''    const near = !r.me && r.active && warn && ''')
once('''    return '<div class="row in-card racer' + (r.me ? " me" : "")''', '''    return '<div data-p="' + esc(r.id) + '" class="row racer' + (fx ? fx.cls : " in-card") + (r.me ? " me" : "")''')
once('''      '<div class="who"><div class="nm">' + esc(r.name) +
      (showCp''', '''      '<div class="who"><div class="nm">' + (fx ? fx.text(r.name, nameBar) : esc(r.name)) +
      (fx && r.me && r.trap ? '<span class="pip fp-pip">' + cardName(r.trap) + " set</span>" : "") +
      (fx && r.me && r.bluff ? '<span class="pip fp-pip">bluffing</span>' : "") +
      (showCp''')
once('''               (r.said ? "You said they left — undo" : "Say they left") + "</button>" : "") + "</div>" +
      '<div class="n">' + (r.active ? r.n : "") + "</div></div>";
  }).join(""));
''', '''               (r.said ? "You said they left — undo" : "Say they left") + "</button>" : "") + (fx ? fx.has : "") + "</div>" +
      '<div class="n">' + (r.active ? r.n : "") + "</div>" + (fx ? fx.top : "") + "</div>";
  }).join(""));
  if (isFoul(race)) dressBoxes(host, rows);
''')
once('''    const near = reveal && !r.finished && !r.gave_up && r.article &&
                 S.nearSet''', '''    const near = (reveal || isFoul(S.race)) && !r.finished && !r.gave_up && r.article &&
                 S.nearSet''')

# ---- setting one up -------------------------------------------------------
once('''    blurb: "One of you runs, the rest hunt. Catch the rabbit and it's your turn to run." },
];''', '''    blurb: "One of you runs, the rest hunt. Catch the rabbit and it's your turn to run." },
  { id: "foul", name: "Foul play",
    blurb: "A plain race, except that everyone holds cards for ruining somebody else's." },
];''')
once('''  if (id === "advanced") return''', '''  if (id === "foul") return '<div class="mv"><div style="position:absolute;inset:0;rotate:180deg">' + article + "</div></div>";
  if (id === "advanced") return''')
once('''  hunt_limit: 600, ''', '''  card_limit: 0, see_state: false,      // Foul play's own
  hunt_limit: 600, ''')
once('''  const advanced = mode === "advanced", rabbit = mode === "rabbit";
  // Classic is the plain race: no stops on the way, and the clock decides.
  if (mode === "classic") {''', '''  const advanced = mode === "advanced", rabbit = mode === "rabbit", cards = mode === "foul";
  // Classic is the plain race: no stops on the way, and the clock decides. So
  // is Foul play, until somebody plays a card.
  if (mode === "classic" || cards) {''')
once('''        "(they can go and wait there)</span></span></div>" : "") +
''', '''        "(they can go and wait there)</span></span></div>" : "") +
      (cards ? '<div class="toggle" id="c-state" style="margin-top:var(--s-3)"><div class="track"></div>' +
        '<span>See other players\\' state <span class="muted tiny">(everyone\\'s cards and coins, in the racers list and on the room screen)' +
        "</span></span></div>" : "") +
''')
once('''        '<div id="c-toc"></div></div>' +
''', '''        '<div id="c-toc"></div></div>' +
        (cards ? '<div><label class="sub-label">Cards on one player at once</label><div id="c-cards"></div></div>' : "") +
''')
once('''  if (mode === "classic" || rabbit) ov.querySelectorAll(".race")''', '''  if (mode === "classic" || rabbit || cards) ov.querySelectorAll(".race")''')
once('''  if (rabbit) bindToggle("#c-show-target", "show_target");
''', '''  if (rabbit) bindToggle("#c-show-target", "show_target");
  if (cards) {
    bindToggle("#c-state", "see_state");
    makeDropdown(q("#c-cards"), [[0, "No limit"], ...[1, 2, 3, 4, 5].map(n => [n, String(n)])], cfg.card_limit,
                 (v) => { cfg.card_limit = parseInt(v, 10) || 0; syncSettings(); });
  }
''')
once('''    if (rabbit) q("#c-show-target").classList.toggle("on", cfg.show_target);
''', '''    if (rabbit) q("#c-show-target").classList.toggle("on", cfg.show_target);
    if (cards) q("#c-state").classList.toggle("on", cfg.see_state);
''')
once('''    if (cfg.ban_hubs) notes.push("no hubs");
''', '''    if (cards && cfg.see_state) notes.push("cards shown");
    if (cards && cfg.card_limit) notes.push("at most " + cfg.card_limit + (cfg.card_limit > 1 ? " cards" : " card") + " on you");
    if (cfg.ban_hubs) notes.push("no hubs");
''')
once('''      let starts = [], targets = [];
''', '''      let starts = [], targets = [], bounties = [];
      if (cards) {
        go.textContent = "Shuffling the cards…";
        // For a New target, and for the bounties. The race goes ahead without
        // them if Wikipedia is slow: the server says so when it matters.
        try {
          targets = await huntList(lang, cs, cfg.ban_hubs, 40);
          const d = await wiki({ action: "query", titles: targets.slice(20).join("|"), prop: "description" }, lang);
          bounties = Object.values(d.query.pages).filter(p => p.description).map(p => ({ title: p.title, hint: p.description }));
          targets = targets.slice(0, 20);
        } catch (e) { /* a race without them */ }
      }
''')
once('''list: final, targets,
''', '''list: final, targets, bounties,
        card_limit: cfg.card_limit, see_state: cfg.see_state,
''')

# ---- afterwards -----------------------------------------------------------
once('''  // The bonus honours whichever measure the race wasn't scored on.
''', '''  if (isFoul(race)) {
    const count = (names) => [...names.reduce((m, n) => m.set(n, (m.get(n) || 0) + 1), new Map())].sort((a, b) => b[1] - a[1])[0];
    const played = (race.plays || []).filter(p => p.how === "played");
    const dirty = count(played.map(p => p.by_name)), hit = count(played.flatMap(p => p.on.filter(v => v.how === "hit").map(v => v.name)));
    if (dirty) out.push({ ic: "🃏", t: "Dirtiest player", v: dirty[0], d: dirty[1] + (dirty[1] === 1 ? " card played" : " cards played") });
    if (hit && hit[1] > 1) out.push({ ic: "🍅", t: "Everyone's favourite target", v: hit[0], d: "hit " + hit[1] + " times" });
  }

  // The bonus honours whichever measure the race wasn't scored on.
''')

# ---- the room screen ------------------------------------------------------
once('''  const race = snap.race, over = snap.over;
  S.snap = snap;
''', '''  const race = snap.race, over = snap.over;
  S.snap = snap;
  if (race && race.race_id !== room.race) { room.race = race.race_id; foul.told = null; foul.bodies.clear(); }
  if (isFoul(race) && !over) flights($("room-race"), newPlays(snap.plays || []));
''')
once('''        const i = place.get(norm(p.name)), r = fin[i];
        return '<div class="card' + (r ? " home" : "") + '"><div class="hstack">' + swatch(p.name) + '<span class="nm">' + esc(p.name) + "</span></div>" +''',
     '''        const i = place.get(norm(p.name)), r = fin[i], fx = isFoul(race) && !r && !p.gave_up && !p.out ? foulBox(p) : null;
        return '<div data-p="' + esc(p.id) + '" class="card' + (r ? " home" : "") + (fx ? fx.cls : "") + '"><div class="hstack">' + swatch(p.name) +
          '<span class="nm">' + (fx ? fx.text(p.name, nameBar) : esc(p.name)) + "</span></div>" +''')
once('''             : '<div class="at">' + esc(p.out ? "not playing" : p.gave_up ? "gave up" : p.finished ? "finished" : p.article || "racing") + "</div>") + "</div>";
      }).join("") + "</div></div>" +''', '''             : '<div class="at">' + (fx ? fx.text(p.article || "racing", pageBar) : esc(p.out ? "not playing" : p.gave_up ? "gave up" : p.finished ? "finished" : p.article || "racing")) + "</div>") +
          (fx ? fx.has + fx.top : "") + "</div>";
      }).join("") + "</div></div>" +''')
# The clock used to be part of this markup, so the whole screen was drawn again
# every second, and every card on it with it.
once('''(race.time_limit ? "Time left" : "Time") + '</h3><div class="figs">' +
      clockText(race.time_limit ? Math.max(0, race.time_limit - secs) : secs) + "</div></div>" +''', '''(race.time_limit ? "Time left" : "Time") + '</h3><div class="figs" id="room-clock"></div></div>' +''')
once('''      '<div class="card" style="margin-top:auto">' + code + where + "</div></div>");
    return;''', '''      (isFoul(race) ? '<div class="card" id="room-news">' + (snap.plays || []).filter(p => p.line).slice(-6).reverse().map(p => "<div>" + esc(p.line) + "</div>").join("") + "</div>" : "") +
      '<div class="card" style="margin-top:auto">' + code + where + "</div></div>");
    setText($("room-clock"), clockText(race.time_limit ? Math.max(0, race.time_limit - secs) : secs));
    if (isFoul(race)) dressBoxes(host, racers);
    return;''')
once('''  found: [],               // what's found off''', '''  seen: new Set(),         // every page of a Foul play race, also those Back took out of the route
  backs: 0,                // how often going back has been paid for
  pulled: 0,               // the last time somebody else's card moved us
  floor: 0,                // how far back in the route Back may go
  found: [],               // what's found off''')
open(PATH, "w", encoding="utf-8", newline="\n").write(s)
print("done")
