# -*- coding: utf-8 -*-
"""Make the game as good on a phone as on a desktop (and issue #48).

What a phone player was missing, measured at 390px before this:

  - the target. The buttons and the clock left the goal bar no width, so the
    page everyone was racing to was not on the screen, and Give up ran off it;
  - the first paragraph. The infobox is as wide as a phone, so Oxygen opened on
    3000px of table before a sentence of text;
  - links in wide tables, cut off at the right edge with nothing to scroll them
    (101 of them on Periodic table);
  - where everyone is, find on page, and where a link goes before you press it,
    all of which a desktop gives for free.

The buttons now sit in a bar along the bottom (the dock), each with its name.
Run once from anywhere; running it again stops on the first anchor, which is
the point.
"""
from pathlib import Path

path = Path(__file__).resolve().parents[2] / "ui.html"
raw = path.read_bytes().decode("utf-8")
s = raw.replace("\r\n", "\n")


def once(old, new, label):
    global s
    assert s.count(old) == 1, (label, s.count(old))
    s = s.replace(old, new)


def cut(start, end, label):
    """Take out everything from one anchor up to another, and hand it back."""
    global s
    assert s.count(start) == 1 and s.count(end) == 1, (label, s.count(start), s.count(end))
    a, b = s.index(start), s.index(end)
    assert a < b, label
    s = s[:a] + s[b:]


# ---------------------------------------------------------------- one idea of a phone
# Narrow, or held sideways: a phone on its side is wider than 760px and only
# 390 tall, and used to be handed the desktop's three columns.
PHONE = "(max-width: 760px), (pointer: coarse) and (max-height: 500px)"

cut("  /* ---------- phones and small windows ----------", "  /* the goal line scrolls rather than wrapping", "old phone block")
assert s.count("@media (max-width: 760px)") == 3, s.count("@media (max-width: 760px)")
s = s.replace("@media (max-width: 760px)", "@media " + PHONE)

# A hover that sticks after a tap reads as a button still pressed.
once("""  button:hover:not(:disabled) { background: var(--hover); border-color: var(--line-strong); }
""", """  @media (hover: hover) {
    button:hover:not(:disabled) { background: var(--hover); border-color: var(--line-strong); }
  }
""", "hover")
once("""  button.danger:hover:not(:disabled) { background: var(--bad-bg); border-color: var(--bad); color: var(--bad-fg); }
""", """  @media (hover: hover) {
    button.danger:hover:not(:disabled) { background: var(--bad-bg); border-color: var(--bad); color: var(--bad-fg); }
  }
""", "danger hover")

# The stops are one strip, so that a phone can give them a line of their own.
once("""  #goal > * { flex: none; }
""", """  #goal > * { flex: none; }
  .cps { display: contents; }
  .cps > * { flex: none; }
  #hub-lobby { margin-left: auto; }
  .actions #c-anyway { flex-basis: 100%; text-align: center; }

  /* What find on page has found. Literal colours, the ones a browser's own find
     uses: they have to stand out on all three themes, and variables do not
     reach ::highlight in every browser. */
  ::highlight(find) { background-color: #ffe066; color: #000; }
  ::highlight(find-at) { background-color: #ff9632; color: #000; }
""", "cps")

once("""  #reveal-tip.open:not([hidden]), #reveal-tip.open::before {
""", """  /* Over the button rather than under it, when the button is in the dock. */
  #reveal-tip.up { margin-top: 0; }
  #reveal-tip.up::before { top: auto; bottom: calc(var(--s-3) / -2); transform: rotate(225deg); }
  #reveal-tip.open:not([hidden]), #reveal-tip.open::before {
""", "tip up")

