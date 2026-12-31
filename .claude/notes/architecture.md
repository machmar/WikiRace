# How the game is put together

Line numbers move; the anchors below are search strings that don't.

## The server, `wikirace.py`

One `State` guarded by a single `RLock`; every mutation calls `bump()` so the
HTTP layer can tell browsers something changed (SSE). Copies of the game find
each other over UDP and gossip races and player positions, so any peer can
carry on if another drops.

| Thing | Anchor |
|---|---|
| Race record, every rule that travels with it | `def act_start_race` |
| Where a player begins (lost mode hands out one each) | `def act_start_page`, `def lost_start` |
| Progress reports from the browser | `def act_progress` |
| Finishing and giving up, and every rule check | `def _record_result` |
| Checkpoints: which are missed, and which are out of place | `def missing_checkpoints`, `def checkpoints_out_of_order`, `def checkpoint_slots` |
| One name races once | `def name_in_race` |
| Snapshot the browser polls/streams | `"my_run": me.run` |
| Peer gossip merge | `def _merge_race` |
| History in SQLite, and the old JSON import | `class Store` |
| Past races for the lobby and the Every race screen | `def past_races`, `def race_summary`, `"/api/races"` |
| Points: what made a race harder, and what each finisher was paid | `def race_difficulty`, `def race_scoring` |
| A race's rules read from a request, shared by starting one and pricing a draft | `def rules_from`, `def act_score_rules` |
| Games against the clock, with no target | `NO_TARGET`, `def no_target`, `def scored` |
| Foul play: every card, price and coin, and who sees what | `FOUL_CARDS = {`, `class Foul`, `def foul_step`, `def act_foul` |
| Rabbit: who runs, who was caught, when it's over | `def rabbit_tick`, `def end_turn`, `def rabbit_step`, `def rabbit_scores` |
| What of a race a browser may see | `def without_secrets` |
| Standings, rebuilt from the races every time | `def leaderboard` |

A race is a dict, and its rules are part of it: `start`, `target`, `lost`,
`starts`, `kind`, `checkpoints`, `checkpoint_slots`, `mode` (time/clicks),
`toc`, `time_limit`, `ban_hubs`, `allow_back`, `allow_find`, `allow_peek`,
`allow_tables`, `show_positions`, `handicaps`, `peek`. Older races may lack
newer fields, so read them through the helpers rather than directly.

Players are identified by **name**, not by device: the same name on a phone and
a laptop is one player, and results, standings and handicaps are keyed by the
normalised name. Guests are excluded from standings.

A race's points are worked out from the race, never stored with it:
`with_scoring` hands the browser a copy with a `scoring` field (what made it
harder, the multiplier, and each finisher's place points, how many players they
beat, bonus and total) on the snapshot's race and on `/api/race`. The standings
add up the same totals, so the sum a player is shown on Results is the sum in
the standings. The browser draws `scoring` and never works it out itself.

## The browser, `ui.html`

Roughly in order down the file:

| Area | Anchor |
|---|---|
| Theme and design tokens, then every component's CSS | `:root {`, `body[data-theme="light"]` |
| The seven pieces' base classes (see `docs/DesignLanguage.md`) | `---------- the seven pieces` |
| Wikipedia access (all calls go browser → Wikipedia) | `async function wiki(`, `const POOL = [` |
| Racing: navigating, clicks, checkpoints, winning | `async function navigate(`, `async function win(` |
| What counts as a link, and who is one click away | `function linkIsPlayable`, `async function isOneAway`, `async function linkIsOnScreen` |
| Game modes and the setup dialog | `const MODES = [`, `function openModePicker`, `function openConfigurator` |
| A race's name, and the rules it was played under | `function raceRules`, `const raceTitle`, `function raceNameHTML` |
| Settings menu, presets, the fold | `const PRESETS = [`, `const syncSettings` |
| Side panel: its resizable edge, and the rules strip under Racers | `(function sideResize()`, `#side-grip`, `function renderRules` |
| What setup's rules add to the points | `async function markSetupPoints` |
| Checkpoints: the list, pinning, shuffle | `function renderCheckpointChips`, `function shuffleCheckpoints` |
| Replay: one clock for every view | `const replay = {`, `function drawReplayView`, `function stepReplay` |
| Timeline view (hover highlight, lanes) | `function timelineStage`, `function drawTimeline` |
| Route maps (four layouts, pan/zoom, lights) | `const RouteMap = (() =>` |
| Player colours, light-theme twins | `function colorFor`, `const LIGHT_INK` |
| Splashes for checkpoints and the finish | `function celebrateCheckpoint` |
| Name picker and the name generator | `function openNamePicker`, `const NameGen` |
| Past races: lobby list, Every race screen, a race's page | `const past = {`, `function openRaceList`, `function openRacePage` |
| The same game again: Play this again | `function rulesOf`, `function playAgain` |

