#!/usr/bin/env python3
"""List every translatable string used in Python / Desk JS that has no Arabic row in ar.csv.

    python3 dev/check_translations.py          # prints the missing strings, exit 1 if any
"""

import csv
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(ROOT, "amy_time")
have = {r[0] for r in csv.reader(open(os.path.join(APP, "translations", "ar.csv"), encoding="utf-8")) if r}
found: dict[str, str] = {}
STR = r'"((?:[^"\\]|\\.)*)"'
for f in glob.glob(os.path.join(APP, "**", "*.py"), recursive=True):
	if "/tests/" in f or "/patches/" in f:
		continue
	for m in re.finditer(r"\b_\(\s*" + STR, open(f, encoding="utf-8").read()):
		found.setdefault(m.group(1).replace('\\"', '"'), f)
for f in glob.glob(os.path.join(APP, "**", "*.js"), recursive=True):
	if "vendor" in f or f.endswith("portal.js"):
		continue
	for m in re.finditer(r"\b__\(\s*" + STR, open(f, encoding="utf-8").read()):
		found.setdefault(m.group(1).replace('\\"', '"'), f)
missing = sorted(set(found) - have)
for s in missing:
	print(repr(s))
print(f"{len(missing)} missing Arabic translation(s)", file=sys.stderr)
sys.exit(1 if missing else 0)
