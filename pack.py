#!/usr/bin/env python3
"""Packs what make-ttf.py made: pack.py <made> <out> makes a zip file for each family, with its license, and one with all of them."""
import pathlib
import sys
import zipfile

from fontTools.ttLib import TTFont

HERE = pathlib.Path(__file__).resolve().parent
# Families in one license file
SAME = {"IBMPlex": "IBMPlex", "Liberation": "LiberationFonts", "DejaVu": "DejaVu", "Noto": "Noto"}

ABOUT = """{name}: letters in whole pixels, made from {original} by https://github.com/byo-os/tuned-fonts. This isn't the original font, and
those who made that have nothing to do with it.

Each file is for one size, which is in its name, and only looks right at that and at whole multiples of it: “{name} 13px” at 13, 26 or 39
pixels. On a screen with 96 dots per inch, 12 pixels are 9 points, and 16 are 12. Turn smooth edges off if there are any.

LICENSE.txt is the license of the original, which these have, too. If you pass them on, pass it on with them.
"""


def main():
    made, out = map(pathlib.Path, sys.argv[1:])
    lines = (HERE / "names.txt").read_text().splitlines()
    called = dict(line.split(None, 1) for line in lines if line.strip() and not line.startswith("#"))
    keys = sorted({p.name.split("-")[0] for p in (HERE / "tuned").glob("*-*.yaff")} - {"marks"})
    folders = {folder.name: folder for folder in made.iterdir()}
    with zipfile.ZipFile(out / "all-tuned-fonts.zip", "w", zipfile.ZIP_DEFLATED) as everything:
        for key in keys:
            folder = None
            name = called.get(key)
            if name:
                folder = folders.pop(name.replace(" ", ""))
            else:
                folder = folders.pop(f"Tuned{key}")
            fonts = sorted(folder.glob("*.ttf"))
            first = TTFont(fonts[0], lazy=True)["name"]
            name = name or (first.getDebugName(16) or first.getDebugName(1)).rsplit(" ", 1)[0]
            original = first.getDebugName(10).split("made from ")[1].split(" by github")[0]
            file = next((text for start, text in SAME.items() if key.startswith(start)), key)
            texts = {
                "LICENSE.txt": (HERE / "licenses" / f"{file}.txt").read_text(),
                "README.txt": ABOUT.format(name=name, original=original),
            }
            with zipfile.ZipFile(out / f"{folder.name}.zip", "w", zipfile.ZIP_DEFLATED) as one:
                for archive in (one, everything):
                    for font in fonts:
                        archive.write(font, f"{folder.name}/{font.name}")
                    for title, text in texts.items():
                        archive.writestr(f"{folder.name}/{title}", text)
            print(f"{name}: {len(fonts)} fonts from {original}")
    if folders:
        sys.exit(f"Nobody knows what these are: {', '.join(folders)}")


if __name__ == "__main__":
    main()
