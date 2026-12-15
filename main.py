#!/usr/bin/env python3
"""Validator for the inspired-by La Vie Est Belle kitchen perfume.

The recipe is an original blend built only from the public notes:
blackcurrant and pear on top, iris, jasmine and orange blossom in
the heart, praline, vanilla, patchouli and tonka bean at the base.
Every ingredient is weighed in grams, the oils sum to 6.00 g in
24.00 g of perfumer's alcohol (30.00 g at 20%), and the text closes
with mixing, maceration and a patch-test safety note. This program
recomputes the sums from the entry text itself, so a typo in any
amount fails loudly instead of shipping an unmixable recipe.
"""

import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENTRY = HERE / "entry.txt"
OUT = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
CAP = 800
NOTES = ("blackcurrant", "pear", "iris", "jasmine", "orange blossom",
         "praline", "vanilla", "patchouli", "tonka bean")
AMOUNT = re.compile(r"([0-9]+\.[0-9]{2}) g")


def read_entry() -> str:
    raw = ENTRY.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        raise SystemExit("BOM detected; recipes start clean")
    if raw.endswith((b"\n", b"\r")):
        raise SystemExit("no trailing newline; the recipe ends at the period")
    return raw.decode("utf-8")


def audit(text: str) -> list[str]:
    problems = []
    if not 1 <= len(text) <= CAP:
        problems.append(f"{len(text)} chars, cap is {CAP}")
    lowered = text.lower()
    for note in NOTES:
        if note not in lowered:
            problems.append(f"public note missing: {note}")
    positions = [lowered.index(n) for n in NOTES if n in lowered]
    if positions != sorted(positions):
        problems.append("notes must run top, heart, then base")
    amounts = [float(a) for a in AMOUNT.findall(text)]
    # Nine oils, their 6.00 g subtotal, 24.00 g alcohol, 30.00 g total.
    if len(amounts) != 12:
        problems.append(f"expected 12 gram amounts, found {len(amounts)}")
    else:
        oils, subtotal, alcohol, total = amounts[:9], amounts[9], amounts[10], amounts[11]
        if abs(sum(oils) - subtotal) > 0.005:
            problems.append(f"oils sum to {sum(oils):.2f} g, not {subtotal:.2f} g")
        if abs(subtotal + alcohol - total) > 0.005:
            problems.append("oils plus alcohol must equal the batch total")
        if abs(subtotal / total - 0.20) > 0.005:
            problems.append("fragrance load must stay at 20%")
        if min(oils) < 0.10:
            problems.append("every oil must be weighable on a kitchen scale")
    for step in ("shake", "macerate 14 days", "decant"):
        if step not in lowered:
            problems.append(f"missing step: {step}")
    if "patch test" not in lowered or "24 hours" not in lowered:
        problems.append("the patch-test safety note is mandatory")
    if "inspired-by" not in lowered or "public notes only" not in lowered:
        problems.append("state plainly that this is an inspired-by blend")
    if "eyes and flames" not in lowered:
        problems.append("close with the eyes-and-flames caution")
    return problems


def main() -> int:
    text = read_entry()
    problems = audit(text)
    if problems:
        raise SystemExit("entry rejected: " + "; ".join(problems))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "entry.txt").write_text(text, encoding="utf-8")
    if (OUT / "entry.txt").read_bytes() != ENTRY.read_bytes():
        raise SystemExit("round-trip check failed: output bytes differ")
    print(f"OK: {len(text)} chars, grams add up -> {OUT / 'entry.txt'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
