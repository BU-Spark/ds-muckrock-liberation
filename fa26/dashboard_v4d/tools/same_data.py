"""Exit 0 if two foia.json files hold the same data (the "built" date aside), 1 if any number changed.

    python tools/same_data.py <old foia.json> <new foia.json>
"""
import json
import sys

old, new = (json.load(open(p)) for p in sys.argv[1:3])
old.pop("built", None)
new.pop("built", None)
same = old == new
print("No figure changed." if same else "Figures changed.")
sys.exit(0 if same else 1)
