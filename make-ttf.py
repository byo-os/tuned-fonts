#!/usr/bin/env python3
"""Makes TrueType fonts of letters in whole pixels, for use anywhere.

    pip install fonttools
    ./make-ttf.py --byo-os ../byo-os Inter.ttf                  all weights and sizes that there are files for in tuned/
    ./make-ttf.py --byo-os ../byo-os Inter.ttf --weights 400,700 --sizes 12,13
    ./make-ttf.py --letters path/to/letters Inter.ttf           with that program, if it is already built

The letters come from `letters export` of BYO/OS (system/compositor/examples/letters.rs), so they are what its compositor draws on screens with few
colors: outlines that are made into pixels by it, with everything in tuned/ on top, and the same space between two letters, as kerning.

Each font is for one size, which is in its name, and only looks right at that and at whole multiples of it, without smooth edges.
Chinese, Japanese and Korean aren't in there, as tuned/pixels has fonts of these.
"""
import argparse
import json
import os
import pathlib
import re
import subprocess
import sys

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable

HERE = pathlib.Path(__file__).resolve().parent
PIXEL = 64
OFL = "This Font Software is licensed under the SIL Open Font License, Version 1.1. https://openfontlicense.org"
WEIGHTS = {100: "Thin", 200: "ExtraLight", 300: "Light", 400: "Regular", 500: "Medium", 600: "SemiBold", 700: "Bold", 800: "ExtraBold", 900: "Black"}


def outlines(rows):
    """The edges around all pixels, as lists of corners: clockwise around ink and the other way around holes, with y going down"""
    on = {(x, y) for y, row in enumerate(rows) for x, sign in enumerate(row) if sign == "@"}
    edges = {}
    for x, y in on:
        for beside, start, end in (
            ((x, y - 1), (x, y), (x + 1, y)),
            ((x + 1, y), (x + 1, y), (x + 1, y + 1)),
            ((x, y + 1), (x + 1, y + 1), (x, y + 1)),
            ((x - 1, y), (x, y + 1), (x, y)),
        ):
            if beside not in on:
                edges.setdefault(start, []).append(end)
    found = []
    while edges:
        start = min(edges)
        path, at, way = [], start, None
        while True:
            ends = edges[at]
            # Where only corners of two pixels touch, turn right, so that each keeps an outline of its own.
            right = way and (at[0] - way[1], at[1] + way[0])
            end = right if right in ends else ends[0]
            ends.remove(end)
            if not ends:
                del edges[at]
            new = (end[0] - at[0], end[1] - at[1])
            if new != way:
                path.append(at)
            at, way = end, new
            if at == start:
                break
        found.append(path)
    return found


def glyph(letter):
    pen = TTGlyphPen(None)
    for path in outlines(letter["rows"]):
        points = [((x + letter["left"]) * PIXEL, -(y + letter["top"]) * PIXEL) for x, y in path]
        pen.moveTo(points[0])
        for point in points[1:]:
            pen.lineTo(point)
        pen.closePath()
    return pen.glyph()


def reserved(text):
    """Names that a license keeps for the original"""
    found = re.findall(r"Reserved Font Names?:?\s+([^\n.]*)", text, re.I)
    names = []
    for part in found:
        part = re.split(r"\s(?:All Rights|Copyright|is a)\b", part)[0]
        names += re.findall(r"[\"'“‘]([^\"'”’]+)[\"'”’]", part) or [part.strip()]
    return [n for n in names if n and "<" not in n]


def names_here():
    lines = (HERE / "names.txt").read_text().splitlines()
    return dict(line.split(None, 1) for line in lines if line.strip() and not line.startswith("#"))


def text_of(font, *ids):
    """The first of these names that there is"""
    return next((text for i in ids if (text := font["name"].getDebugName(i))), "")