once("""  ::-webkit-scrollbar { width: 10px; height: 10px; }
""", """  /* ---------- phones ----------
     The same game, laid out for a thumb. The article keeps the screen, the
     target is always on it, and everything there is to press is in one bar along
     the bottom - the dock - with its name on it. Nothing the race allows is
     hidden for want of room: what a desktop shows beside the article is one
     press away here, and the button that opens it is there whenever the rule is.

     Last in the sheet, so that it wins over the rules it changes. */
  .ph-only, #btn-menu, #btn-toc, #btn-find, #findbar, #miniplayers, #scrim { display: none; }

  @media """ + PHONE + """ {
    /* Every text size is a step up: the same words, held at arm's length. The
       16px also matters by itself - iOS zooms the page into any field whose
       text is smaller. --tap is the smallest thing a thumb is asked to hit. */
    :root {
      --t-xs: 12px; --t-sm: 14px; --t-md: 16px; --t-lg: 18px;
      --tap: 44px;
    }
    /* No bounce and no pull-to-refresh: a flick at the top of an article must
       not reload the page in the middle of a race. */
    html, body { font-size: var(--t-md); overscroll-behavior: none; -webkit-text-size-adjust: 100%; text-size-adjust: 100%; }
    button, input, select { min-height: var(--tap); touch-action: manipulation; }
    .wide-only { display: none; }
    .ph-only { display: block; }

    /* The dock's size, taken off whichever edge it sits on. Layout widths, like
       the side panel's, which the scales do not cover. */
    #app {
      --dock-h: 56px; --dock-w: 0px;
      grid-template-columns: minmax(0, 1fr); grid-template-rows: auto auto minmax(0, 1fr);
      padding: 0 var(--dock-w) var(--dock-h) 0;
    }
    #miniplayers { grid-row: 2; }
    #stage { grid-row: 3; }
    #side-grip { display: none; }        /* the drawer is one width, so there is no edge to pull */

    /* ---- the dock ---- */
    #dock {
      position: fixed; left: 0; right: 0; bottom: 0; height: var(--dock-h); z-index: 85;
      gap: 0; align-items: stretch; padding: 0 var(--s-1);
      background: var(--bg-2); border-top: 1px solid var(--line);
    }
    #dock > button {
      flex: 1 1 0; min-width: 0; padding: 0; border-color: transparent; border-radius: var(--r-box); background: none;
      display: flex; flex-direction: column; align-items: center; justify-content: center; gap: var(--s-1);
      font-size: var(--t-xs); line-height: 1; color: var(--fg-dim); white-space: nowrap;
    }
    #dock > button:active:not(:disabled) { background: var(--hover); }
    #dock > button[aria-expanded="true"] { color: var(--accent); }
    #dock svg { width: 20px; height: 20px; fill: none; stroke: currentColor; stroke-width: 1.5; stroke-linecap: round; stroke-linejoin: round; }
    #dock .ico { font-size: var(--t-lg); line-height: 1; }
    #dock > #btn-peek { position: relative; }
    #dock > #btn-peek.asked { background: var(--warn-bg); color: var(--warn-fg); }
    #dock > #btn-peek.granted { background: var(--good-bg); color: var(--good-fg); }
    #btn-peek .cnt { position: absolute; top: var(--s-1); right: var(--s-1); }
    #dock > #btn-new {
      flex: 3 1 0; margin: var(--s-2) var(--s-1); min-height: 0; font-size: var(--t-md);
      background: var(--accent-solid); color: var(--on-accent);
    }
    body[data-stage="race"] #btn-new, body:not([data-stage="race"]) #btn-back { display: none; }
    .lobby-actions { display: none; }    /* the dock's own button is always in reach */

    /* ---- the top: where you are going, and how you are doing ---- */
    #topbar {
      display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: center;
      gap: var(--s-2) var(--s-4); padding: var(--s-2) var(--s-4); min-height: 0; grid-column: 1;
    }
    .brand { grid-area: 1 / 1; min-height: 32px; }   /* as tall as the clock, so the bar never jumps */
    body[data-stage="race"] #topbar { border-bottom: 0; }   /* one block with the strips under it */
    body:is([data-stage="race"], [data-stage="hub"]) .brand,
    body:not([data-stage="race"], [data-stage="hub"]) :is(#goal, #hud) { display: none; }
    #goal { display: contents; }
    /* The trail under the bar begins with the start, and the drawer names the
       language, so the bar is left to the target and the stops. */
    #goal > :is(.lang, .start, .arrow, #goal-idle) { display: none; }
    #goal > .target {
      grid-area: 1 / 1; justify-self: start; max-width: 100%; white-space: normal;
      font-size: var(--t-md); font-weight: 600; line-height: 1.3;
    }
    #goal > .target::before { content: "→ "; font-weight: 400; }
    #goal > .cps {
      grid-area: 2 / 1 / auto / -1; display: flex; align-items: center; gap: var(--s-2);
      overflow-x: auto; scrollbar-width: none; overscroll-behavior-x: contain;
    }
    #goal > .cps::-webkit-scrollbar { display: none; }
    .cps .cp { padding: var(--s-1) var(--s-3); font-size: var(--t-xs); white-space: nowrap; }
    /* How many are left stays put while the stops scroll past it. */
    .cps .cpcount { order: -1; position: sticky; left: 0; background: var(--bg-2); padding: var(--s-1) var(--s-2) var(--s-1) 0; }
    #hud { grid-area: 1 / 2; gap: var(--s-4); }
    .stat .v { font-size: var(--t-lg); }
    .stat .k { letter-spacing: .04em; }

    /* Everyone else, and where they are: the racers list on one line. */
    body[data-stage="race"] #miniplayers:not(:empty) {
      display: flex; gap: var(--s-2); align-items: center;
      padding: 0 var(--s-4) var(--s-2); background: var(--bg-2);
      overflow-x: auto; scrollbar-width: none; white-space: nowrap; overscroll-behavior-x: contain;
    }
    #miniplayers::-webkit-scrollbar { display: none; }
    #crumbs { padding: var(--s-1) var(--s-4); scrollbar-width: none; }
    #crumbs::-webkit-scrollbar { display: none; }

    /* ---- find on page ---- */
    #findbar:not([hidden]) {
      display: flex; align-items: center; gap: var(--s-1); padding: var(--s-1) var(--s-2);
      background: var(--bg-2); border-bottom: 1px solid var(--line); flex: none;
    }
    #findbar input { flex: 1; min-width: 0; }
    #findbar button { flex: none; width: var(--tap); padding: 0; background: none; border-color: transparent; }
    #find-n { min-width: 4em; text-align: center; font-family: var(--mono); }

    /* ---- what slides in: the side panel from the side, contents from below ---- */
    #scrim {
      display: block; position: fixed; inset: 0; z-index: 70; background: var(--scrim);
    }
    #side {
      position: fixed; top: 0; right: var(--dock-w); bottom: var(--dock-h); z-index: 80;
      width: min(330px, 86vw); border-left: 1px solid var(--line);
      display: flex; flex-direction: column; overscroll-behavior: contain;
      transform: translateX(110%); visibility: hidden;
      transition: transform var(--m-base) var(--e-out), visibility var(--m-base);
    }
    /* Sideways, because the drawer slides in from the side. */
    #side.open { transform: none; visibility: visible; box-shadow: -14px 0 44px var(--shadow); }
    /* The race first: who is where, and the rules it is played under. */
    #side > .side-sec { flex: none; }
    #side > .side-sec:nth-child(1), #side > #theme-sec { order: 1; }
    #side > .side-sec:nth-child(n + 3):not(#theme-sec) { order: 2; }
    /* A list that scrolls inside a drawer that scrolls catches the thumb. */
    #rules, #ticker, #feed { max-height: none; }
    #toc-panel {
      position: fixed; left: 0; right: var(--dock-w); bottom: var(--dock-h); z-index: 80;
      width: auto; max-height: 70%; padding: var(--s-5) 0; overscroll-behavior: contain;
      border-right: 0; border-top: 1px solid var(--line); border-radius: var(--r-panel) var(--r-panel) 0 0;
      transform: translateY(110%); visibility: hidden;
      transition: transform var(--m-base) var(--e-out), visibility var(--m-base);
    }
    #toc-panel.open { transform: none; visibility: visible; box-shadow: var(--el-float); }
    #toc-panel a { padding-top: var(--s-4); padding-bottom: var(--s-4); font-size: var(--t-md); }
    #toc-panel a.lv4 { font-size: var(--t-sm); }

    #theme button, #theme .knob { width: var(--tap); height: var(--tap); }
    #theme button { font-size: var(--t-lg); }
    #theme[data-at="1"] .knob { transform: translateX(var(--tap)); }
    #theme[data-at="2"] .knob { transform: translateX(calc(2 * var(--tap))); }

    /* ---- the article ---- */
    #article-wrap { overscroll-behavior: contain; }
    #article { padding: var(--s-5) var(--s-5) var(--s-8); }
    #article h1.title { font-size: 24px; }
    .wiki { font-size: 16px; }
    /* Holding a link says where it goes, so the browser's own menu, and the
       text selection that comes with it, stay out of the way. */
    #article a { -webkit-touch-callout: none; -webkit-user-select: none; user-select: none; }
    .wiki li { margin-bottom: 7px; }     /* a list of links needs room between them for a thumb */
    .wiki .navbox li { line-height: 2.1; }
    /* Floated infoboxes and thumbs are unreadable on a narrow screen. */
    .wiki .infobox, .wiki .thumb, .wiki figure, .wiki .floatright, .wiki .floatleft {
      float: none; width: auto; max-width: 100%; margin: 0 0 14px;
    }
    .wiki .infobox { font-size: 14px; }
    .wiki .reflist, .wiki .references { columns: 1; }
    /* Anything wider than the screen scrolls by itself. The page can't, so what
       ran off the edge was links nobody could press. */
    .wiki table:not(.infobox, .navbox, .infobox table, .navbox table, table table), .wiki pre, .wiki .floatright, .wiki .mwe-math-element {
      display: block; max-width: 100%; overflow-x: auto;
    }
    .wiki .mwe-math-element { display: inline-block; overflow-y: hidden; vertical-align: middle; }
    .wiki .thumbinner, .wiki .trow, .wiki .tsingle { width: auto !important; max-width: 100% !important; }
    .wiki .trow { display: flex; flex-wrap: wrap; }

    /* ---- dialogs fill the screen, with what finishes them always in reach ---- */
    .overlay { padding: 0; backdrop-filter: none; overflow-y: auto; }
    #mode-overlay, #config-overlay { position: fixed; z-index: 95; align-items: stretch; }
    .panel { padding: var(--s-6) var(--s-5); }
    .panel.wide {
      max-width: none; max-height: none; border: 0; border-radius: 0; overscroll-behavior: contain;
      display: flex; flex-direction: column; padding-bottom: 0;
    }
    .panel.wide > * { flex: none; }
    .panel.wide > .actions {
      position: sticky; bottom: 0; z-index: 5; margin: auto calc(-1 * var(--s-5)) 0; padding: var(--s-4) var(--s-5);
      background: var(--bg-2); border-top: 1px solid var(--line); flex-wrap: wrap;
    }
    #c-anyway a { display: block; padding: var(--s-3); font-size: var(--t-sm); }
    .panel.wide .hstack button { white-space: nowrap; }
    #offline-overlay .panel { margin: var(--s-5); }
    .two { grid-template-columns: minmax(0, 1fr); gap: 0; }
    .fold-body .two { gap: var(--s-4); }
    .modes { flex: 1 0 auto !important; }
    .mode .mtx { width: 100%; }
    .toggle { min-height: var(--tap); }
    .dd-list, .ta-list { max-height: 270px; overscroll-behavior: contain; }
    .dd-item, .ta-item { padding: var(--s-4); font-size: var(--t-md); }
    /* The settings say what they add up to on a line of their own, in full. */
    .fold-btn { flex-wrap: wrap; }
    .fold-btn .fold-sum { order: 5; flex: 1 0 100%; white-space: normal; }
    .fold-btn .c-points { margin-left: auto; }
    .back-btn { width: var(--tap); height: var(--tap); }
    /* A stop's name gets the line, and its buttons one under it. */
    .cp-row:not(.cp-add) { grid-template-columns: minmax(46px, auto) 1fr repeat(4, var(--tap)); padding-top: var(--s-3); }
    .cp-row:not(.cp-add) .cp-name { grid-column: 1 / -1; white-space: normal; font-size: var(--t-md); }
    .cp-row:not(.cp-add) .slot { grid-column: 1; padding: 1px var(--s-3); }
    .cp-row:not(.cp-add) .slot + * { grid-column: 3; }
    .cp-btn { height: var(--tap); font-size: var(--t-md); }
    .num .spin { flex-direction: row-reverse; margin-left: 0; }
    .num .spin button { width: var(--tap); height: var(--tap); font-size: var(--t-xs); }
    .num .spin button + button { border-top: 0; border-right: 1px solid var(--line); }
    .cd-wrap { margin: auto; padding: var(--s-5); }
    #countdown { line-height: 1.1; }
    /* The strip beside the racers, which a phone keeps in the drawer: this is
       the moment to read what the race allows. */
    .cd-rules { display: flex; flex-wrap: wrap; justify-content: center; gap: var(--s-1); margin-top: var(--s-6); }
    #toast { position: fixed; bottom: calc(var(--s-9) + var(--s-6)); z-index: 160; width: max-content; max-width: calc(100% - var(--s-8)); }
    #peek-scrim:not([hidden]) { padding: 0; }
    #peek-sheet { border: 0; border-radius: 0; }

    /* ---- between races ---- */
    .lobby-inner { padding: var(--s-6) var(--s-5); }
    .lobby-cols { grid-template-columns: minmax(0, 1fr); }
    #hub-bar, #racelist-bar, #racepage-bar { gap: var(--s-2); padding: var(--s-2) var(--s-3); }
    #hub-bar { flex-wrap: wrap; }
    #hub-lobby { order: -1; margin: 0; width: var(--tap); padding: 0; font-size: var(--t-xl); line-height: 1; }
    #hub-tabs { flex: 1; }
    #hub-tabs button { flex: 1; padding: 0 var(--s-1); }
    #hub-note:empty { display: none; }
    #results-pane, #myrun-pane, #replay-pane, .rl-inner, #racepage-steps { padding: var(--s-5) var(--s-5) var(--s-8); }
    #racepage-note { display: none; }    /* the page itself opens with the same thing */
    .rl-filters .seg, .rl-who { width: 100%; }
    .rl-filters .seg button { flex: 1; padding: 0 var(--s-1); }
    #spec-body { padding: var(--s-3); }
    #spec-body.tiles { grid-template-columns: minmax(0, 1fr); }
    .awards { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .award { padding: var(--s-4); }
    button.race-kind { min-height: 36px; }   /* still a Pill, so it stops short of a Control's height */
  }

  /* Held sideways, height is what there is least of, so the dock stands up along
     the right-hand edge. The 500px keeps a phone held upright with its keyboard
     open, which is just as short, from being taken for one. */
  @media (min-width: 500px) and (max-height: 500px) and (pointer: coarse) {
    #app { --dock-h: 0px; --dock-w: 68px; }
    #dock {
      left: auto; top: 0; width: var(--dock-w); height: auto; flex-direction: column;
      padding: var(--s-1) 0; border-top: 0; border-left: 1px solid var(--line);
    }
    #dock > button { min-height: 0; }
    #dock > #btn-new { flex: 1 1 0; margin: var(--s-1); font-size: var(--t-xs); white-space: normal; }
    #goal > .cps { grid-area: 1 / 2; }
    #hud { grid-column: 3; }
    #topbar { grid-template-columns: auto minmax(0, 1fr) auto; }
    #toc-panel { left: auto; top: 0; width: min(360px, 60vw); max-height: none; border-radius: 0; }
    .modes { grid-template-columns: repeat(3, minmax(0, 1fr)); }
    #countdown { font-size: 72px; }      /* the big moment, at the height there is */
    .cd-rules { margin-top: var(--s-4); }
  }

  ::-webkit-scrollbar { width: 10px; height: 10px; }
""", "phone css")

