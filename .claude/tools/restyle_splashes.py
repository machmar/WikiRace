"""Issue #59: the checkpoint and finish splashes look like the rest of the game.

They were arcade lettering on spinning rays, which the design language let off
its rules on purpose, and the slanted last letter was cut: a gradient fill stops
at the edge of the text's box, and the letter leaned past it.

Now each is the goal bar's own green Pill, drawn large: the checkpoint you made,
or the target at the end of the route you took, with Pills and Cards for the
rest. Everything is on the scales and the theme's colours, so the light theme
gets a light splash. The countdown keeps its carve-out.

Run once from the repository root; running it again stops on the anchor, which
is the point.
"""
from pathlib import Path

path = Path(__file__).resolve().parents[2] / "ui.html"
with open(path, encoding="utf-8", newline="") as f:
    s = f.read()

# A Windows checkout has CRLF line endings, and the anchors below have LF.
eol = "\r\n" if "\r\n" in s else "\n"


def between(start, end, new, label):
    """Replace from one anchor up to, and not including, the next."""
    global s
    start, end, new = (t.replace("\n", eol) for t in (start, end, new))
    assert s.count(start) == 1, (label, s.count(start))
    i = s.index(start)
    j = s.index(end, i)
    s = s[:i] + new + s[j:]


between(
    "  /* The countdown is one of the big moments, and the design language's\n",
    "  #countdown { font-size",
    """  /* The countdown is the design language's carve-out, loud on purpose: its
     number, the goal line above it and the lost-race line are a composition
     drawn at their own sizes. The warning under it is a message, and is a
     Note. */
""",
    "the countdown's comment",
)

between(
    "  /* ---- the big moments: a checkpoint, the finish ----",
    "  /* ---- routes: the race as a map ---- */",
    """  /* ---- the splashes: a checkpoint, the finish ----
     The goal bar's green Pill, drawn large, with what else there is to say in
     Pills and Cards around it. A checkpoint lets clicks straight through so the
     race doesn't stall; the finish holds the screen for a moment and can be
     tapped away. */
  #fanfare {
    position: fixed; inset: 0; z-index: 200; padding: var(--s-5);
    display: flex; flex-direction: column; align-items: center; justify-content: safe center;
    gap: var(--s-6); overflow: auto; pointer-events: none; background: var(--scrim);
  }
  /* The results are already behind this one, so they are blurred out of the
     way of its words. */
  #fanfare.ff-finish { pointer-events: auto; cursor: pointer; backdrop-filter: blur(var(--s-2)); }
  #fanfare.ff-on { animation: ff-fade var(--m-base) var(--e-out) both; }
  #fanfare.ff-off { animation: ff-fade var(--m-base) var(--e-out) reverse both; }
  /* The line height is set here so that the tick can be exactly one line tall,
     and the corner is half a line, the padding and the border, as on any Pill. */
  .ff-page {
    max-width: 100%; gap: var(--s-5); padding: var(--s-4) var(--s-8) var(--s-4) var(--s-5);
    border: 3px solid var(--good); border-radius: calc(.6em + var(--s-4) + 3px);
    background: var(--good-bg); color: var(--good-fg); box-shadow: var(--el-float);
    font-size: var(--t-3xl); font-weight: 700; line-height: 1.2;
    animation: ff-land var(--m-slow) var(--e-spring) both;
  }
  .ff-tick {
    flex: none; width: 1.2em; height: 1.2em; border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    background: var(--good); color: var(--bg);
  }
  .ff-line {
    display: flex; flex-wrap: wrap; align-items: center; justify-content: center;
    gap: var(--s-3); max-width: 100%; font-size: var(--t-md);
  }
  .ff-line .pill { font-size: inherit; }
  .ff-line .chip { max-width: min(240px, 100%); }
  .ff-time { font-family: var(--mono); font-variant-numeric: tabular-nums; }
  /* Three Cards side by side, as wide as reads as one group. */
  .ff-stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: var(--s-4); width: min(100%, 560px); }
  .ff-stat { text-align: center; font-size: var(--t-sm); color: var(--fg-dim); }
  .ff-stat b {
    display: block; font-size: var(--t-2xl); line-height: 1.2; color: var(--fg);
    font-variant-numeric: tabular-nums;
  }
  .ff-stat.first b { color: var(--gold); }
  @media (max-width: 760px) {
    .ff-page { font-size: var(--t-2xl); padding-right: var(--s-6); }
    .ff-line { font-size: var(--t-sm); gap: var(--s-2); }
    .ff-stat { padding: var(--s-3); }
    .ff-stat b { font-size: var(--t-xl); }
  }
  @keyframes ff-fade { from { opacity: 0; } }
  @keyframes ff-land { from { opacity: 0; transform: scale(.6); } }
  @media (prefers-reduced-motion: reduce) { .ff-page { animation: none; } }

""",
    "the splash styles",
)