### Game modes

`Classic`, `Advanced`, `Lost`, `Scavenger`, `Rabbit` and `Foul play` (`const MODES`). The mode decides what the
setup screen asks for, not just its defaults:

- Classic: start and target, fastest time, no stops on the way.
- Advanced: everything — who wins, checkpoints and their order.
- Lost: target only; everyone wakes up on a different random page. The browser
  that sets the race up rolls a dozen well-linked pages (`lostStarts`) and the
  server hands each player one of their own, kept on their run so a reload
  lands back on it.
- Scavenger: start, time limit and a list (`race.list`); most of it found wins.
  Setup rolls twice the list it shows, so a swap never has to ask Wikipedia.
  The limit is `cfg.hunt_limit`, apart from the other games' `time_limit`.

The **Game settings** menu (opponents, back, find, reveal vote, hub ban, the
tables of links at the foot of an article, handicap, contents, time limit) is
the same in every mode, folded behind a button with Easy/Normal/Hard presets.
The race carries its `kind`, and races from before modes existed work theirs
out from their rules (`raceKind`).

A race is named by its mode and its route wherever it is shown afterwards
(`raceTitle`): `Classic · Chess → Neutron star`, or `Lost · → Pulsar`. On
Results and Replay the mode is a chip that opens the rules (`raceNameHTML`).
Those rules and the strip beside the racers both come from `raceRules`, so a
new rule is added there once and shows up in both.

### The side panel

`#side` is the second column of the `#app` grid, and its width is the variable
`--side-w` on `#app`, which `sideResize` sets and the stylesheet clamps
(`clamp(220px, var(--side-w), 50vw)`). `#side-grip` is its edge and shares its
grid cell, so **both are placed by hand** (`grid-column: 2; grid-row: 2`): left
to auto-placement, whichever came second would be pushed down a row. Under 760px
the panel is a drawer, the column is gone and the grip is `display: none`.

The width is kept in `localStorage` as `wr_side`, and is only written when it
is moved by a person: loading a width that the window is too small for neither
rewrites it nor loses it. The rules strip, `#rules`, is `renderRules`' pills in
a box that stops at about four rows and scrolls.

### On a phone

One block at the end of the stylesheet, under the same media query as `PHONE` in
the script. Nothing is drawn twice: `#dock` is the top bar's own row of buttons,
taken out of it and fixed to the bottom, and `placeForScreen` moves the one theme
switch into the drawer and back. `--dock-h` and `--dock-w` are what the dock
takes off the page, and sideways it is the second one.

| Thing | Anchor |
|---|---|
| Which screen is up, for the stylesheet | `document.body.dataset.stage` |
| Contents and the drawer | `function slide(` |
| Find on page: index, matches, arrows | `const find = {` |
| Text before the infobox | `function textFirst` |
| Holding a link names its page | `const held = {` |
| The phone's own Back | `function holdBack` |
| Reports that must arrive | `async function postSurely` |
| Coming back from a locked screen | `function wake()` |

The server's part: `ui_page` compresses the page once per edit and answers 304 to
a browser that has it; `State.away` keeps the player behind a browser that went
quiet, run and all; and `for_another_race` refuses a report that names a race
that is over.

### Games without a target

Scavenger and Rabbit are played against the clock from a shared start, so the
race's `target` is empty and nothing may treat that as a page. Both sides ask
one question, `no_target(race)` in Python and `noTarget(race)` in the browser.
A result in one carries a `score` (a number to show) and an `order` (a list to
rank by, smallest first). A score of 0 is neither paid nor a win. `rules_from`
forces what the mode needs, so setup's price and the race's agree, and the
server refuses every finish until the mode says when one is due. A mode says
what decides it with `wins` in `MODES`. `huntList` finds the articles for a
mode that hands out a list.

