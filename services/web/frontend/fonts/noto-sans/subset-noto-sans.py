#!/usr/bin/env python3
"""Split the Noto Sans woff2 files into unicode-range slices.

The full Latin-Greek-Cyrillic builds are ~280KB each; pages that only paint
latin text still download all of it. Splitting each face into a small latin
slice plus latin-ext and greek/cyrillic remainder slices (declared with
disjoint unicode-range in noto-sans.css) lets the browser fetch only the
slices a page actually renders, without losing any glyph coverage.

Requires: pip install fonttools brotli
Run from this directory: python3 subset-noto-sans.py
Regenerates *-Latin, *-LatinExt and *-Rest woff2 files and prints the
unicode-range values to declare for the Rest slice.
"""

import os
from fontTools.ttLib import TTFont
from fontTools.subset import Subsetter, Options

FACES = [
    'NotoSans-Regular',
    'NotoSans-Italic',
    'NotoSans-Medium',
    'NotoSans-MediumItalic',
    'NotoSans-SemiBold',
    'NotoSans-SemiBoldItalic',
]

# Google Fonts' standard latin and latin-ext ranges.
LATIN = (
    'U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,'
    'U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,'
    'U+2212,U+2215,U+FEFF,U+FFFD'
)
LATIN_EXT = (
    'U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,'
    'U+1D00-1DBF,U+1E00-1EFF,U+20A0-20AB,U+20AD-20C0,U+2113,'
    'U+2C60-2C7F,U+A720-A7FF'
)


def parse_ranges(spec):
    out = set()
    for part in spec.split(','):
        part = part.strip().removeprefix('U+')
        if '-' in part:
            lo, hi = part.split('-')
            out.update(range(int(lo, 16), int(hi, 16) + 1))
        else:
            out.add(int(part, 16))
    return out


def to_ranges(codepoints):
    cps = sorted(codepoints)
    ranges = []
    start = prev = cps[0]
    for cp in cps[1:]:
        if cp == prev + 1:
            prev = cp
            continue
        ranges.append((start, prev))
        start = prev = cp
    ranges.append((start, prev))
    return ','.join(
        f'U+{a:04X}' if a == b else f'U+{a:04X}-{b:04X}' for a, b in ranges
    )


def subset(face, suffix, codepoints):
    font = TTFont(f'{face}.woff2')
    options = Options()
    options.flavor = 'woff2'
    options.layout_features = ['*']
    options.name_IDs = ['*']
    options.notdef_outline = True
    subsetter = Subsetter(options=options)
    subsetter.populate(unicodes=sorted(codepoints))
    subsetter.subset(font)
    out = f'{face}-{suffix}.woff2'
    font.save(out)
    print(f'{out}: {os.path.getsize(out)} bytes')


latin = parse_ranges(LATIN)
latin_ext = parse_ranges(LATIN_EXT) - latin

for face in FACES:
    font = TTFont(f'{face}.woff2')
    cmap = set(font.getBestCmap().keys())
    rest = cmap - latin - latin_ext
    subset(face, 'Latin', latin)
    subset(face, 'LatinExt', latin_ext)
    subset(face, 'Rest', rest)
    if face == FACES[0]:
        print('\nunicode-range for Rest slices:')
        print(to_ranges(rest))
        print()
