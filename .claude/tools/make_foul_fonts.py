# -*- coding: utf-8 -*-
"""Make foul-fonts.css: the ten fonts behind Foul play's Strange font card.

They come with the game because a phone has none of the famous bad ones. Each
is cut down to the letters of English and Czech, which is most of its size, and
put into one stylesheet that a browser fetches only when a race has cards in it.
A letter a font doesn't have falls back to the ordinary one, which does no harm.

All ten are free to pass on: Special Elite and Homemade Apple under the Apache
License 2.0, the rest under the SIL Open Font License 1.1.
"""
import base64
import os
import re
import urllib.parse
import urllib.request

FONTS = ["Comic Neue:wght@700", "UnifrakturMaguntia", "Press Start 2P", "Creepster", "Nosifer",
         "Bungee Shade", "Monoton", "Homemade Apple", "Special Elite", "Ewert"]
TEXT = "".join(map(chr, range(33, 127))) + "áčďéěíňóřšťúůýžÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ–—’“”„"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "foul-fonts.css")


def get(url):
    # Asked as a current browser, or the answer is in an older, bigger format.
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 AppleWebKit/537.36 Chrome/124 Safari/537.36"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


out = ["/* The fonts of Foul play's Strange font card, made by .claude/tools/make_foul_fonts.py.\n"
       "   Special Elite and Homemade Apple: Apache License 2.0. The others: SIL Open Font License 1.1. */"]
for font in FONTS:
    css = get("https://fonts.googleapis.com/css2?" + urllib.parse.urlencode({"family": font, "text": TEXT})).decode()
    name = font.split(":")[0]
    urls = re.findall(r"url\((https://fonts\.gstatic\.com/[^)]+)\) format\('woff2'\)", css)
    assert len(urls) == 1, (name, len(urls), css[:300])
    data = get(urls[0])
    assert data[:4] == b"wOF2", name
    out.append("@font-face{font-family:'%s';font-display:swap;src:url(data:font/woff2;base64,%s) format('woff2')}"
               % (name, base64.b64encode(data).decode()))
    print("%-20s %6d bytes" % (name, len(data)))
with open(OUT, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(out) + "\n")
print("foul-fonts.css", os.path.getsize(OUT))
