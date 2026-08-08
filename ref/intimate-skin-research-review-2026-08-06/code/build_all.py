# -*- coding: utf-8 -*-
"""One-shot build: figures -> interactive HTML -> Word DOCX.

Usage:  python build_all.py
Outputs land in ../assets (figures) and ../report (HTML + DOCX).
"""
import runpy
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def step(name, module):
    print(f"\n=== {name} ===")
    runpy.run_path(os.path.join(HERE, module), run_name="__main__")


if __name__ == "__main__":
    step("1/3  Generating figures", "make_figures.py")
    step("2/3  Building interactive HTML report", "build_html.py")
    step("3/3  Building Word (.docx) report", "build_docx.py")
    print("\nAll artifacts built successfully.")
