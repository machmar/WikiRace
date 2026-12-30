"""Issue #60: an article's grid of pictures ran out of its box on a desktop.

Wikipedia writes the width of a box of several pictures into the page, one
number for the box and one for each picture, and Astronomy's nine come to more
than the 300px the game gives a picture. The box stopped at 300 and the pictures
did not, so the last column went under the side panel. The phone layout already
dealt with this; the desktop one now does too.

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
    """  .wiki .thumbcaption, .wiki figcaption { font-size: 12.5px;""",
    """  /* A grid of pictures comes with its widths written into the page, often wider
     than the box above. Each row shrinks to fit instead, every picture by the
     same share, so the rows still line up. The row is named in full because
     Wikipedia sends a rule of its own that wraps it, and that one comes later. */
  .wiki .thumbinner { max-width: 100% !important; }
  .wiki .tmulti .multiimageinner .trow { display: flex; flex-wrap: nowrap; }
  .wiki .tmulti .tsingle { min-width: 0; }
  .wiki .tmulti .thumbimage { height: auto !important; }
  .wiki .tmulti .thumbimage img { display: block; }   /* or the line it sits on adds a gap under it */
  .wiki .thumbcaption, .wiki figcaption { font-size: 12.5px;""",
    "the desktop rules",
)

# As specific as the rule above, so that a phone still wraps the row.
once(
    """    .wiki .trow { display: flex; flex-wrap: wrap; }
""",
    """    .wiki .tmulti .multiimageinner .trow { display: flex; flex-wrap: wrap; }
""",
    "the phone's row",
)

# The hint in the Every race search was cut off in any font wider than Segoe UI.
once("Find a page: a start, a target or a stop", "Find a page: start, target or stop", "the search hint")

with open(path, "w", encoding="utf-8", newline="") as f:
    f.write(s)
print("ui.html patched")