# ---------------------------------------------------------------- markup
once("""<title>WikiRace LAN</title>
""", """<meta name="theme-color" content="#141b24">
<title>WikiRace LAN</title>
""", "theme-color")
once("<body>\n\n<div id=\"app\">\n", "<body data-stage=\"lobby\">\n\n<div id=\"app\">\n", "body stage")
once("""    <button id="btn-toc" aria-label="Contents" hidden>☰&#xFE0E;</button>
    <button id="btn-menu" aria-label="Menu">☰</button>
""", "", "old menu buttons")

svg = lambda d: '<svg class="ph-only" viewBox="0 0 16 16" aria-hidden="true"><path d="%s"/></svg>' % d
once("""    <div class="hstack">
      <div id="theme" role="radiogroup" aria-label="Appearance">
""", """    <div class="hstack" id="dock">
      <div id="theme" role="radiogroup" aria-label="Appearance">
""", "dock")
once("""      <button id="btn-back" disabled>← Back</button>
""", """      <button id="btn-back" disabled>""" + svg("M7 3 2 8l5 5M2 8h12") + """<span><span class="wide-only">← </span>Back</span></button>
      <button id="btn-toc" aria-expanded="false" aria-controls="toc-panel" hidden>""" + svg("M2 3.5h.01M5 3.5h9M2 8h.01M5 8h9M2 12.500h.01M5 12.500h9") + """Contents</button>
      <button id="btn-find" aria-expanded="false" aria-controls="findbar" hidden>""" + svg("M11.500 7a4.500 4.500 0 1 1-9 0 4.500 4.500 0 0 1 9 0zM10.300 10.300 14 14") + """Find</button>
""", "back, contents, find")
once("""      <button id="btn-giveup" class="danger" hidden>Give up</button>
      <button id="btn-new" class="primary">Set up race</button>
""", """      <button id="btn-giveup" class="danger" hidden>""" + svg("M3 14.500v-13M3 2.500h9.500l-2 3 2 3H3") + """Give up</button>
      <button id="btn-new" class="primary">Set up race</button>
      <button id="btn-menu" aria-expanded="false" aria-controls="side">""" + svg("M8.500 5a2.500 2.500 0 1 1-5 0 2.500 2.500 0 0 1 5 0zM1.500 13.500c0-5 9-5 9 0M11 2.700a2.500 2.500 0 0 1 0 4.600M12.500 10c1.300.500 2 1.700 2 3.500") + """Players</button>
""", "give up, players")
once("""    <div id="crumbs" hidden>""", """    <div id="findbar" role="search" hidden>
      <input type="text" id="find-q" enterkeyhint="search" autocomplete="off" autocapitalize="off" spellcheck="false"
             placeholder="Find on this page" aria-label="Find on this page">
      <span id="find-n" class="tiny muted" role="status"></span>
      <button id="find-prev" aria-label="Previous match">▲</button>
      <button id="find-next" aria-label="Next match">▼</button>
      <button id="find-close" aria-label="Close find">✕</button>
    </div>
    <div id="crumbs" hidden>""", "find bar")