def build(data, source, name, style, weight, is_italic, out):
    size = data["size"]
    order, cmap, glyphs, metrics = [".notdef"], {}, {}, {}
    box = TTGlyphPen(None)
    side, top = size // 2 * PIXEL, size * 2 // 3 * PIXEL
    for points in (
        [(0, 0), (0, top), (side, top), (side, 0)],
        [(PIXEL, PIXEL), (side - PIXEL, PIXEL), (side - PIXEL, top - PIXEL), (PIXEL, top - PIXEL)],
    ):
        box.moveTo(points[0])
        for point in points[1:]:
            box.lineTo(point)
        box.closePath()
    glyphs[".notdef"], metrics[".notdef"] = box.glyph(), (side + PIXEL, 0)
    for letter in data["letters"]:
        known = f"uni{letter['c']:04X}"
        order.append(known)
        cmap[letter["c"]] = known
        glyphs[known] = glyph(letter)
        metrics[known] = (max(letter["wide"], 0) * PIXEL, letter["left"] * PIXEL)

    # Rows that are higher or lower than the font says would be cut off by some programs.
    tops = [-letter["top"] for letter in data["letters"] if letter["rows"]]
    lows = [-letter["top"] - len(letter["rows"]) for letter in data["letters"] if letter["rows"]]
    ascent, descent = data["ascent"] * PIXEL, data["descent"] * PIXEL
    builder = FontBuilder(size * PIXEL, isTTF=True)
    builder.setupGlyphOrder(order)
    builder.setupCharacterMap(cmap)
    builder.setupGlyf(glyphs)
    builder.setupHorizontalMetrics(metrics)
    builder.setupHorizontalHeader(ascent=ascent, descent=descent, lineGap=data["gap"] * PIXEL)
    family = f"{name} {size}px"
    full = f"{family} {style}"
    is_plain = style in ("Regular", "Italic", "Bold", "Bold Italic")
    records = {
        "copyright": text_of(source, 0),
        # Old programs only know four styles for a family.
        "familyName": family if is_plain else f"{family} {style.replace(' Italic', '')}",
        "styleName": style if is_plain else ("Italic" if is_italic else "Regular"),
        "uniqueFontIdentifier": full,
        "fullName": full,
        "version": "Version 1.000",
        "psName": re.sub(r"[^A-Za-z0-9-]", "", f"{family}-{style}"),
        "description": f"Letters in whole pixels for a size of {size} pixels, made from {text_of(source, 16, 1)} by github.com/byo-os/tuned-fonts. Not the original font.",
        "licenseDescription": OFL if "OFL" in text_of(source, 14) + text_of(source, 0) else text_of(source, 13),
        "licenseInfoURL": text_of(source, 14),
    }
    if not is_plain:
        records |= {"typographicFamily": family, "typographicSubfamily": style}
    builder.setupNameTable({key: value for key, value in records.items() if value})
    is_bold = weight == 700
    selection = (1 if is_italic else 0) | (32 if is_bold else 0)
    builder.setupOS2(
        usWeightClass=weight,
        sTypoAscender=ascent,
        sTypoDescender=descent,
        sTypoLineGap=data["gap"] * PIXEL,
        usWinAscent=max(ascent, max(tops) * PIXEL),
        usWinDescent=max(-descent, -min(lows) * PIXEL),
        fsSelection=selection or 64,
        fsType=0,
    )
    wide = {metrics[cmap[ord(c)]][0] for c in "iW" if ord(c) in cmap}
    builder.setupPost(isFixedPitch=int(len(wide) == 1), italicAngle=source["post"].italicAngle)
    builder.font["head"].macStyle = int(is_bold) | (2 if is_italic else 0)
    builder.font["head"].lowestRecPPEM = size
    # No smooth edges, if the program asks the font
    gasp = builder.font["gasp"] = newTable("gasp")
    gasp.version, gasp.gaspRange = 1, {0xFFFF: 0}
    pairs = [(a, b, by) for a, b, by in data["pairs"] if a in cmap and b in cmap]
    if pairs:
        lines = (f"  pos {cmap[a]} {cmap[b]} {by * PIXEL};" for a, b, by in pairs)
        rules = "languagesystem DFLT dflt;\nlanguagesystem latn dflt;\nlanguagesystem grek dflt;\nlanguagesystem cyrl dflt;\n"
        addOpenTypeFeaturesFromString(builder.font, rules + "feature kern {\n" + "\n".join(lines) + "\n} kern;\n")
    out.parent.mkdir(parents=True, exist_ok=True)
    builder.save(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("fonts", nargs="+", type=pathlib.Path, help="the original fonts, as .ttf or .otf")
    parser.add_argument("--byo-os", type=pathlib.Path, help="a checkout of BYO/OS, to build `letters` from")
    parser.add_argument("--letters", type=pathlib.Path, help="the program `letters`, if it is built")
    parser.add_argument("--weights", help="such as 400,700. Without this, those that there are files for")
    parser.add_argument("--sizes", help="in pixels, such as 12,13. Without this, those that there are files for")
    parser.add_argument("--name", help="what it is called, instead of what names.txt says")
    parser.add_argument("--out", type=pathlib.Path, default=HERE / "out")
    asked = parser.parse_args()
    letters = asked.letters
    if not letters:
        if not asked.byo_os:
            parser.error("it needs --byo-os or --letters")
        subprocess.run(["cargo", "build", "-p", "byo-compositor", "--example", "letters"], cwd=asked.byo_os, check=True)
        target = pathlib.Path(os.environ.get("CARGO_TARGET_DIR", "target"))
        letters = asked.byo_os / target / "debug/examples/letters"
    letters = letters.resolve()
    numbers = lambda text: [int(part) for part in text.split(",")]
    called = names_here()
    for path in asked.fonts:
        source = TTFont(path)
        family = text_of(source, 16, 1)
        # Names of weights that old programs need in the family
        plain = re.sub(r" (Thin|ExtraLight|Light|Medium|SemiBold|ExtraBold|Black)$", "", family)
        key = plain.replace(" ", "")
        name = asked.name or called.get(key, f"Tuned {plain}")
        texts = [text_of(source, 0), text_of(source, 7), text_of(source, 13)]
        licenses = HERE / "licenses"
        texts += [p.read_text() for p in licenses.glob("*.txt") if key.startswith(p.stem.removesuffix("Fonts"))]
        taken = [n for n in reserved("\n".join(texts)) if n.lower().replace(" ", "") in name.lower().replace(" ", "")]
        if taken:
            sys.exit(f"{path.name}: its license reserves the name {taken[0]}, so this needs another one, with --name or in names.txt")
        is_italic = bool(source["head"].macStyle & 2) or bool(source["OS/2"].fsSelection & 1)
        sizes_of = {}
        for file in (HERE / "tuned").glob(f"{key}-*.yaff"):
            parts = file.stem.split("-")[1:]
            if ("italic" in parts) == is_italic:
                sizes_of.setdefault(int(parts[0]), set()).add(int(parts[-1]))
        own = source["OS/2"].usWeightClass
        if "fvar" in source:
            axis = next((a for a in source["fvar"].axes if a.axisTag == "wght"), None)
            possible = (axis.minValue, axis.maxValue) if axis else (own, own)
        else:
            possible = (own, own)
        weights = numbers(asked.weights) if asked.weights else sorted(w for w in sizes_of if possible[0] <= w <= possible[1])
        for weight in weights or [own]:
            if not possible[0] <= weight <= possible[1]:
                sys.exit(f"{path.name} doesn't have the weight {weight}")
            sizes = numbers(asked.sizes) if asked.sizes else sorted(sizes_of.get(weight, {11, 12, 13, 14, 16}))
            for size in sizes:
                env = os.environ | {"BYO_TUNED": str(HERE / "tuned")}
                run = subprocess.run([letters, "export", path, str(weight), str(size)], env=env, check=True, stdout=subprocess.PIPE)
                style = WEIGHTS.get(weight, str(weight))
                if is_italic:
                    style = "Italic" if weight == 400 else f"{style} Italic"
                file = asked.out / name.replace(" ", "") / f"{name.replace(' ', '')}-{size}px-{style.replace(' ', '')}.ttf"
                build(json.loads(run.stdout), source, name, style, weight, is_italic, file)
                print(file)


if __name__ == "__main__":
    main()