The clock is `elapsed()`, and it stands still while a page loads. The browser
posts it to `/api/clock` every five seconds, so a reload can't hand back the
time spent on a page; the stored value only ever goes up. The browser ends a
race when the time limit is up, except a Rabbit game, whose clock is kept by
whoever started it.

### Scavenger

`hunted(race)` in the browser is the list, and empty in any other game, so it is
also the question "is this Scavenger?". The browser keeps `S.found`
(`{ title, t }`) and sends all of it with every report and with the finish.
`found_on_list` on the server keeps what is on the list, once each, and adds to
what it had. Everyone else is sent only the count, `found_n`. `outOfTime` posts
`/finish`, and the server takes a finish when everything is found or the time is
within a second of the limit. `renderHunt` draws the list; the one `#hunt`
element is the top of the side panel on a desktop, and `placeForScreen` moves it
beside Contents on a phone, where it is the same kind of sheet.

### Foul play

An ordinary race, start to target, with `state.foul` beside it: a `Foul`, which
is who holds what, what is on whom, traps, coins, bounties and Robin Hood. It is
apart from the race record because most of it is secret. What everyone may know
is in the race: `plays` (everything played, in order, numbered), `stop`, and
`was`, the target before a New target. The numbers are the `FOUL_` constants.

**One machine decides**, the one that started the race (`race.host`), as in
Rabbit. `foul_step` runs on every report and every tick: `Foul.tick` looks at
where everyone is and settles what that decides, and `pack` sends the lot
(message `foul`). A player on another machine asks through their own server:
`act_foul` puts the ask on their run, `send_state` repeats it until the answer
is in `answers`, and the request waits for that. So a lost packet costs nothing
either way.

- **A click onwards is `clicks` going up.** Going back and being pulled don't do
  that, which is the whole difference between them.
- **`disguise`** is a player as the others see them: with `hits`, without
  what they hide, on their fake page while they bluff. `everyone` uses it, so
  the racers list, the room screen, "is on this page too" and the watching
  screens all agree. `view` is a player's own hand, with why each rival can't be
  hit and the price of the whole table worked out for the page.
- **Pages visited** are `run.seen`, apart from the route, because Back takes
  pages out of the route. Steps that were a pull are `run.jumps`.

In the browser everything is in one block (`const isFoul`), and `renderFoul`
draws what is on you from every snapshot, keyed by each card's id. Effects on
the article are classes on `#article-wrap` (`fx-…`) or layers over it in
`#article-box`; `countWords` puts every word in a span the first time a page
needs it. The page shakes a card off the moment you click on (`foul.shed`)
rather than waiting to be told. Coins on a page come from `pageSeed`, a hash of
the race and the title, so every screen finds the same ones.

`foulBox` draws a player's box for both lists, and `dressBoxes` adds what markup
can't say: how far a tomato has melted, where a light is, that a card has just
landed. `flights` sends cards from box to box; a card isn't drawn on whoever it
hits until it has got there (`foul.held`), and the lists hold still while a box
is being dragged about (`foul.frozen`).

### Rabbit

The machine that started the race decides everything (`race["host"]`, its
`process_id`). `rabbit_tick` looks at where everybody is, on every report and
every tick, and the order it asks in is the rule: a catch beats getting home,
and both beat the clock. `RABBIT_STATE` names what changes as a game goes on.
`rv` counts the changes, the host sends the whole of it with every tick
(message `rabbit`), and the higher `rv` wins, except that `over` never goes
back. Clocks differ between machines, so the message says how long the turn has
run and each keeps its own start for it. When the game is over each machine
files results for the players it hosts (`file_rabbit_results`).

The target is a secret. **Every race sent to a browser goes through
`without_secrets`** (or `with_scoring`, which calls it), told whose browser it
is. A new way of sending a race must do the same.

A turn's target is one of three the host offers, because only a browser can tell
whether a page links to it: `pickGoal` asks, and sends its choice as `goal` with
the next report.