once("""        <button id="hub-lobby" style="margin-left:auto">Back to lobby</button>
""", """        <button id="hub-lobby" aria-label="Back to lobby"><span class="wide-only">Back to lobby</span><span class="ph-only">‹</span></button>
""", "hub lobby")
once("""      <div id="feed"><div class="empty">Nothing yet.</div></div>
    </div>
""", """      <div id="feed"><div class="empty">Nothing yet.</div></div>
    </div>

    <!-- A phone's bars have no room for the switch, so it moves in here. -->
    <div class="side-sec ph-only" id="theme-sec"><h3>Appearance</h3></div>
""", "theme slot")

# ---------------------------------------------------------------- one idea of a phone, in the script
once("""const $ = (id) => document.getElementById(id);
""", """const $ = (id) => document.getElementById(id);

/* The stylesheet's idea of a phone, word for word, for the few things a
   stylesheet can't do. */
const PHONE = matchMedia(\"""" + PHONE + """\");
""", "PHONE")

# ---------------------------------------------------------------- talking to the game over a phone's connection
once("""    return await r.json();
  } catch (e) {
    return { ok: false, error: String(e) };
  }
}
""", """    return await r.json();
  } catch (e) {
    return { ok: false, error: String(e), offline: true };
  }
}

/* The same, for what must not be lost. A phone drops off the Wi-Fi for a few
   seconds as a matter of course, and a finish that fell into the gap used to be
   refused, with the player left standing on the target. The time it carries
   was taken on arrival, so asking again costs nothing; only a new race ends it. */
async function postSurely(path, body) {
  const race = S.raceId;
  body.race_id = race;                       // it may arrive after the next race has begun
  for (let wait = 400; ; wait = Math.min(wait * 2, 5000)) {
    const res = await post(path, body);
    if (!res.offline || S.raceId !== race) return res;
    toast("No connection — still trying");
    await new Promise(r => setTimeout(r, wait));
  }
}
""", "postSurely")
once("""  const res = await post("/finish", { elapsed: secs, clicks: S.clicks,
                                     path: S.path, times: S.stepTimes });
""", """  const race = S.raceId;
  const res = await postSurely("/finish", { elapsed: secs, clicks: S.clicks,
                                            path: S.path, times: S.stepTimes });
  if (S.raceId !== race) return;          // a new race began before the game answered
""", "finish")
for how in ("""elapsed: S.finalElapsed, clicks: S.clicks,
                           path: S.path, times: S.stepTimes });
""", """elapsed: secs, clicks: S.clicks,
                           path: S.path, times: S.stepTimes });
"""):
    once("""  await post("/give_up", { """ + how, """  const race = S.raceId;
  await postSurely("/give_up", { """ + how.replace("                           path", "                                 path") +
         """  if (S.raceId !== race) return;
""", "give up")
once("""      article: S.current, clicks: S.clicks, path: S.path,
      times""", """      race_id: S.raceId, article: S.current, clicks: S.clicks, path: S.path,
      times""", "progress names its race")

