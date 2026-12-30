"""Issues #48 and #49: the race's top bar does not fit a phone or a 1200px window.

Nothing in the goal bar could shrink, so whatever did not fit was cut at its
right edge, which is where the target sits. On a phone the clock and buttons
left it no width at all, and with the contents button showing, Give up ran off
the screen.

Now the target never shrinks: a long one takes a second line. The stops give
way first and scroll in a strip of their own, then the start. Below 1280px
(1600px with two stops or more) the route gets a line to itself while you are
racing, and on a phone it always has
one, shared with the theme switch, and Back is an arrow there.

Run once from the repository root; running it again stops on the anchor, which
is the point.
"""
from pathlib import Path

path = Path(__file__).resolve().parents[2] / "ui.html"
with open(path, encoding="utf-8", newline="") as f:
    s = f.read()


# A Windows checkout has CRLF line endings, and the anchors below have LF.
eol = "\r\n" if "\r\n" in s else "\n"


def once(old, new, label):
    global s
    old, new = old.replace("\n", eol), new.replace("\n", eol)
    assert s.count(old) == 1, (label, s.count(old))
    s = s.replace(old, new)


once(
    """  .chip.target { border-color: var(--good-line); background: var(--good-bg); color: var(--good-fg); }
""",
    """  /* The one thing a player must not be unsure about, so it is never shortened:
     a long title takes a second line instead. */
  #goal .chip.target {
    border-color: var(--good-line); background: var(--good-bg); color: var(--good-fg);
    white-space: normal; max-width: 45%;
  }
""",
    "the target chip",
)

once(
    """  /* the goal line scrolls rather than wrapping, so the bar keeps its height */
  #goal { overflow-x: auto; scrollbar-width: none; }
  #goal::-webkit-scrollbar { display: none; }
  #goal > * { flex: none; }
""",
    """  /* What does not fit is taken from the middle: the stops give way first and
     scroll inside their own strip, then the start is shortened. */
  #goal > * { flex: none; }
  #goal > .chip.start { flex: 0 1 auto; min-width: 0; }
  #goal > .cps {
    display: flex; gap: inherit; flex: 0 100 auto; min-width: var(--s-9);
    overflow-x: auto; scrollbar-width: none;
  }
  .cps::-webkit-scrollbar { display: none; }
  .cps > * { flex: none; }

  /* The buttons of a race leave too little beside them for the route, so it
     takes a line of its own until there is room for both. Two stops or more
     need a wider window than one. */
  @media (min-width: 761px) and (max-width: 1279px) {
    #topbar:has(#btn-giveup:not([hidden])) { flex-wrap: wrap; }
    #topbar:has(#btn-giveup:not([hidden])) #goal { order: 1; flex-basis: 100%; }
    #topbar:has(#btn-giveup:not([hidden])) #hud { margin-left: auto; }
  }
  @media (min-width: 761px) and (max-width: 1599px) {
    #topbar:has(#btn-giveup:not([hidden])):has(.cp + .cp) { flex-wrap: wrap; }
    #topbar:has(#btn-giveup:not([hidden])):has(.cp + .cp) #goal { order: 1; flex-basis: 100%; }
    #topbar:has(#btn-giveup:not([hidden])):has(.cp + .cp) #hud { margin-left: auto; }
  }
  /* The name of the game gives way before the buttons do. */
  @media (max-width: 899px) {
    #topbar:has(#btn-giveup:not([hidden])) :is(.brandname, #roomtag) { display: none; }
  }
  /* A phone has no room beside the clock at any time. The theme switch moves
     down with the route, which is what lets Give up fit. */
  @media (max-width: 760px) {
    #topbar:has(.chip.target) { flex-wrap: wrap; }
    #topbar:has(.chip.target) .hstack { display: contents; }
    #topbar:has(.chip.target) #hud { margin-left: auto; }
    #topbar:has(.chip.target) #goal { order: 1; flex: 1 0 60%; }
    #topbar:has(.chip.target) #theme { order: 2; }
    #goal .chip.lang { display: none; }
    #goal > .cps { min-width: var(--s-8); }
  }
""",
    "the goal bar's overflow",
)

once(
    """    #btn-menu, #btn-toc:not([hidden]) {
      display: inline-flex; align-items: center; justify-content: center;
      font-size: var(--t-lg); line-height: 1; padding: var(--s-2) var(--s-3); flex: none;
    }
""",
    """    #btn-menu, #btn-toc:not([hidden]) {
      display: inline-flex; align-items: center; justify-content: center;
      font-size: var(--t-lg); line-height: 1; padding: var(--s-2); flex: none;
    }
""",
    "the phone's menu buttons",
)
once(
    """    #btn-peek .lbl { display: none; }
""",
    """    #btn-peek .lbl, #btn-back .lbl { display: none; }
""",
    "Back is an arrow on a phone",
)
once(
    """<button id="btn-back" disabled>← Back</button>""",
    """<button id="btn-back" aria-label="Back" disabled>←<span class="lbl"> Back</span></button>""",
    "Back's label",
)
once(
    """             '<span class="pill chip"' + (race.lost ?""",
    """             '<span class="pill chip start"' + (race.lost ?""",
    "the start chip",
)
once(
    """    html += stops.map((c, i) => {
      const hit = visited.has(norm(c));
      return '<span class="pill cp'""",
    """    html += '<span class="cps">' + stops.map((c, i) => {
      const hit = visited.has(norm(c));
      return '<span class="pill cp'""",
    "the strip opens",
)
once(
    """slotName(slots[i], stops.length) + "</span>" : "") + "</span>";
    }).join("");
""",
    """slotName(slots[i], stops.length) + "</span>" : "") + "</span>";
    }).join("") + "</span>";
""",
    "the strip closes",
)

with open(path, "w", encoding="utf-8", newline="") as f:
    f.write(s)
print("ui.html patched")
