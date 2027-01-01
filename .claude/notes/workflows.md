# Working on it

## Work in a worktree, not the main checkout

The three commands that make one are in CLAUDE.md, under "One feature, one
chat". Everything on this page runs from the worktree's folder
(`.claude/worktrees/<slug>`). The main checkout is for reading, and whatever
branch it is sitting on is somebody else's business: it is often a feature that
has already merged, and its local `main` is behind `origin/main` until someone
pulls it. That is why a branch is cut from `origin/main` and never from `HEAD`.

What a worktree does and doesn't bring with it:

- **It has every tracked file and no ignored one.** There is no
  `.claude/settings.local.json` until the recipe copies it in, and without that
  the `gh` hook (see "Filing issues and PRs") refuses to open an issue or PR. The
  game's own database is ignored too, which doesn't matter: the tests and the
  throwaway server below all use folders of their own.
- **A server started from it is its own copy.** Python reads `wikirace.py` once,
  when the server starts, so a server keeps serving the code it began with
  after the tree changes under it, while `ui.html` is read from disk on every
  request and does follow the tree. Together that makes "half old, half new".
  `test_points_ui.py` failed against such a server in issue #44 until it was
  restarted. After switching branches, pulling or merging in a worktree,
  restart anything you started from it.
- **The ports are not per worktree.** 8477–8479 belong to whichever chat
  started a server first, and what answers on 8477 may be another chat's copy
  running another chat's code. Before trusting a suite that wants a server on
  8477, check what is answering it; the suites that start their own server are
  not affected, because they take a port the OS picks.

When the PR has merged, from the main checkout (not from inside the worktree):

    git worktree remove .claude/worktrees/<slug>
    git branch -D feature/<slug>

`-D`, because `-d` compares the branch with whatever the main checkout has out
and calls a merged branch unmerged. Look at the PR first: `-D` doesn't check.

## Run a copy to test against

Never touch a server the user is playing on. Use ports 8477–8479 and a
throwaway data directory:

```bash
WIKIRACE_NO_BROWSER=1 python wikirace.py --host --port 8477 --room test --no-discovery --data-dir /tmp/wrtest
```

`--no-discovery` keeps it off the LAN, so it can't disturb a real game.

## Simulate races

The scripts in `.claude/tools/` play full races through the API, which is far
quicker than clicking through Wikipedia, and gives the replay and the maps
something real to draw:

- `drive.py [port]` — four players, one start, a straightforward race.
- `drive_classic.py [port]` — seven long routes from one start that keep
  colliding at the same hubs, one photo finish, one player who gives up
  part-way, and one who gives up without clicking anything (an empty path,
  which the replay has to draw).
- `drive_lost.py [port]` — a lost race; also checks the server hands out a
  different start per player and keeps it across asks.
- `drive_foul.py [port] [seconds between turns]` â€” three made-up players for Foul
  play who stay in the lobby, wander about when a race starts and throw cards at
  each other and at you, so that one person can try it.
- `drive_tangle.py [port]` — six players, six starts, a checkpoint, long
  detours and doubling back. The messiest picture for the maps.

The browser joins any race that's still active, so a session watching a replay
can find itself racing. Give up (`post('/give_up', …)`) to get out of it.

## Test suites

- `test_store.py` — history, SQLite, the JSON migration. Starts its own server.
- `test_names.py` — a name is a player; one name races once. Starts its own.
- `test_past_races.py` — the list behind the lobby and the Every race screen:
  the archive beyond the working set, winners by mode, the filters, and the race
  going on now. Starts its own, on a database it seeds.
- `test_points.py` — what makes a race harder and what each place pays, issues
  #13 and #34. Imports `wikirace.py` for the rules, then starts its own server
  to see the standings and both places a browser reads a race from agree.
- `test_cp_order.py` — checkpoint order rules. Needs a server on 8477 first.
- `test_reveal_tip.py` — the reveal popup, issue #18. Needs a server on 8477
  first, and Playwright (`pip install playwright && playwright install
  chromium`), because it is the one thing here that has to be watched in a
  real browser. It stubs Wikipedia, so it runs with no internet; set
  `WIKIRACE_CHROME` if Playwright's own Chromium is not where it expects.
- `test_points_ui.py` — Results and a race's page say what each player was
  paid and why, the rules Tip marks what made the race harder, and race setup
  marks it before the race starts. The same needs as `test_reveal_tip.py`.