# ---------------------------------------------------------------- the article
once("""function showArticle(title, html) {
""", """/* On a phone an infobox is as wide as the page, so left where Wikipedia puts it
   the text begins several screens down, while a desktop shows the two side by
   side. The tables and pictures before the first paragraph go after the
   introduction. */
function textFirst(body) {
  if (!PHONE.matches) return;
  const root = body.querySelector(".mw-parser-output") || body, kids = [...root.children];
  const lead = kids.findIndex(el => el.tagName === "P" && el.textContent.trim());
  const rest = kids.find((el, i) => i > lead && el.matches("h2, .mw-heading"));
  if (lead < 0 || !rest) return;
  kids.slice(0, lead).filter(el => el.matches("table, figure, .thumb, .infobox, .sidebar") || el.querySelector(".infobox, figure"))
    .forEach(el => rest.before(el));
}

function showArticle(title, html) {
""", "textFirst")
once("""  body.innerHTML = html;

  body.querySelectorAll("a").forEach(a => {
    const href""", """  body.innerHTML = html;
  textFirst(body);
  find.index = null;

  body.querySelectorAll("a").forEach(a => {
    const href""", "use textFirst")
once("""  $("article-wrap").scrollTop = 0;
}

$("article").addEventListener("click", (ev) => {
  const a = ev.target.closest("a");
  if (!a) return;
""", """  $("article-wrap").scrollTop = 0;
  if (!$("findbar").hidden) findRun(false);
}

/* A mouse resting on a link shows which page it goes to before you commit to
   it. Holding a finger on one says the same, and lifting it is not a click. */
const held = { timer: 0, link: null };
$("article").addEventListener("touchstart", (ev) => {
  clearTimeout(held.timer);
  held.link = null;
  const a = ev.touches.length === 1 && ev.target.closest("a[data-page]");
  if (a) held.timer = setTimeout(() => { held.link = a; toast("Goes to " + a.dataset.page, 2500); }, 400);
}, { passive: true });
for (const type of ["touchmove", "touchend", "touchcancel"]) {
  $("article").addEventListener(type, () => clearTimeout(held.timer), { passive: true });
}
$("article").addEventListener("contextmenu", (ev) => {
  if (PHONE.matches && ev.target.closest("a[data-page]")) ev.preventDefault();
});

$("article").addEventListener("click", (ev) => {
  const a = ev.target.closest("a");
  if (!a) return;
  if (held.link === a) { held.link = null; ev.preventDefault(); return; }
""", "hold a link")
once("""    const { title: canon, html } = await fetchArticle(title, S.lang);
    S.current = canon;
""", """    const { title: canon, html } = await cachedPage(title, S.lang);
    S.current = canon;
""", "navigate from the cache")
once("""function cachedArticle(title, lang) {
  const key = lang + "|" + title;
  if (!artCache.has(key)) {
    // Cache the promise, so a page two players share is fetched once.
    artCache.set(key, fetchArticle(title, lang).then(r => r.html));
    if (artCache.size > 40) artCache.delete(artCache.keys().next().value);
  }
  return artCache.get(key);
}
""", """function cachedPage(title, lang) {
  const key = lang + "|" + title;
  if (!artCache.has(key)) {
    // Cache the promise, so a page two players share is fetched once - but not
    // a failure, or trying again would fail with it.
    const page = fetchArticle(title, lang);
    page.catch(() => artCache.delete(key));
    artCache.set(key, page);
    // An article can be a couple of megabytes, and a phone short of memory
    // closes the tab, so this is a trail's worth rather than a race's.
    if (artCache.size > 16) artCache.delete(artCache.keys().next().value);
  }
  return artCache.get(key);
}

const cachedArticle = (title, lang) => cachedPage(title, lang).then(r => r.html);
""", "cachedPage")
once("""  renderGoalBar(race);
  await countdown(race, startPage);
""", """  renderGoalBar(race);
  // Fetched while the numbers count down, so GO lands on the page itself.
  cachedPage(startPage, S.lang).catch(() => {});
  await countdown(race, startPage);
""", "warm the start")
once("""    peek.html = '<h1 class="title">' + esc(title) + '</h1><div class="wiki">' + html + "</div>";
""", """    const page = document.createElement("template");
    page.innerHTML = '<h1 class="title">' + esc(title) + '</h1><div class="wiki">' + html + "</div>";
    textFirst(page.content.querySelector(".wiki"));
    peek.html = page.innerHTML;
""", "peek text first")

# ---------------------------------------------------------------- the goal bar and the strip of players
once("""             '<span class="pill chip"' + (race.lost""", """             '<span class="pill chip start"' + (race.lost""", "start chip")
once("""    html += stops.map((c, i) => {
      const hit""", """    html += '<span class="cps">' + stops.map((c, i) => {
      const hit""", "cps open")
once("""      done + "/" + stops.length + "</span>";
  }

  html +=""", """      done + "/" + stops.length + "</span></span>";
  }

  html +=""", "cps close")
once("""  bar.innerHTML = html;
  renderCheckpointWarning(race, stops, visited);
""", """  bar.innerHTML = html;
  // On a phone the stops scroll in a strip, so bring the next one owed into it.
  const next = PHONE.matches && bar.querySelector(".cp:not(.hit)");
  if (next) {
    const strip = next.parentNode, count = strip.querySelector(".cpcount");
    strip.scrollLeft = next.offsetLeft - strip.offsetLeft - count.offsetWidth - parseFloat(getComputedStyle(strip).columnGap);
  }
  renderCheckpointWarning(race, stops, visited);
""", "next stop in view")
once("""    return '<span class="pill mp ' + cls + '" title="' +
      esc(r.name + (reveal && r.article ? " — " + r.article : "")) + '">' +
      '<span class="d" style="background:' + r.color + '"></span>' +
      '<span class="nm">' + esc(r.name) + "</span>" +
      '<span class="n">' + tail + "</span></span>";
""", """    // What the racers list says beside the article on a desktop: the page
    // they are on, and the stops they have made. Those two rules differ, so
    // that hidden positions still show progress.
    const going = !r.finished && !r.gave_up;
    return '<span class="pill mp ' + cls + '">' +
      '<span class="d" style="background:' + r.color + '"></span>' +
      '<span class="nm">' + esc(r.name) + "</span>" +
      (going && reveal && r.article ? '<span class="at">' + esc(r.article) + "</span>" : "") +
      (going && stops ? '<span class="n">✓' + r.cp_done + "/" + stops + "</span>" : "") +
      (near ? "<span>1 away</span>" : "") +
      '<span class="n">' + tail + "</span></span>";
""", "mini players")
once("""    const tail = r.finished ? "&#127937;" : r.gave_up ? "&mdash;" : r.clicks;
""", """    const tail = r.finished ? "&#127937;" : r.gave_up ? "&mdash;" : r.clicks + "c";   // as on Results
""", "clicks say so")
once("""  renderMiniPlayers(rows, reveal);
""", """  renderMiniPlayers(rows, reveal, stops);
""", "mini call")
once("""function renderMiniPlayers(rows, reveal) {
""", """function renderMiniPlayers(rows, reveal, stops) {
""", "mini signature")
once("""    color: var(--fg-dim); max-width: 42vw;
  }
""", """    color: var(--fg-dim); max-width: 78vw;
  }
  .mp > * { flex: none; }
""", "mini width")
once("""  .mp .nm { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
""", """  .mp .nm, .mp .at { flex: 0 1 auto; min-width: 3em; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .mp .nm { font-weight: 600; flex-shrink: 0; max-width: 9em; }
""", "mini name")

