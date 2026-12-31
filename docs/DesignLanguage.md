# The design language

What every part of WikiRace is meant to look like, be called, and say, so that
a new feature is a lookup rather than a judgement call and the game looks like
one thing.

This is derived from the game as it stands, not imposed on it. Each rule below
is the value that already dominated the file, so most of what is written here
you have already been doing — it just had no name. Where a rule moves away from
current practice it says so and says why.

The rules about *how the game works* — that rules travel with the race, that
the server enforces and the browser echoes, that a name is the player — live in
[.claude/notes/decisions.md](../.claude/notes/decisions.md) and are not
repeated here.

## How this gets applied

New work is built on the tokens from the start — that part is not negotiable,
and it is why the token layer landed before anything else.

The game itself was brought over **one screen at a time, deliberately**, each
screen its own commit and its own before-and-after. An earlier
draft of this file said the retrofit would happen by attrition, each feature
snapping whatever it happened to touch. That was wrong, and the reason is worth
keeping: a half-converted interface has *more* inconsistency than an
unconverted one, because now there are two systems running at once and "which
is right, the old panel or the new one?" becomes a live question on every
screen. Attrition ends in a mixed game indefinitely; a campaign ends in a
coherent one.

That is done. The pieces every screen shares went first, then the screens as
the file divides them: lobby, mode picker, race setup, name picker, racing
chrome, side panel, peek sheet and vote card, hub results and My run,
Watching, and the replay's chrome. The patch script for each is kept in
`.claude/tools/` as the record of what moved, and `decisions.md` has what the
work settled along the way. Anything built from here is built on the standard
from the start.

Two consequences worth being explicit about:

- A literal `px` value in new CSS is a bug unless it is a border width or
  something genuinely one-off, in which case say why in a comment.
- When you edit a component, snap the whole component, not the one line you
  came for. Half-snapped components are worse than unsnapped ones.

## Colour

Unchanged. `:root` already carries a two-tier set — base colours
(`--bg`, `--fg`, `--accent`, `--good`, `--warn`, `--bad`, `--gold`) and the
tinted surfaces built from them (`--good-bg` / `--good-line` / `--good-fg` and
their siblings) — and the light and Wikipedia themes swap values rather than
hunting hex codes. Everything below is an attempt to give type, space, radius
and motion the same treatment.

Standing rules that the file used to half-follow:

- Shadows use `var(--shadow)`, never a literal `rgba`. Three places hard-code
  `rgba(0, 0, 0, .5)` today and go muddy on the light themes.
- **Every backdrop behind a Panel is `var(--scrim)`**, whatever the Panel is.
  The one behind the race setup used to hard-code the dark theme's colour at
  93%, so on the light theme it turned the whole screen near-black while the
  name picker and peek sheet used a soft grey — three dimmings for one idea.
  A blur on top is fine; a different colour is not.
- Player colours come from `raceColors` and nowhere else, with `ink()` swapping
  in the `LIGHT_INK` twins on light themes, so the timeline, the maps and the
  boxes always agree on who is who.

## Type

Four text sizes and a display tier. Twenty-seven distinct sizes were measured
across 140 declarations; forty-eight of those sat on half-pixels — 9.5, 10.5,
11.5, 12.5, 13.5, 14.5, 15.5 — scattered across unrelated components. They were
not a dense-data tier, they were the same size written on different days, and
collapsing them is most of what this scale does.

| Token | Size | What it is for |
|---|---|---|
| `--t-xs` | 11px | fine print: legends, pips, meta, captions |
| `--t-sm` | 13px | the workhorse: body, rows, pills, notes — Controls inherit instead |
| `--t-md` | 15px | emphasis: card headings, lead-ins |
| `--t-lg` | 17px | section headings |
| `--t-xl` | 22px | display |
| `--t-2xl` | 30px | display |
| `--t-3xl` | 46px | the page named in a splash |
| `--t-4xl` | 130px | the countdown |

Two-thirds of declarations move, by an average of 0.56px. Nine declarations in
the whole file move 1.5px or more.

