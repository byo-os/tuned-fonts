# Tuned fonts

Letters in whole pixels for 33 popular font families, such as Inter, Roboto and Noto Sans, tuned by hand for small sizes. They are for screens with
few colors, such as e-ink, and for everyone who likes crisp text without smooth edges.

[BYO/OS](https://github.com/byo-os/byo-os) makes letters of whole pixels from any font. Most are good, and what isn't is changed here, without touching the
font: single letters, how wide strokes are, accents, and the space between letters.

| | |
|---|---|
| [`tuned/`](tuned) | What is different from the letters that are made from outlines, mostly for 11 to 16 pixels. [`TUNED.md`](tuned/TUNED.md) says how that works, and how to change or add letters |
| [`tuned/pixels/`](tuned/pixels) | Fonts of pixels for Chinese, Japanese and Korean |
| [`make-ttf.py`](make-ttf.py) | Makes TrueType fonts of them, for use anywhere |
| [`make-release.sh`](make-release.sh) | Makes all of them |
| [`licenses/`](licenses) | The licenses of the fonts |

## TrueType fonts

**[Download them](https://github.com/byo-os/tuned-fonts/releases/latest)**, as a zip file for each family, or all in one.

- Each is for one size, which is in its name: “Tuned Inter 13px” only looks right at 13 pixels, or 26, 39 and so on. In points, that depends on
  the screen: at 96 dots per inch, 12 pixels are 9 points. Turn smooth edges off if there are any.
- They have Latin, Greek and Cyrillic letters, and signs, as far as the original has them.
- There are no ligatures. Words look exactly as in BYO/OS, except for a pixel between some capitals of Open Sans. The space between two of them can be a pixel more or less, as it depends on the letters on
  both sides there.

### Making them

The files in `tuned/` only have what is different. `make-ttf.py` has BYO/OS draw all letters, and makes fonts of that, with the same space between
letters as kerning. It needs the original fonts, `fonttools`, Rust, and a checkout of BYO/OS:

```
git clone https://github.com/byo-os/byo-os
pip install fonttools
./make-ttf.py --byo-os byo-os byo-os/assets/fonts/Inter.ttf --weights 400,700 --sizes 12,13
```

They are then in `out/`. Without `--weights` and `--sizes`, it makes all that there are files for. `make-release.sh` makes those of a release, from the
originals in [`originals.txt`](originals.txt). In other versions of these, letters can be different.

## Licenses

Letters that were copied from a font and changed have the license of that font, as do fonts that `make-ttf.py` makes. Most are under the SIL Open Font
License, and Open Sans, Roboto and Roboto Slab under the Apache License. If you pass them on, add that license.

Some of these licenses reserve the name of the original, so nothing that was changed may have it. [`names.txt`](names.txt) has other names for these, and
`make-ttf.py` refuses those that are reserved.

The scripts are under the MIT or the Apache 2.0 license, as you like.
