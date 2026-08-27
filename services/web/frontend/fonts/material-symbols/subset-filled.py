#!/usr/bin/env python3
"""Subset the filled Material Symbols slice to the icons the product uses.

The full filled slice carries ~3800 icons; the app uses a few hundred at
most. This script scans the web frontend/backend sources for tokens that
match glyph names in the font (over-collection is safe: unused matches only
cost a few bytes each), then subsets the font to those icons plus the
letters/digits ligatures are shaped from.

Requires: pip install fonttools brotli
Run from this directory:
  python3 subset-filled.py
Produces MaterialSymbolsRoundedUsedSlice.woff2, referenced from
material-symbols.css.
"""

import os
import re
import sys

from fontTools.ttLib import TTFont
from fontTools.subset import Subsetter, Options

HERE = os.path.dirname(os.path.abspath(__file__))
WEB_ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SOURCE_ROOTS = ['frontend/js', 'app/views', 'app/src', 'modules']
SOURCE_EXTENSIONS = {'.ts', '.tsx', '.js', '.jsx', '.pug', '.mjs', '.scss'}
SOURCE_FONT = os.path.join(HERE, 'MaterialSymbolsRoundedSlice.woff2')
OUTPUT_FONT = os.path.join(HERE, 'MaterialSymbolsRoundedUsedSlice.woff2')

# The ligature inputs: icon names are shaped from these codepoints.
LIGATURE_ALPHABET = 'abcdefghijklmnopqrstuvwxyz0123456789_'


def collect_used_names(icon_names):
    used = set()
    for root in SOURCE_ROOTS:
        for dirpath, _dirnames, filenames in os.walk(os.path.join(WEB_ROOT, root)):
            if 'node_modules' in dirpath or f'{os.sep}test{os.sep}' in dirpath:
                continue
            for filename in filenames:
                if os.path.splitext(filename)[1] not in SOURCE_EXTENSIONS:
                    continue
                try:
                    with open(
                        os.path.join(dirpath, filename), encoding='utf8', errors='ignore'
                    ) as f:
                        text = f.read()
                except OSError:
                    continue
                used.update(
                    token
                    for token in re.findall(r'[a-z0-9_]+', text)
                    if token in icon_names
                )
    return used


def main():
    font = TTFont(SOURCE_FONT)
    glyph_order = set(font.getGlyphOrder())
    icon_names = {
        name for name in glyph_order if name != '.notdef' and not name.endswith('.fill')
    }
    used = collect_used_names(icon_names)
    if not used:
        sys.exit('no icon usages found; refusing to produce an empty subset')

    keep_glyphs = set()
    for name in used:
        keep_glyphs.add(name)
        if f'{name}.fill' in glyph_order:
            keep_glyphs.add(f'{name}.fill')

    options = Options()
    options.flavor = 'woff2'
    options.layout_features = ['*']
    options.name_IDs = ['*']
    options.notdef_outline = True
    # Without this, the ligature closure over the alphabet retains every
    # icon in the font; we want exactly the glyphs listed below.
    options.layout_closure = False
    subsetter = Subsetter(options=options)
    subsetter.populate(glyphs=sorted(keep_glyphs), text=LIGATURE_ALPHABET)
    subsetter.subset(font)
    font.save(OUTPUT_FONT)
    print(
        f'kept {len(used)} icons -> {OUTPUT_FONT}: {os.path.getsize(OUTPUT_FONT)} bytes '
        f'(from {os.path.getsize(SOURCE_FONT)})'
    )


if __name__ == '__main__':
    main()
