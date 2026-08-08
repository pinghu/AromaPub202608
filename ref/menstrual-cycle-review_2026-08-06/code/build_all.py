"""
================================================================================
build_all.py  --  One command to (re)generate the entire deliverable.

Pipeline (order matters -- the DOCX embeds the figures):
    1. build_figures.py -> ../figures/*.png        (matplotlib charts)
    2. build_docx.py    -> ../output/menstrual_cycle_review.docx
    3. build_html.py    -> ../output/index.html    (self-contained, interactive)

Everything is driven by data.py, the single source of truth, so the two
deliverables stay perfectly in sync.

Run:  python build_all.py
================================================================================
"""

import importlib
import data  # imported first so a syntax/reference error fails fast


def main():
    # data.py ships a self-check in __main__; run the same reference audit here.
    import re
    d = data.as_dict()
    defined = {r["id"] for r in d["references"]}
    used = set(re.findall(r"\[(R\d+)\]", repr(d)))
    missing = sorted(used - defined)
    assert not missing, f"Unresolved citation tags: {missing}"
    print(f"[check] {len(defined)} references, all {len(used)} inline tags resolve.\n")

    for mod_name, label in [
        ("build_figures", "figures (PNG)"),
        ("build_docx", "Word document"),
        ("build_html", "interactive HTML"),
    ]:
        print(f"==> {label}")
        mod = importlib.import_module(mod_name)
        # build_figures exposes build_all(); the others expose build().
        (getattr(mod, "build_all", None) or mod.build)()
        print()

    print("All artifacts written to ../figures and ../output.")


if __name__ == "__main__":
    main()
