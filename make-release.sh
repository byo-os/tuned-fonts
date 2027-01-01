#!/bin/bash
# Makes the fonts of a release: all families, weights and sizes that there are files for, and a zip file for each family.
#
#   ./make-release.sh <checkout of byo-os> [out]
#
# LETTERS can be the program `letters`, if it is built, and JOBS how many fonts are made at once.
#
# Needs Ubuntu 24.04, where most of the originals are packages, and what make-ttf.py needs. Nothing gets installed. What others have made
# is in originals.txt, with a checksum, as the letters were drawn for exactly these versions.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
byo=$(cd "$1" && pwd)
mkdir -p "${2:-$here/out}"
out=$(cd "${2:-$here/out}" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

letters=${LETTERS:-}
if [ -z "$letters" ]; then
  (cd "$byo" && cargo build -p byo-compositor --example letters)
  letters=${CARGO_TARGET_DIR:-$byo/target}/debug/examples/letters
fi

cd "$work"
# package, checksum, files
grep -v '^#' "$here/originals.txt" | while read -r package sum files; do
  if [ "$package" = byo-os ]; then
    for file in $files; do echo "$byo/assets/fonts/$file"; done
    continue
  fi
  mkdir "$package"
  (cd "$package" && apt-get -o APT::Sandbox::User=root download "$package" >/dev/null)
  echo "$sum  $(echo "$package"/*.deb)" | sha256sum -c --quiet - >&2
  dpkg-deb --fsys-tarfile "$package"/*.deb | tar -x --no-same-owner -C "$package" --wildcards '*.[ot]tf'
  for file in $files; do find "$work/$package" -name "$file" -type f | head -1; done
done >fonts
xargs -d '\n' -P "${JOBS:-$(nproc)}" -n 1 python3 "$here/make-ttf.py" --letters "$letters" --out "$work/made" <fonts >list
# Nothing may be missing.
wanted=$(find "$here/tuned" -maxdepth 1 -name '*-*.yaff' ! -name 'marks-*' | wc -l)
if [ "$(wc -l <list)" != "$wanted" ]; then
  echo "There are $(wc -l <list) fonts instead of $wanted" >&2
  exit 1
fi
python3 "$here/pack.py" "$work/made" "$out"