Weights are **400** for body, **600** for emphasis, **700** for headings. The
500, 650 and 800 in use today account for six declarations between them.

## Space

A 3-based rhythm. This is the part most likely to surprise someone arriving
with habits: **a 4px grid is the worst-fitting scale of everything measured**,
because it moves `6px` forty times and `10px` twenty-four times. The game has
always had a 3-based rhythm; it just never said so.

| Token | Size | Where it lands |
|---|---|---|
| `--s-1` | 3px | hairline gaps, pill padding |
| `--s-2` | 6px | tight: icon gaps, chip innards |
| `--s-3` | 9px | default: row gaps, small box padding |
| `--s-4` | 12px | comfortable: control padding, list gaps |
| `--s-5` | 15px | generous: card innards |
| `--s-6` | 20px | panel padding |
| `--s-7` | 26px | dialog padding |
| `--s-8` | 40px | section separation |
| `--s-9` | 60px | page rhythm |

Sibling groups are laid out with flex or grid and `gap`, not with per-element
margins that collapse or double.

## Radius

Four roles. Thirteen values were in use to express them, and `--radius: 10px` —
the only radius token that existed — was used three times and was already
overloaded across two of the four.

| Token | Size | Role |
|---|---|---|
| `--r-pill` | 999px | a standalone token you read |
| `--r-box` | 8px | controls and small boxes |
| `--r-card` | 12px | a grouped thing among its siblings |
| `--r-panel` | 16px | the container the rest sits inside |

`--r-panel` moves panels from 10px to 16px. Today a panel is rounded *less*
than the cards inside it, which reads backwards — the container should be the
softer shape.

## Motion

Three durations and two easings.

| Token | Value | For |
|---|---|---|
| `--m-fast` | .12s | state flicks: hover, press, toggle |
| `--m-base` | .2s | the default: folds, fades, slides |
| `--m-slow` | .6s | celebratory: splashes, fanfare |
| `--e-out` | ease | everything |
| `--e-spring` | cubic-bezier(.4, 1.3, .5, 1) | arrivals only |

`--e-spring` is for something that **travels and lands**: the theme switch's
knob reaching its slot, someone arriving on your page, a checkpoint, the
finish. It is never for a hover, and never for a dialog simply appearing — a
fade with a lift says that. An earlier draft said the spring was for arrivals
only, but the one place the game already used it was the theme knob, which is
exactly the movement it suits.

Everything obeys `prefers-reduced-motion`.

## Elevation

Three levels, and a shadow is what says "this is floating above the page", so
it is spent only on things that are.

| Token | Value | For |
|---|---|---|
| `--el-ring` | `inset 0 0 0 2px <colour>` | selection and focus |
| `--el-lift` | `0 8px 26px var(--shadow)` | toasts, tooltips, popovers |
| `--el-float` | `0 20px 60px var(--shadow)` | dialogs, sheets |

## The seven pieces

Every surface in the game is one of these. **A new piece of UI is one of the
seven, or you have found an eighth — and an eighth goes in this file before it
goes in `ui.html`.**

| Piece | In the markup | What it is | Radius | Padding |
|---|---|---|---|---|
| **Pill** | `.pill` | a standalone token you read, not a surface things sit on | `--r-pill` | `--s-1 --s-4` |
| **Control** | `button`, `input`, `select` | something you operate | `--r-box` | `--s-2 --s-4` |
| **Row** | `.row`, or `.row.in-card` | one repeated line in a list | `--r-box` | `--s-3 --s-4` |
| **Note** | `.note` + `.good` `.warn` `.bad` `.info` | a tinted message saying how things stand | `--r-box` | `--s-3 --s-4` |
| **Tip** | `.tip` | something floating that points at what is under it | `--r-box` | `--s-1 --s-3`, `--el-lift` |
| **Card** | `.card` | a grouped thing among its siblings | `--r-card` | `--s-5`, or `--s-6` roomy |
| **Panel** | `.panel` | the container the rest sits inside | `--r-panel` | `--s-7` |

