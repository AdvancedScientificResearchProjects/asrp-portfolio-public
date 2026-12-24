#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Advanced Scientific Research Projects LLC
"""Extract the letter outlines used by the drawings into tools/theme/type.json. Needed only to change the font or the set of characters.

    pip install uharfbuzz && python3 tools/build_type.py SofiaSansSemiCondensed[wght].ttf
"""
import json
import sys
from pathlib import Path

import uharfbuzz as hb

CHARS = (" !#%&'()*+,-./0123456789:;?@«»·—–×" + "".join(map(chr, range(65, 91))) + "".join(map(chr, range(97, 123)))
         + "".join(map(chr, range(0x410, 0x450))) + "Ёё")
out = {"font": "Sofia Sans Semi Condensed, SIL OFL 1.1, see OFL-SofiaSans.txt", "upem": 0, "weights": {}}
face = hb.Face(hb.Blob.from_file_path(sys.argv[1]))
out["upem"] = face.upem
for weight in (400, 600, 700):
    font = hb.Font(face)
    font.set_variations({"wght": weight})

    def shape(s):
        b = hb.Buffer()
        b.add_str(s)
        b.guess_segment_properties()
        b.language = "ru"  # Russian letterforms: the default ones of this font are Bulgarian
        hb.shape(font, b, {"kern": True, "liga": False})
        return b

    glyphs = {}
    for c in CHARS:
        b, d = shape(c), []
        f = hb.DrawFuncs()
        f.set_move_to_func(lambda x, y, u: d.append(f"M{round(x)} {round(y)}"))
        f.set_line_to_func(lambda x, y, u: d.append(f"L{round(x)} {round(y)}"))
        f.set_quadratic_to_func(lambda a, b, x, y, u: d.append(f"Q{round(a)} {round(b)} {round(x)} {round(y)}"))
        f.set_cubic_to_func(lambda a, b, c, e, x, y, u: d.append(f"C{round(a)} {round(b)} {round(c)} {round(e)} {round(x)} {round(y)}"))
        f.set_close_path_func(lambda u: d.append("Z"))
        font.draw_glyph(b.glyph_infos[0].codepoint, f)
        glyphs[c] = [b.glyph_positions[0].x_advance, "".join(d)]
    kern = {}
    for a in CHARS:
        for c in CHARS:
            k = sum(p.x_advance for p in shape(a + c).glyph_positions) - glyphs[a][0] - glyphs[c][0]
            if abs(k) >= face.upem / 100:
                kern[a + c] = k
    out["weights"][str(weight)] = {"glyphs": glyphs, "kern": kern}
path = Path(__file__).with_name("theme") / "type.json"
path.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
print(path, path.stat().st_size // 1024, "KB")