# ---------------------------------------------------------------- dock buttons
once("""  setFlag(back, "disabled", !S.running || S.path.length < 2 || S.loading);
}
""", """  setFlag(back, "disabled", !S.running || S.path.length < 2 || S.loading);
  const findable = S.running && !!S.race && S.race.allow_find !== false;
  setFlag($("btn-find"), "hidden", !findable);
  if (!findable && !$("findbar").hidden) closeFind();
}

/* ------------------------------------------------------------------ *
 * Find on page, for a phone
 *
 * A desktop has Ctrl+F; a phone has it three menus down, if at all, and three
 * menus is a handicap in a race. So where the race allows find, the dock has a
 * button for it, and like the shortcut it finds words that run across links
 * and ignores accents. Where the race doesn't, there is no button.
 * ------------------------------------------------------------------ */
const find = { index: null, hits: [], at: -1 };
const FIND_MOST = 999;                    // past this the number says nothing, and marking them all is slow

/* One character in, one out, so a place in the folded text is a place in the
   page. Stops short of Hangul, whose syllables would come apart into letters. */
const foldText = (t) => t.replace(/[\\u00c0-\\u1fff]/g, c => c.normalize("NFD")[0])
  .replace(/\\s/g, " ").replace(/[A-Z\\u0080-\\uffff]/g, c => c.toLowerCase()[0]);

/* The article as one string, and where each piece of it lives. Built on the
   first search of a page rather than for every page. */
function findIndex() {
  if (find.index) return find.index;
  const nodes = [], starts = [], parts = [];
  let length = 0;
  const walk = document.createTreeWalker($("article"), NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) {
    const n = walk.currentNode;
    if (!n.parentElement.getClientRects().length) continue;     // not on the page, so not findable
    nodes.push(n); starts.push(length); parts.push(n.data);
    length += n.data.length;
  }
  return find.index = { nodes, starts, text: foldText(parts.join("")) };
}

function findRange(from, to) {
  const { nodes, starts } = find.index;
  const at = (i) => {
    let lo = 0, hi = starts.length - 1;
    while (lo < hi) { const mid = (lo + hi + 1) >> 1; if (starts[mid] <= i) lo = mid; else hi = mid - 1; }
    return lo;
  };
  const a = at(from), b = at(to - 1), r = document.createRange();
  r.setStart(nodes[a], from - starts[a]);
  r.setEnd(nodes[b], to - starts[b]);
  return r;
}

function findRun(jump) {
  const want = foldText($("find-q").value.trim());
  find.hits = [];
  find.at = -1;
  if (want) {
    const { text } = findIndex();
    for (let i = text.indexOf(want); i >= 0 && find.hits.length < FIND_MOST; i = text.indexOf(want, i + want.length)) {
      find.hits.push(findRange(i, i + want.length));
    }
  }
  // The first one from here down, as a browser's own does.
  if (jump && find.hits.length) {
    const top = $("article-wrap").getBoundingClientRect().top;
    find.at = Math.max(0, find.hits.findIndex(r => r.getBoundingClientRect().top >= top));
  }
  paintFind(jump);
}

function paintFind(jump) {
  const n = find.hits.length, now = find.hits[find.at];
  setText($("find-n"), !$("find-q").value.trim() ? "" : !n ? "none"
    : (now ? find.at + 1 + "/" : "") + n + (n === FIND_MOST ? "+" : ""));
  // Without it (older browsers) the arrows still go to each match in turn.
  if (window.Highlight && CSS.highlights) {
    CSS.highlights.set("find", new Highlight(...find.hits));
    const at = new Highlight(...(now ? [now] : []));
    at.priority = 1;
    CSS.highlights.set("find-at", at);
  }
  if (jump && now) now.startContainer.parentElement.scrollIntoView({ block: "center", inline: "center", behavior: "instant" });
}

function stepFind(dir) {
  const n = find.hits.length;
  if (!n) return;
  find.at = find.at < 0 ? (dir > 0 ? 0 : n - 1) : (find.at + dir + n) % n;
  paintFind(true);
}

function openFind() {
  $("findbar").hidden = false;
  $("btn-find").setAttribute("aria-expanded", "true");
  $("find-q").focus();                    // in the tap itself, or iOS keeps the keyboard down
  $("find-q").select();
  findRun(false);
}

function closeFind() {
  $("findbar").hidden = true;
  $("btn-find").setAttribute("aria-expanded", "false");
  find.hits = []; find.at = -1; find.index = null;
  if (window.Highlight && CSS.highlights) { CSS.highlights.delete("find"); CSS.highlights.delete("find-at"); }
}

$("btn-find").onclick = () => ($("findbar").hidden ? openFind() : closeFind());
$("find-q").addEventListener("input", () => findRun(true));
$("find-q").addEventListener("keydown", (e) => {
  if (e.key === "Enter") { e.preventDefault(); stepFind(e.shiftKey ? -1 : 1); }
  else if (e.key === "Escape") closeFind();
});
$("find-prev").onclick = () => stepFind(-1);
$("find-next").onclick = () => stepFind(1);
$("find-close").onclick = closeFind;
""", "find")
once("""  $("toc-panel").classList.remove("open");   // on a phone, get out of the way
""", """  setToc(false);                             // on a phone, get out of the way
""", "toc pick")
once("""    setFlag(btn, "hidden", true);
    panel.classList.remove("open");
    return;
""", """    setFlag(btn, "hidden", true);
    if (panel.classList.contains("open")) setToc(false);
    return;
""", "toc off")
once("""$("btn-giveup").onclick = giveUp;
""", """// On a phone it sits among buttons pressed all race long, and there is no way
// back from it, so there it asks first.
$("btn-giveup").onclick = () => { if (!PHONE.matches || confirm("Give up on this race?")) giveUp(); };
""", "give up asks")
once("""    setHTML(btn, '<span class="ico">👁</span><span class="lbl">Reveal target?</span>' +
""", """    setHTML(btn, '<span class="ico">👁</span><span class="lbl">Reveal<span class="wide-only"> target?</span></span>' +
""", "reveal label")
once("""  const left = Math.max(gutter, Math.min(b.right - w, window.innerWidth - w - gutter));
  el.style.left = left + "px";
  el.style.top = b.bottom + "px";
""", """  // The dock is padding on the page: along the bottom the Tip goes over it,
  // and down the side the Tip stops short of it.
  const edge = window.innerWidth - parseFloat(getComputedStyle($("app")).paddingRight);
  const left = Math.max(gutter, Math.min(b.right - w, edge - w - gutter));
  const up = b.bottom + el.offsetHeight > window.innerHeight;
  el.classList.toggle("up", up);
  el.style.left = left + "px";
  el.style.top = (up ? b.top - el.offsetHeight - gutter : b.bottom) + "px";
""", "tip place")