A **Control** is the element itself — a plain `button`, text field or `select`
is already one, with no class. Its text takes the size of wherever it sits:
fifteen pixels on an open screen, less in the side panel. An earlier draft of
this file gave Controls a fixed `--t-sm`, but the game has always let buttons
inherit, and forcing one size on every button would have been a restyle rather
than a snap. `.primary`, `.ghost`, `.danger` and `.big` are its variants.

A **Card you can press** — a game mode, a choice among a few big options — is
a `button` that keeps the Card's shape: `--r-card`, sitting among its siblings.
It behaves like a Control, with a hover and a focus, but it reads as a Card
because it is one of a group. It is not an eighth piece.

**A Tip you can press** is the same move one piece down: a `button` that
keeps the Tip's shape and its caret, so that the sentence telling you
something is happening is also the way to deal with it. The game has exactly
one, the reveal popup, and because it carries a sentence rather than a label
it takes the **Note's** padding and tint; everything else about it is a Tip.
A Tip with nothing to act on stays unpressable, which is still the default.

**A Pill you can press** is the same move again: a `button` that keeps the
Pill's shape, because what you press is the fact the Pill names and pressing
it tells you more about that fact. The first is the mode at the front of
a race's name on Results and Replay (`.pill.race-kind`): pressing it opens a
Tip with the rules the race was played under, and hovering it peeks. It is
set at `--t-sm` weight 600, a hair tighter on the caret side, and it takes the
Control's hover. The other place is Scavenger's setup, where pressing an article
on the list swaps it for another (`.pill.hunt-swap`). A Pill that only reports
something stays a `span`, which is still the default.

**A Pill that will not fit on a line** breaks its words evenly and keeps the
corner a one-line Pill has, so it turns into a rounded box with the same curve
as the capsules beside it. A fully round Pill with two lines in it is a stretched
capsule whose ends cut into the words, and left to itself it breaks greedily,
often leaving one word on the second line. The corner is half a line, the padding and
the border, `calc(.5lh + var(--s-1) + 1px)`, so a Pill that changes its vertical
padding sets its own radius, as the one in the company strip does. A word with
no break in it is broken rather than left to push its row sideways. Better than
any of that is fewer words: a Pill does not repeat what is already beside it, so
a Lost race's strip says "different starts" after the Pill that says "Lost".

**A Pill as a splash** is the goal bar's green Pill drawn large, for the
moments worth stopping for: a checkpoint made, the target reached, and the end
of a Scavenger game (`.pill.ff-page`). It names the page, or says the score, with a tick one line tall in front, at
`--t-3xl`, or `--t-2xl` on a phone. It lands with `--e-spring` over `--m-slow`,
on `--scrim`, and because it floats it has `--el-float`. Its border is 3px, the
one thing off the scales, so that it carries at that size. What else there is to
say goes around it in ordinary pieces: Pills for a checkpoint, and for the
finish the route in Pills above it and three Cards below. The room screen uses it
too, for a catch in Rabbit and for a rabbit getting home, because there it covers
nobody's page. Nothing else in the game is announced this way. On a phone a checkpoint comes up from the dock, with
only that end of the screen shaded, because in the middle it would cover the
first lines of the page a player has just reached.

**A Row you can press** — a finished race in the lobby or on the Every race
screen — is the whole line, not a button tucked into it: the line is what you
are choosing. It keeps the Row's shape, takes a pointer, colours its name with
the accent on hover and focus, and has the focus ring a Control has. It is a
Row that does something, not an eighth piece.

A **Row inside a Card** drops its own box and is divided from the next by a
hairline instead: `.row.in-card`. A box inside a box is heavy, and every list
in a card in this game — the lobby's players, the standings, the racers — was
already drawn that way before there was a standard to say so.

A **log** — the play-by-play — is not a list of Rows. It is fine print:
`--t-xs` lines at `--s-1`, divided by hairlines, glanced at and never read.
Spacing it like Rows, or setting it at the body size, makes an insignificant
log look like a feature and competes with the racers above it.

**Row and Note are the same shape**, and differ in what they are for: a Row is
one of many and neutral — a checkpoint in the list, a player in the ready list,
a finishing place. A Note is one of one and tinted, and it is there because
something happened.