In the browser `renderRabbit` does the lot, on every snapshot. `elapsed()` is
the host's clock in this game, the same for everyone, and the route only ever
grows: Back steps through `S.trail` instead. Without either, a catch would not
line up in the replay. `cutTurn` hands the replay one turn as a race of its own,
which every view can already draw.

### Checkpoints

The list is the order. A pinned stop must be made at its place in the list
(`checkpoint_slots[i] === i + 1`), and unpinned stops can be made whenever, so
"any order", "this one last" and "a fixed route" are the same rule with
different pins. Moving a row moves its pin with it.

### Replay

One clock — `replay.t`, in race seconds — drives every view: Timeline, Aligned,
Metro, Spring, Collapsed. It plays itself once when the tab comes into view, on
the race clock (a light waits on a page as long as that player read it, then
hops), and the whole race takes `REPLAY_SECONDS`. Stopping shows everything.
The player boxes under the view are also how you pick whose route to follow.
A player who gave up without ever reporting a page has an empty `path`, so their
lane has no steps at all: every view has to cope with that, and the box says
"at the start" rather than naming a page.

The maps don't assume one start page: `m.startKeys` is a set, so lost races
fan out from several. Colours come from `raceColors` so the timeline, the maps
and the boxes agree, and `ink()` swaps in darker twins on the light themes.

### The room screen

`/display` is `ui.html` again: `DISPLAY` is true, `startRoom` hides `#app` and
shows `#room`, and `startLive` listens to `/api/display` instead of
`/api/stream`. Nothing on that path may call `/api/state`, `/api/stream` or any
POST, because each of them seats whoever asks.

| Thing | Anchor |
|---|---|
| What the wall is sent, and what may be in it | `def display_snapshot`, `DISPLAY_RACE` |
| When the routes may be shown | `def race_over` |
| How long somebody quiet still counts as racing | `def alive`, `QUIET_RACER`, `QUIET_PHONE` |
| Saying somebody has left | `def act_vote_out`, `.ask-out` |
| Arriving after the end | `"late": True` in `def player` |
| The three screens | `function renderRoom` |
| A Rabbit game on it, and a catch as it happens | `function roomChase`, `function announceTurn` |
| The QR code | `function qr` |

`display_snapshot` picks its fields out of `with_scoring(race)`, which is the race
as nobody in particular may see it, and never out of the race itself: that is
what keeps a rabbit's target off the wall. A Rabbit game is over when it says so
(`race["over"]`), and `race_over` asks nothing else, because somebody who opened
the page too late to join has no run and would hold the results back for good.

The splashes live in `#app`, which the wall hides, so `startRoom` moves
`#fanfare` out of it and `fitRoom` magnifies it with the rest.

The replay on it is the hub's own `#replay-pane`, moved in once at the start.
Its view is remembered apart from the player's (`REPLAY_KEY`), since the two are
often tabs of one browser.

### Past races

Every race anyone has a result in is reachable from the lobby (issue #12).
The lobby shows the newest eight; "Show older races" opens the **Every race**
screen, grouped by evening and filtered by game, player and a page that was a
start, target or stop. A race opens on **a page of its own**.

Both are stages beside lobby, race and hub (`racelist`, `racepage`), and both
have an address: `#races?kind=…&player=…&find=…` and `#race=<id>`. A link
opened from cold waits for the first snapshot (`past.pending`,
`routePending`): if a race is on and you're in it, the race wins and the link
is dropped. Leaving either screen for any other stage clears the address.

The list comes from `/api/races`, which reads the whole archive plus the
working set (the working set wins for a race in both) and sends a summary per
race - the finishing order as names, never paths. The full record is the
existing `/api/race?id=` when one is opened.

A race's page draws nothing of its own for results and replay: it **moves
the hub's `#results-pane` and `#replay-pane` into itself** and renders them
with a snapshot whose `race` is the old one, and `setStage` moves them home
(`restorePanes`). Both are built around fixed ids, so a second copy would
fight the first. The steps table under them is the page's own
(`drawSteps`).

`rulesOf(race)` is the one place that turns a race back into setup's rules.
"Play this again", on a race's page, opens race setup filled in with them. A
lost race keeps only its target. The lobby has no rematch of its own: the way
back to a finished race is its row in Earlier races.
