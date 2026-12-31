# WikiRace

A LAN party game: everyone races through Wikipedia from one article to another.
Two files do all the work, and there is no build step.

- `wikirace.py` — the server. Python standard library only: HTTP, SSE, a UDP
  gossip protocol between copies of the game, and SQLite for history.
- `ui.html` — the whole browser app in one file. No framework, no bundler; open
  it and it runs.

`foul-fonts.css` beside them is only fonts, for one card of Foul play, made by
`.claude/tools/make_foul_fonts.py`.

Push to `main` and GitHub Actions builds the ghcr.io image the NAS runs.

Notes for working on it live in `.claude/notes/`:

- [architecture.md](.claude/notes/architecture.md) — how the game is put
  together and where to find each part.
- [workflows.md](.claude/notes/workflows.md) — running it locally, simulating
  races, the test suites, and the traps.
- [decisions.md](.claude/notes/decisions.md) — why the game works the way it
  does, and what was tried and dropped. Read it before proposing a rework.

`.claude/tools/` holds the scripts that drive fake races and the test suites.

## Design

**Read [docs/DesignLanguage.md](docs/DesignLanguage.md) before writing any CSS
or any words a player will see.** It is short, and it is binding: every value
in it was measured off this game rather than imposed on it, so following it is
mostly a matter of not inventing a new number.
[docs/design-language.html](docs/design-language.html) is the same thing as a
page you can open, with every piece rendered live.

The short version, which is not a substitute for reading it:

- **Never write a bare `px`.** The scales are `--t-*` type, `--s-*` space,
  `--r-*` radius, `--m-*`/`--e-*` motion, `--el-*` elevation, all in `:root`
  beside the colour tokens. A literal is a bug unless it is a border width or
  genuinely one-off, and then it gets a comment saying why.
- Space is a **3-based** rhythm: 3, 6, 9, 12, 15, 20, 26, 40, 60. Not a 4px
  grid — that was measured and it fits this game worst of everything tried.
- Type is four text sizes and four display sizes. No half-pixels.
- **Every surface is one of seven pieces** — Pill, Control, Row, Note, Tip,
  Card, Panel. A new piece of UI is one of the seven, or you have found an
  eighth, and an eighth goes in the standard before it goes in `ui.html`.
- New components take a **base class plus the feature namespace**:
  `class="card lobby-card"`. The base class carries the shape; the namespaced
  one carries only what is particular to that area. The lobby is built this
  way and is the example to copy.
- A **Control** is the plain `button`, `input` or `select` — no class, and its
  text inherits. A **Row inside a Card** is `.row.in-card`: a hairline, not a
  box. `.hstack` is a layout helper, not a piece.
- Shadows and backdrops are built from `--shadow` and `--scrim`, never a
  literal `rgba` — a literal is the dark theme's colour, and on the light
  themes it goes muddy or turns the screen near-black.

Five things the standard deliberately does **not** cover, so don't "fix" them
to match: the Wikipedia article itself, which keeps Wikipedia's own colours and
type because the reading is meant to look like the real thing; the route maps
and timeline, which are data drawings whose spacing is computed for legibility
of the race, not for visual rhythm; illustrations, such as the miniature setup
screens behind the mode picker's cards, which are drawn at picture scale; what
the cards of Foul play do to a page or a player's box; and the countdown before a race, which is loud on purpose. The interface around any of them, and any message shown
with them, does follow the standard.

## House style

- Comments say **why**, not what. Full sentences, no shouting, no decoration.
- Anything a player can see gets plain English: "everyone starts somewhere
  different", not "lost mode enabled".
- Rules travel with the race, so every player plays the same game; the server
  enforces them, and the browser only repeats the check for a faster message.
- **A new game mode has to think about the room screen** (`/display`, the TV
  everyone in the room can see). Ask what the mode could show there that the
  others can't, so the wall is part of the game rather than a scoreboard beside
  it: Rabbit's chase, say, could be a good deal livelier than eight cards. And
  ask what it must keep off: a new field stays off the wall until it is added to
  `DISPLAY_RACE`, `DISPLAY_RESULT` or `DISPLAY_PLAYER` in `wikirace.py`, and a
  target only one player may know has to be taken out by hand.
- `ui.html` is one long file: edit it with anchored patch scripts that assert
  the anchor appears exactly once, rather than by line number.
- Don't commit unless asked.

## One feature, one chat

Work on a feature lives on its own branch (`feature/<slug>`) and merges into
`main` through a pull request, because pushing to `main` builds the image the
NAS runs — an unfinished feature on `main` is an unfinished feature in the
game.

Start a chat by reading the issue it belongs to, and this file.

Chats run side by side, and the main checkout has one working tree between
them: a branch switch in one chat moves the branch for every other, and a
half-done edit in one turns up in the rest (issue #44). So a feature chat works
in a worktree of its own, cut from `origin/main`, and the main checkout is for
reading:

    git fetch origin
    git worktree add --no-track .claude/worktrees/<slug> -b feature/<slug> origin/main
    cp .claude/settings.local.json .claude/worktrees/<slug>/.claude/

Never `git switch` or edit in the main checkout, and never cut a branch from
wherever it happens to be standing. The `cp` is not optional: the file is
gitignored, so a new worktree lacks it, and without it the `gh` hook refuses to
open an issue or PR as `machmar-claude`. When the PR has merged, remove the
worktree from the main checkout. [workflows.md](.claude/notes/workflows.md)
has the rest.

End a chat by:

1. leaving the worktree clean, on its branch, with a PR open;
2. writing down anything durable you learnt in `.claude/notes/`, and anything
   you decided (and rejected) in `decisions.md`;
3. filing anything you noticed but didn't do as its own issue, rather than
   leaving it in the chat.

Anything discovered mid-feature that isn't part of it is a new issue, not more
scope.