So that the difference is visible and not only a matter of colour, **a Note is
centred**, with one carve-out: a Note that belongs to one control stays
left-aligned at that control's edge, because centring it detaches it from the
field it is about. The name picker's error and hint are the left-aligned case;
the race warning in the countdown is the centred case.

The honours after a race and the best-route box are **Cards**, not Notes,
though an earlier draft of this file listed them as centred Notes: the honours
are a grid of siblings, each an icon, a label and a name, and the best-route
box is a neutral box of content rather than a message about how things stand.

The **toast** is a Note that floats. It carries a sentence and points at
nothing, which is what separates it from a Tip, which always points at
something under it. So it takes the Note's padding and, like everything that
floats, `--el-lift`, and sits centred at the bottom until it times out. An
earlier draft called the toast a Tip.

There is one other **Note that floats**: "You're the rabbit now", over the top of
the page, because it changes what a player is doing in the middle of a sentence.
It keeps its tint, and on a phone it comes up from the dock, as a checkpoint does.

A **left stripe** (`inset 3px 0 0 <colour>`) marks a Row as significant — a
start, a checkpoint, a target. It belongs to Rows, so Notes do not use it.

### Base class, then the feature namespace

The CSS is namespaced by area — `rm-` route map, `rp-` replay, `cp-`
checkpoints, `np-` name picker, `mp-` mode picker, `ff-` fanfare — and that
stays, because it is how anything gets found in a file this long. What was
missing is a shared layer underneath it, which is why `.card`, `.lobby-card`
and `.np-card` were three unrelated implementations of one idea.

The base class sits alongside the namespaced one:

```html
<div class="card lobby-card">
<div class="row in-card lp">
```

`.card` carries the radius, padding and surface; `.lobby-card` carries only
what is genuinely particular to the lobby. The lobby is built exactly this way,
and is the example to copy.

Three of these names used to mean something else in `ui.html`, and were renamed
out of the way before the base classes went in: the dialog was `.card` (it is a
Panel, and is now `.panel`), the side panel's sections were `.panel` (now
`.side-sec`), and a flex layout helper was `.row` (now `.hstack`). `.hstack`
is a helper for laying things out in a line, not one of the seven — it has no
surface of its own.

## On a phone

A phone is a window 760px wide or less, or a touch screen 500px tall or less,
which is a phone held sideways. The stylesheet and the script use the same words
for it (`PHONE`), and there is one block for it, last in the sheet.

- **Every text size is one or two pixels up**, by giving the four text tokens
  new values rather than by restyling anything: 12, 14, 16, 18. A field is never
  under 16px, because iOS zooms the page into one that is.
- **Nothing to press is shorter than `--tap`, 44px.** The one exception is the
  Pill you can press, at 36px, because at 44 it stops being a Pill.
- **The dock** is the bar along the bottom that holds everything there is to
  press in a race, each an icon over its name. An icon alone is not enough: two
  buttons with the same three lines on them is how it was. Held sideways it
  stands along the right-hand edge. It is a bar, like the top bar, not an eighth
  piece.
- **A button is there exactly when the rule is.** If the race allows Contents,
  Contents is in the dock; if it doesn't, there is no greyed-out button. What a
  desktop shows beside the article is never further than one press away.
- **Side panels slide in, dialogs fill the screen**, and what finishes a dialog
  stays at the bottom of it, in reach, however long it is.
- `.wide-only` and `.ph-only` are for the few words that differ between the two.

## On the room screen

`/display` is read from across a room, where the sizes above are far too small.
It has no sizes of its own: it is laid out with the same tokens and the same
seven pieces on a page of 853 by 480, and `fitRoom` magnifies that page to fill
the screen. At 1920 by 1080 that is 2.25 times, so the text tokens come out at
25, 29, 34 and 38 pixels and the display ones at 50, 68 and 104.

- **`--t-xs` is the smallest thing on it**, and only for what is said elsewhere
  too. A name is `--t-md` or more.
- **`--fg-faint` is `--fg-dim` there.** A projector washes the faint grey out.
- **It never scrolls**, because nobody is there to scroll it. It is made for
  eight players; a longer list is drawn smaller rather than cut.