# ---------------------------------------------------------------- drawers, the theme switch, Back
once("""function setDrawer(open) {
  $("side").classList.toggle("open", open);
  setFlag($("scrim"), "hidden", !open);
}
$("btn-menu").onclick = () => setDrawer(!$("side").classList.contains("open"));
$("btn-toc").onclick = () => $("toc-panel").classList.toggle("open");
$("scrim").onclick = () => setDrawer(false);
// Widening past the breakpoint puts the sidebar back for good.
window.addEventListener("resize", () => {
  if (window.innerWidth > 760) setDrawer(false);
});
""", """//    Contents is the same thing from below, and only one of the two is open.
function slide(panel, button, open) {
  $(panel).classList.toggle("open", open);
  $(button).setAttribute("aria-expanded", String(open));
  setFlag($("scrim"), "hidden", !$("side").classList.contains("open") && !$("toc-panel").classList.contains("open"));
}
function setDrawer(open) {
  if (open) setToc(false);
  slide("side", "btn-menu", open);
}
function setToc(open) {
  if (open) setDrawer(false);
  slide("toc-panel", "btn-toc", open);
}
$("btn-menu").onclick = () => setDrawer(!$("side").classList.contains("open"));
$("btn-toc").onclick = () => setToc(!$("toc-panel").classList.contains("open"));
$("scrim").onclick = () => { setDrawer(false); setToc(false); };

// One theme switch, wherever there is room for it. Crossing the breakpoint
// also puts the sidebar back for good.
function placeForScreen() {
  if (PHONE.matches) $("theme-sec").append($("theme"));
  else { $("dock").prepend($("theme")); setDrawer(false); setToc(false); }
}
PHONE.addEventListener("change", placeForScreen);
placeForScreen();

/* A phone's Back is a swipe in from the edge of the screen, which is easy to do
   by accident while reading and would leave the race for whatever page came
   before it. So a race on a phone keeps a step of its own in the history, and
   Back closes what is open, or goes back a page if the race allows that. */
function holdBack() {
  if (PHONE.matches && S.running && !(history.state && history.state.race)) history.pushState({ race: true }, "");
}
window.addEventListener("popstate", () => {
  if (!PHONE.matches) return;
  if (!S.running) { if (stageMode === "hub") setStage("lobby"); return; }
  holdBack();
  if (!$("peek-scrim").hidden) closePeek();
  else if (!$("vote-scrim").hidden) closeVote();
  else if (!$("scrim").hidden) { setDrawer(false); setToc(false); }
  else if (!$("findbar").hidden) closeFind();
  else if ($("btn-back").hidden) toast("No going back in this race");
  else if (!$("btn-back").disabled) $("btn-back").click();
});
""", "drawers")
once("""  try { localStorage.setItem("wr_theme", theme); } catch (e) { /* ignore */ }
""", """  // The phone's own bars follow, so the page doesn't end in a stripe.
  document.querySelector('meta[name="theme-color"]').content = getComputedStyle(document.body).getPropertyValue("--bg-2").trim();
  try { localStorage.setItem("wr_theme", theme); } catch (e) { /* ignore */ }
""", "theme colour")
once("""function setStage(mode) {
  stageMode = mode;
""", """function setStage(mode) {
  stageMode = mode;
  document.body.dataset.stage = mode;
  if (mode !== "race" && !$("findbar").hidden) closeFind();
""", "stage on the body")
once("""    setStage("race");
    renderCrumbs(); updateHud();
    await navigate(""", """    setStage("race");
    holdBack(); keepAwake();
    renderCrumbs(); updateHud();
    await navigate(""", "resume")
once("""  S.running = true;
  S.startedAt = performance.now();

""", """  S.running = true;
  S.startedAt = performance.now();
  holdBack(); keepAwake();

""", "start")