between(
    """/* ------------------------------------------------------------------ *
 * The big moments
""",
    """$("fanfare").addEventListener("click", dismissFanfare);""",
    """/* ------------------------------------------------------------------ *
 * The splashes
 * ------------------------------------------------------------------ */
const fanfare = { timer: 0 };
const ordinal = n => n + (n % 100 >= 11 && n % 100 <= 13 ? "th" : ({ 1: "st", 2: "nd", 3: "rd" }[n % 10] || "th"));

function celebrate(kind, html, ms) {
  const el = $("fanfare");
  clearTimeout(fanfare.timer);
  el.className = "";
  el.innerHTML = html;
  el.hidden = false;
  void el.offsetWidth;                    // restart the animations if one is already up
  el.className = "ff-" + kind + " ff-on";
  fanfare.timer = setTimeout(dismissFanfare, ms);
}

function dismissFanfare() {
  const el = $("fanfare");
  if (el.hidden || el.classList.contains("ff-off")) return;
  clearTimeout(fanfare.timer);
  el.classList.remove("ff-on");
  void el.offsetWidth;                    // the same animation backwards, so it has to start over
  el.classList.add("ff-off");
  fanfare.timer = setTimeout(() => { el.hidden = true; el.className = ""; el.innerHTML = ""; }, 200);
}

const splashPage = page =>
  '<div class="pill ff-page"><span class="ff-tick" aria-hidden="true">✓</span><span>' + esc(page) + "</span></div>";

""",
    "the splash and putting it away",
)

between(
    """  celebrate("checkpoint", reached + " of " + total, "Checkpoint",
""",
    """/* The place shown is arrival order""",
    """  celebrate("checkpoint", splashPage(page) + '<div class="ff-line">' +
    '<span class="pill">Checkpoint ' + reached + " of " + total + "</span>" +
    '<span class="pill ff-time">' + fmtTime(elapsed()) + "</span>" +
    '<span class="pill">' + (left ? left + " to go" : "Now for " + esc(S.race.target)) + "</span></div>",
    2300);
}

/* The way to the target, for the finish. A long one keeps its start and its
   checkpoints, which are never more than fit, and says where it skipped. */
function splashRoute() {
  const stops = raceCheckpoints(S.race).map(norm), way = S.path.slice(0, -1);
  const seen = new Set();
  let html = "", skipped = false;
  way.forEach((page, i) => {
    const stop = stops.includes(norm(page)) && !seen.has(norm(page));
    seen.add(norm(page));
    if (i && !stop && way.length > MAX_CHECKPOINTS + 1) { skipped = true; return; }
    html += (skipped ? "<span>… →</span>" : "") +
            '<span class="pill chip' + (stop ? " cp hit" : "") + '">' + (stop ? "✓ " : "") + esc(page) + "</span><span>→</span>";
    skipped = false;
  });
  // The results behind the splash have the route too, so it is not read out.
  return '<div class="ff-line" aria-hidden="true">' + html + (skipped ? "<span>… →</span>" : "") + "</div>";
}

""",
    "the checkpoint's words, and the finish's route",
)

between(
    """  celebrate("finish", "#" + place, "Finished",
""",
    """/* ------------------------------------------------------------------ *
 * Results: standings""",
    """  const stat = (value, label, cls) => '<div class="card ff-stat' + (cls || "") + '"><b>' + value + "</b> " + label + "</div>";
  celebrate("finish", splashRoute() + splashPage(S.race.target) + '<div class="ff-stats">' +
    stat(ordinal(place), "to arrive", place === 1 ? " first" : "") +
    stat(fmtTime(secs), "time") +
    stat(S.clicks, S.clicks === 1 ? "click" : "clicks") + "</div>" +
    '<span class="pill">Tap anywhere to see the results</span>',
    4600);
}

""",
    "the finish's words",
)

with open(path, "w", encoding="utf-8", newline="") as f:
    f.write(s)
print("ui.html patched")