- **Nothing on it needs a pointer.** What a player hovers for is written out.
  The replay's own controls are there for whoever points at them, and hidden
  otherwise.
- **A QR code is black on white in every theme**, the one literal colour, or a
  phone won't read it.

## What Foul play does to a player's box

A card shows on its victim, in the racers list and on the room screen alike, for
as long as it lasts. Both are drawn by one function (`foulBox`), so a card can't
look one way here and another way there.

- **In a race with cards, a racer is a boxed Row**, not a line in the list. There
  has to be something to turn upside down.
- **Each card has a property or a layer of its own**, because any of them can be
  on together: a class for the text, a filter for the blur, an overlay for the
  light. Two cards never write to the same one.
- **The player's colour always shows.** It is how you tell who is under all that.
- **Secrets show nothing**: a trap being set, a bluff, a question asked.
- **How a card arrives is part of the card.** A tomato lands, a light goes out, a
  box turns over, and anything else knocks the box in for a moment. There is no
  one entrance for all of them.
- **With reduced motion everything has a still version** that says the same.

## Words

Anything a player can see is plain English. These are transcribed from lines
that already ship, not invented.

1. **Name things the way a player would.** "Everyone started somewhere
   different", never "lost mode enabled". Nobody out there knows the game has
   modes with names.
2. **A failure says what happened, then what to do.** "Couldn't find a pair in
   that language — try again". No `Error:` prefix, no apology, no stack-trace
   vocabulary.
3. **A refusal says why, in the same breath.** "Only article links count —
   that one's off-limits". Being told no without being told why is what makes
   people think the game is broken.
4. **A setting gets a qualifying line, not a definition.** "A real help — and
   arguably a cheat". The table is deciding whether to allow it, so say what
   allowing it means, not what the toggle does.
5. **A limit is advice.** "Six checkpoints is plenty", not "Maximum 6
   checkpoints".
6. **Sentence case, and no shouting.** Full stops where a sentence ends;
   labels and buttons do not get one.
   A hint written inside an uppercase label is a sentence, not part of the
   label, so it must not inherit the capitals: race setup's "(optional — stops
   on the way…)" used to come out in bold capitals, shouting a whole sentence.

7. **The server's message and the browser's say the same thing.** The browser
   check exists only to be faster. If the two ever disagree, a player is being
   told two different stories about one rule.

## What this does not cover

**The article itself.** Wikipedia's own colours and type apply inside
`#article-wrap` and the other reading surfaces on the `wiki` theme, because the
reading is meant to look like the real thing. The game around it follows this
file; the article does not.

**The route maps and the timeline.** These are data drawings, not interface.
Lane heights, node radii and the distance between hops are computed so that a
race can be read at a glance, and a number in that geometry means something
about the race rather than something about visual rhythm. Forcing `--s-3` into
a lane height would break a picture to satisfy a rule that was never about
pictures.

**Illustrations.** The miniature behind each card in the mode picker is a
shrunken picture of that mode's setup screen, faded to a fifth of its strength.
Its four-pixel bars and nine-pixel labels are drawn at picture scale; snapping
them to the type scale would make the miniature less of a miniature. The same
goes for any picture of the game drawn inside the game.

**What the cards of Foul play do.** Splats, bars, glass, a banner stuck across a
name: they are pictures and pranks, drawn at whatever size the joke needs, and a
tomato is tomato red in every theme. The hand, the shop, the settings and every
message about them do follow this file.

**The countdown.** The number before a race is deliberately loud: the pulsing
number and the goal line over it are drawn at their own sizes, and are not
snapped onto the scale. The splashes for a checkpoint and the finish used to be
let off with it, and looked like they came from another game; they are Pills
and Cards now, and follow this file.

The chrome *around* a drawing — the replay controls, the player boxes, the view
switcher, the info panel, the mode card an illustration sits in — is ordinary
interface and does follow this file. So does a message shown with the
countdown: the warning that find is off for the race is a Note.
The line is the drawing surface itself.