# ---------------------------------------------------------------- dialogs without a keyboard in the way
once("""  if (!want) { openNamePicker(""", """  if (!want) { if (!picker.open) openNamePicker(""", "keep what is being typed")
once("""  setTimeout(() => input.focus(), 30);
""", """  // On a phone this would throw the keyboard over the suggestion and Play.
  if (!PHONE.matches) setTimeout(() => input.focus(), 30);
""", "name focus")
once("""  setTimeout(() => startIn.focus(), 40);
""", """  if (!PHONE.matches) setTimeout(() => startIn.focus(), 40);   // or the keyboard covers half the setup
""", "setup focus")
once("""    const room = box.getBoundingClientRect().bottom - input.getBoundingClientRect().bottom;
""", """    // A phone's keyboard covers the page rather than shrinking it.
    const seen = window.visualViewport ? visualViewport.offsetTop + visualViewport.height : Infinity;
    const room = Math.min(box.getBoundingClientRect().bottom, seen) - input.getBoundingClientRect().bottom;
""", "typeahead room")
once("""  input.addEventListener("blur", () => setTimeout(close, 120));
""", """  input.addEventListener("blur", () => setTimeout(close, 120));

  // Once the keyboard is up, bring the field to the top, so that the
  // suggestions open in what is left rather than behind it.
  input.addEventListener("focus", () => {
    if (PHONE.matches) setTimeout(() => {
      if (document.activeElement === input) input.closest(".field").scrollIntoView({ block: "start", behavior: "smooth" });
    }, 300);
  });
""", "typeahead focus")
once("""    '<button class="primary" id="c-go">Start race</button>' +
    "</div>" +
    '<div id="c-anyway" class="tiny" style="text-align:center;margin-top:var(--s-3)" hidden></div>' +
""", """    '<button class="primary" id="c-go">Start race</button>' +
    '<div id="c-anyway" class="tiny" hidden></div>' +
    "</div>" +
""", "start anyway")
once("""  .actions { display: flex; gap: var(--s-3); margin-top: var(--s-6); }
""", """  .actions { display: flex; flex-wrap: wrap; gap: var(--s-3); margin-top: var(--s-6); }
""", "actions wrap")
once("""        ? '<div class="note warn cd-warn">Find is off this race — if your find bar is ' +
          "open, press <b>Esc</b> now to close it</div>"
        : "") +
""", """        ? '<div class="note warn cd-warn">Find is off this race<span class="wide-only"> — if your find bar is ' +
          "open, press <b>Esc</b> now to close it</span></div>"
        : "") +
      '<div class="ph-only cd-rules">' + $("rules").innerHTML + "</div>" +
""", "countdown rules")
once("""    // clipboard needs a secure context; selecting it is the next best thing
    $("share-url").select();
    toast("Press Ctrl+C to copy");
""", """    // clipboard needs a secure context, which a game on the network rarely
    // is; the old way of copying a selection has no such rule
    $("share-url").select();
    toast(document.execCommand("copy") ? "Link copied" : "Press Ctrl+C to copy");
""", "copy")

# ---------------------------------------------------------------- the timeline under a finger
once("""  chart.addEventListener("pointerleave", () => { hover = null; highlight(); });
""", """  chart.addEventListener("pointerleave", (e) => { if (e.pointerType === "mouse") { hover = null; highlight(); } });
  // A finger covers a dot several times over and has no hover to lose, so a tap
  // picks the nearest one and its label stays up until the next tap.
  chart.addEventListener("click", (e) => {
    if (e.pointerType === "mouse") return;
    let best = null, near = 28;             // about half a fingertip
    for (const dot of svgHost.querySelectorAll(".tl-dot")) {
      const r = dot.getBoundingClientRect();
      const d = Math.hypot(r.left + r.width / 2 - e.clientX, r.top + r.height / 2 - e.clientY);
      if (d < near) { near = d; best = dot; }
    }
    hover = best && best.dataset.id !== hover ? best.dataset.id : null;
    highlight();
  });
""", "timeline tap")
once("""  svgHost.addEventListener("pointerover", (e) => {
    const el""", """  svgHost.addEventListener("pointerover", (e) => {
    if (e.pointerType !== "mouse") return;
    const el""", "timeline over")
once("""  svgHost.addEventListener("pointerout", (e) => {
    const from""", """  svgHost.addEventListener("pointerout", (e) => {
    if (e.pointerType !== "mouse") return;
    const from""", "timeline out")

# ---------------------------------------------------------------- staying connected
once("""let stream = null, streamFails = 0;

function startLive() {
  conn.named = false;         // a different game won't know us yet
""", """let stream = null, streamFails = 0, streamRetry = 0;

function startLive() {
  clearTimeout(streamRetry);
  conn.named = false;         // a different game won't know us yet
  let first = true;
""", "retry timer")
once("""    streamFails = 0;
    hideLostBanner();
    try { renderSnapshot(JSON.parse(ev.data)); } catch (e) { /* ignore a bad frame */ }
""", """    streamFails = 0;
    hideLostBanner();
    const off = $("offline-overlay");
    if (off) off.remove();
    try {
      const snap = JSON.parse(ev.data);
      // Whatever was reported while there was nobody to hear it.
      if (first && S.running && snap.race && snap.race.race_id === S.raceId) reportProgress();
      first = false;
      renderSnapshot(snap);
    } catch (e) { /* ignore a bad frame */ }
""", "back on")
once("""    // A brief blip just reconnects; a game that has genuinely gone away
    // shouldn't leave you staring at a frozen lobby forever.
    if (streamFails >= 5) {
      showOffline("down");
      return;
    }
    if (streamFails >= 3) showLostBanner();
    setTimeout(startLive, Math.min(1200 * streamFails, 5000));
  };
""", """    // A brief blip just reconnects; a game that has genuinely gone away
    // shouldn't leave you staring at a frozen lobby forever. It keeps trying
    // underneath, because a phone that lost the Wi-Fi gets it back by itself.
    if (streamFails >= 5) {
      hideLostBanner();
      if (!$("offline-overlay")) showOffline("down");
    } else if (streamFails >= 3) showLostBanner();
    streamRetry = setTimeout(startLive, Math.min(1200 * streamFails, 5000));
  };
""", "keep trying")
once("""function showLostBanner() {
""", """/* A locked phone, or one that has been in another app, comes back holding a
   connection that is dead and hasn't noticed: no error, and no news either. So
   coming back starts a new one, rather than leaving a frozen race on screen. */
let hiddenAt = 0;
function wake() {
  if (!S.snap) return;                      // never got in; the door is boot's job
  streamFails = 0;
  startLive();
  if (S.running) keepAwake();
}
document.addEventListener("visibilitychange", () => {
  if (document.hidden) hiddenAt = Date.now();
  else if (Date.now() - hiddenAt > 2000 || !stream) wake();
});
window.addEventListener("online", wake);
window.addEventListener("pageshow", (e) => { if (e.persisted) wake(); });

/* Reading is not touching, and a phone that dims halfway through an article
   costs its owner seconds a laptop never does. Browsers only allow this over
   https, so on a plain address on the network the phone's own setting stands. */
let awake = null;
async function keepAwake() {
  try {
    if (!PHONE.matches || !navigator.wakeLock || (awake && !awake.released)) return;
    awake = await navigator.wakeLock.request("screen");
    if (!S.running) letSleep();
  } catch (e) { /* low battery, or not allowed: nothing to be done */ }
}
function letSleep() {
  if (awake) awake.release().catch(() => {});
  awake = null;
}

function showLostBanner() {
""", "wake")
once("""function openHub(tab) {
""", """function openHub(tab) {
  letSleep();
""", "let sleep")

path.write_bytes((s.replace("\n", "\r\n") if "\r\n" in raw else s).encode("utf-8"))
print("ui.html: phone layout in")
