"""Export the structured dataset to data.json (embedded into index.html)."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data.json")

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(data.as_dict(), fh, ensure_ascii=False, indent=2)

print("Wrote", os.path.realpath(OUT))