- `test_race_name.py` — a race's name and the rules under it, issue #11. The
  same needs as `test_reveal_tip.py`. It reads the rules after each press or
  hover only once the fade is over: visibility is part of the transition, so
  reading it straight away catches the old state. After putting the rules away
  it also waits for the page to have rebuilt Results (`redrawn`) before it
  reads again, because the rebuild is what used to bring them back (issue #37).
- `test_side_panel.py` — the side panel's edge and its rules strip, issue #35:
  dragging, the arrow keys, double-click, the limits, what survives a reload,
  a window too small for the saved width, a phone, and the strip stopping at
  its cap; and, at the narrowest panel, issue #38: a Lost race's pills each on
  one line, and a pill that cannot be wraps in even lines with a one-line
  pill's corner. The same needs as `test_reveal_tip.py`.
- `test_giveup_button.py` — the Give up button is gone once a run is over,
  however it ended, issue #47. The page plays four races itself: it finishes
  one by clicking the target's link, gives up in another, runs out the clock
  (a 3-second limit; the clock starts at GO) in a third, and reloads after the
  finish. Posting to the API would skip the page's own handling of an ending,
  which is what is on trial. The same needs as `test_reveal_tip.py`.
- `test_topbar.py` — the race's top bar fits the window and the target in it is
  whole, issues #48 and #49: ten widths from a phone to a wide window, five
  routes from two short titles to six stops and the longest names, with and
  without a reveal vote on. It draws each route and measures it in one go, so a
  snapshot cannot redraw the bar in between. Set `WIKIRACE_SHOTS` to a folder to
  keep a picture of each. The same needs as `test_reveal_tip.py`.
- `test_splash.py` — the checkpoint and finish splashes, issue #59: what each
  says in a race the page plays itself, that a click goes through one and puts
  the other away, and that nothing is cut on four screens with the longest
  titles and a route of six checkpoints. Set `WIKIRACE_SHOTS` to a folder to keep
  pictures in every theme. The same needs as `test_reveal_tip.py`.
- `test_typeahead.py` — title suggestions in race setup only show the search
  you are waiting on, in each of the three boxes: nothing opens under a field
  you have left (issue #50), and an answer for a search you have moved on from
  is dropped, whether it is older than another, lands under an emptied box,
  after you picked a title or after Escape, or is a failure (issue #52). It
  needs Playwright but not a server on 8477: it starts its own, on a port the
  OS picks, and stubs Wikipedia.

- `test_phone.py` — a phone player is at no disadvantage: the dock, the target
  and every allowed button on the screen, text before the infobox, wide tables,
  find, holding a link, the phone's own Back, a finish the Wi-Fi dropped, waking
  up, sideways, and the server's half of it. Starts its own server and stubs
  Wikipedia, like `test_typeahead.py`.
- `test_no_target.py` — what Scavenger and Rabbit share, issues #62 and #63:
  ranking by `order`, a score of 0, forced rules, long routes, history messages
  filled by size, the clock across a slow page and a reload, and `huntList`.
  Starts its own server and stubs Wikipedia, like `test_typeahead.py`.
- `test_scavenger.py` — Scavenger, issue #62: what counts as found, when a
  finish is taken, the ranking, and a game set up, played, reloaded, finished,
  found under Every race and played again, on a desktop and a phone. Starts its
  own server and stubs Wikipedia, like `test_typeahead.py`. Set `WIKIRACE_SHOTS`
  to a folder to keep pictures.
- `test_rabbit.py` — Rabbit's rules, issue #63: catches, the two waits, getting
  home, both clocks, leaving, points, a second machine, and that neither a reply to
  a hunter nor anything the room screen is sent has the target in it. It turns the clock by hand and joins two games
  with a pretend network, so it takes a second. Only the replies need a server,
  and it starts its own.
- `test_rabbit_ui.py` — the same game in three browsers: setup, being the rabbit
  and hunting it, a catch, a reload, a phone, both endings, and every replay view
  for every turn. Starts its own server, with the waits shortened, and stubs
  Wikipedia. Set `WIKIRACE_SHOTS` to a folder to keep pictures.
- `test_foul.py` — Foul play's rules, issue #3: the deal, every card and every
  refusal, prices, traps, coins, Robin Hood, two machines and a lost packet, and
  what other players are told. Turns the clock by hand like `test_rabbit.py`, so
  it takes two seconds; the last part starts its own server.
- `test_foul_ui.py` — the same game in three browsers, a room screen and a
  phone: setup, every card on the page and on both lists, coins, reloads, the top
  bar at six widths, the results. Its server has one thing added, a `give` that
  deals the cards a check is about. Starts its own server and stubs Wikipedia.
  Set `WIKIRACE_SHOTS` to a folder to keep pictures.
- `test_display.py` — the room screen, issue #61: it seats nobody, what it is
  sent during a race, lobby to race to results without a touch, eight players
  and the longest titles at 1920 by 1080, a Rabbit game with its catches, a
  Scavenger game, its QR code read back by a real
  decoder, the vote that somebody has left, and arriving after the end. Starts
  its own server and stubs Wikipedia. Needs `pip install zxing-cpp pillow` on
  top of Playwright. Set `WIKIRACE_SHOTS` to a folder to keep pictures.
- `test_picture_grids.py` — a box of several pictures in an article keeps them
  inside it and in their rows, while racing, while watching and on a phone,
  issue #60. It lays out Wikipedia's markup with the styles from `ui.html`, so
  it needs Playwright and neither a server nor the internet.

The suites that need a server take its port as their argument (all but
`test_cp_order.py`, which wants 8477), so the full set runs side by side, five
at a time and a server each, in about a minute.

They print PASS/FAIL per check and exit non-zero on failure.

### On Windows

- `python` on the PATH here is an MSYS build (3.11) with **no pip**, and the
  `pip` on the PATH belongs to a different Python than it. The real interpreter
  is `py -3.13`, so say it every time: `py -3.13 wikirace.py ...`,
  `py -3.13 -m pip install playwright`, `py -3.13 -m playwright install
  chromium` (about 300 MB), `py -3.13 .claude/tools/test_side_panel.py`.
- `py -0p` says which Pythons there are. If 3.13 isn't one of them, any other
  will do, with Playwright in a virtual environment outside the repo.
- Animations are switched off in Windows on this machine, so a browser here
  asks for reduced motion and shows the still version of everything. Playwright's
  own browser doesn't, so film something there before deciding it doesn't move.
- A binary pipe in PowerShell corrupts it, so `git archive HEAD ... | tar -x`
  fails with "Unrecognized archive format". Write the tar file and unpack it:
  `git archive main wikirace.py ui.html -o before.tar; tar -xf before.tar`.
- The browser suites share the one server on 8477, and so does anything else
  you ran against it. `test_reveal_tip.py` failed once straight after a
  screenshot script that had left two seats named like its own, and passed on
  every run after a clean restart. When a UI suite fails for no reason you can
  see, restart the throwaway server on a fresh data folder before debugging.
- Those suites aim at 8477 unless given another port, whoever is playing there.
  Run against the owner's game once, they put two dozen made-up races in its
  history and replaced the one that was on. Start a server on a port of your own
  and pass it: `test_topbar.py 8611`. `test_cp_order.py` can't be told yet (#72).

The ones that start their own server find `wikirace.py` from where the script
sits, so they run from any checkout and any folder. Each run gets a fresh temp
folder, and every start gets a port the OS picks, so a copy you already have on
8477 or 8478 doesn't get in the way. The game takes the next port along when
the one it was asked for is taken, and that includes one still cooling off after
the server a test has just stopped (on Linux; Windows is more forgiving), so
the tests talk to the port the game printed on its `UI ready at` line, never
the one they asked for. `test_store.py` imports
`.claude/tools/fixtures/legacy_history.json`, a history file written by the
last version before SQLite. Keep it as it is: it only proves anything because
the old code wrote it.

## Editing `ui.html`

It's one file of several thousand lines, so line numbers are useless between
edits. Write a small Python patch script that asserts each anchor appears
exactly once, then apply it:

```python
def once(old, new, label):
    assert s.count(old) == 1, (label, s.count(old))
```

That catches a moved or duplicated anchor instead of silently patching the
wrong place. Keep the scripts; they double as a record of what changed.

There is no syntax check unless node is installed — a broken edit shows up as
`X is not defined` in the browser. After a risky edit, reload the page and call
something defined near it before trusting the change.

## Checking it in the browser

Prefer reading values out of the page over screenshots:

```js
({ mode: replay.mapType, players: replay.lanes.length, clock: $('rp-clock').textContent })
```

To get the browser's own player into a state without playing to it, drive the
API from the page with its `post()`, which carries the tab's sid, then reload.
A run that is already over, with a checkpoint on its trail:

```js
await post("/name", { name: "Tester" });
await post("/start_race", { target: "Pulsar", lang: "cs", kind: "classic",
  start: "Karel IV.", starts: ["Karel IV."], checkpoints: ["Praha", "Vltava"] });
await post("/progress", { article: "Praha", clicks: 1, path: ["Karel IV.", "Praha"], times: [0, 5], elapsed: 6 });
await post("/give_up", { elapsed: 8, clicks: 1, path: ["Karel IV.", "Praha"], times: [0, 5] });
```

Traps found the hard way:

- Computed styles lag for nodes the script just changed; reload rather than
  believing a screenshot taken right after a click.
- `requestAnimationFrame` stops while the pane is hidden, so a replay can sit
  at `t = 0` and look broken when it isn't. Step it by hand: `stepReplay(0.1)`.
- Synthetic `pointerover` doesn't trigger CSS `:hover`; use a real hover, or
  assert on the classes and styles your code sets.
- Anything that reacts to a *change* in a snapshot can't be tested with a
  sleep. Driving the API and then waiting a fixed second races the stream, and
  the test passes or fails on the machine's mood. Wait for the page to have
  seen the thing — `wait_for_function` on `S.snap.race.race_id`, or
  `wait_for_selector` on what should appear — and the same test goes green
  every run. `test_reveal_tip.py` was flaky three ways before it did this.
- Results and the Replay are rebuilt about once a second, so anything the page
  remembers as a class on an element is gone within a second. Keep it in a
  variable and draw it into the markup, as `raceRulesOpen` and `raceRulesShut`
  do. A test that reads a fixed time after an action then sees the page just
  before or just after a rebuild, depending on where that falls in the second,
  and passes or fails on the same code (this was #37). Make the page right,
  then wait for a rebuild (`redrawn` in `test_race_name.py` marks the element
  and waits for the mark to go) rather than for a guessed time.
- A check that passes can be passing by accident. `hover peeks` only ever
  passed when a rebuild had dropped the class that was meant to stop it. When a
  flaky test goes both ways, ask what each direction depends on before
  adding a wait.
- A bug that needs an answer to arrive *late*, or in the wrong order, is
  tested by holding the answers back, not by guessing how slow a connection is.
  `test_typeahead.py` routes Wikipedia through Playwright, leaves each search's
  route unfulfilled, does what a player would, and only then fulfils them in
  the order that goes wrong. Each answer carries the text it was for, so the
  test can say whose answer is on screen. To know the page has dealt with an
  answer, it wraps the page's own function in a counter
  (`window.suggestTitles = ...`; the page's script is a classic one, so its
  functions can be replaced from outside) and waits for the count to move.
  The one sleep is the pause before the answer is let go, and it errs long:
  too short lets a timer in the page close the list that the bug opened, and
  the unfixed page passes.

## Pictures for the README

The pictures in `README.md` are made, not captured by hand. `shoot_readme.py`
starts its own copy of the game on a throwaway folder, seeds a few evenings of
past races, fills the table with five made-up players and plays a sixth through a
whole race in Chromium, on the real Wikipedia, then writes `docs/img/`. It takes
about four minutes and needs the internet.

    py -3.13 .claude/tools/shoot_readme.py [--only a,b] [--keep]

`--only` keeps just those pictures (the race is still played, and the names are
the file names), and `--keep` leaves the game running at the end. Set
`WIKIRACE_SHELF` to a folder to keep Wikipedia's answers there, which makes a
second run quick and asks Wikipedia for next to nothing. It photographs the
`ui.html` of the worktree it is run from, so run it from one cut from the
`origin/main` that the README is about.

Things it had to be taught:

- It picks its own port, so another chat's server on 8477 to 8479 is not in its way.
- The host's own name would show in the play-by-play ("marec joined"), so the
  game is started with `--name`.
- Players nobody asks after leave in 45 seconds, so a thread asks for each of
  them every three seconds. Forget it and the lobby empties between pictures.
- Before #54, race setup's suggestion lists opened when a search came back, even
  for a field you had left, and then sat over the controls below (#50). The script
  still waits for the searches, focuses each field and leaves it again, which does
  no harm and is only needed on a checkout from before that fix.
- Starting a race once timed out waiting for it to appear and passed on the next
  run, so that wait is 45 seconds and prints what the page shows if it still
  fails. A flaky wait is worth that line.
- The browser player's clicks go through `navigate(title, true)`, which is what a
  click calls, so a route does not depend on a link being on this week's version
  of the article.
- Wikipedia answers 429, "wait a second", when an address has asked too often,
  and an address shared with others gets that at any time. The answer usually
  comes without the header a page needs to read it, so the page only sees a
  failed fetch. The script asks on the page's behalf, one request at a time, and
  waits as told; it has the articles in hand before the race's clock starts.
- The setup dialog puts the cursor in its first box 40ms after it opens. Typing
  sooner put the stop's name in the start's box.
- `no_spills` stops the run when an article has something running out of its box
  or a picture that has not arrived. Look at the article then, not at the check.
- The mouse is parked in the corner before every picture. Left where the last
  click was, it lit up a button nobody was pressing.
- From a cloud session the environment has to allow `en.wikipedia.org`,
  `upload.wikimedia.org` and `thumb.wikimedia.org`. Without `cs.wikipedia.org`
  the name picker uses its spare names, which look the same.
- Everyone but the browser player is posted with `/progress`, `/finish` and
  `/give_up`, and their times are set so the winner is the browser player and
  Ada, with the fewest clicks, is third, so Results shows the bonus on somebody
  who did not win.

## Making a release

A version is the end of a burst of commits: a pause of more than three hours on
`main` ends one, and it is the next `v0.n`. Tag the commit, `gh release create`
with notes like the last one's, and add a row to Versions in the README.

Only ever push the newest tag on its own. A pushed tag builds an image, and
`docker/metadata-action` calls any tag it builds `latest`, which is what the NAS
pulls, so an old commit tagged late would put an old game there. To tag old
commits, push more than three tags in one `git push`: GitHub starts no builds
for those. Creating the release first makes the tag too, one at a time, so push
the tags before the releases.

## Filing issues and PRs

Anything Claude opens is filed by the machine account `machmar-claude`, not by
the owner, so the history says who did what. It is a collaborator on the repo
with write access, and its login lives in its own gh config directory.

    $env:GH_CONFIG_DIR = "$env:USERPROFILE\.config\gh-claude"
    gh issue create ...

There is a `ghc` function in the user's PowerShell profile that does the same
thing in one word (`ghc issue create ...`), leaving plain `gh` as the owner's
own login. Assign work to `machmar-claude` too.

In a Claude session this is already the default: `.claude/settings.local.json`
sets `GH_CONFIG_DIR` for the session, so every `gh` call is the machine account
without anyone remembering. `.claude/settings.json` adds a hook that refuses
`gh issue create`, `gh pr create` and the other commands that stamp a name,
unless the machine account is what is being used - a backstop for a machine
where the env var is missing.

The same hook refuses `gh issue create` with no `--label` (or `-l`) on it, so
every issue Claude files has at least one label. `gh label list` shows what
there is: bug, enhancement, documentation, accessibility and question are the
ones in use. The hook only looks at `gh` where a command starts, so a note or a
commit message that merely mentions the command goes through.

To act as the owner on purpose - creating a repository under their account,
inviting a collaborator - clear it for that one command:

    $old = $env:GH_CONFIG_DIR; Remove-Item Env:GH_CONFIG_DIR
    gh repo create machmar/thing --private
    $env:GH_CONFIG_DIR = $old

The settings files are only read when a session starts, so a change to either
takes effect in the next chat, not the one that made it.

Commits keep the owner as committer but carry Claude as co-author, which is
what the trailer in the commit message is for.

## Committing

Only when asked. PowerShell here-strings mangle a message containing double
quotes, so write the message to a file and `git commit -F`. Pushing to `main`
starts the image build; `gh run watch` follows it.

## Comparing before and after

The browser pane is shared with the owner, so a change to how something looks
is best shown as two live copies side by side rather than described:

- Run the working tree on 8477, and the last commit on 8478 from an export:
  `git archive HEAD wikirace.py ui.html | tar -x -C <dir>`. The server reads
  `ui.html` from disk on every request, so re-exporting refreshes "before"
  and saving the working file refreshes "after", with no restart.
- Give both copies the same data: run the same drive script against each, and
  keep the fake players alive with a loop that polls `/api/state` for their
  sids every few seconds. Without it they time out and "leave", and the two
  lobbies stop matching.
- Open each in its own tab, set `document.title` to BEFORE and AFTER, and set
  the same fixed viewport on both.

Traps:

- A tab that has been reloaded and one that has not can show different state
  for the same race. Reload both before believing a difference. (The goal bar
  used to be the example, issue #19; a reload now draws it from the restored
  trail.)
- Messages the game re-hides on every update (the name-clash and guest notes)
  can be pinned visible for a comparison with a temporary style in the page -
  never in the source.
- A screenshot taken straight after a theme switch or a toast catches it
  half-faded. Read the computed style instead, or wait.
- When the pane is hidden, screenshots fail; read values out of the page.
- A patch script that stops on an anchor writes nothing. Check `git status`
  before trusting anything a chained command printed after it.
