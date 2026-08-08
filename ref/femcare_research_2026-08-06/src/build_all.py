"""
build_all.py
============
One-command orchestrator: validates the dataset, then generates the figures,
the interactive HTML report and the Word report.

Run from the ``src`` directory:   python build_all.py
Outputs land in the project root (../femcare_report.html, ../femcare_report.docx)
and ../figures/*.png.
"""

import data
import charts
import build_html
import build_docx


def main():
    print("1/4  Validating dataset...")
    keys = data.validate()
    print(f"     OK - {len(keys)} citation keys, {len(data.REFERENCES)} references.")

    print("2/4  Rendering matplotlib figures...")
    figs = charts.build_all()
    print(f"     OK - {len(figs)} figures written to ../figures/.")

    print("3/4  Building interactive HTML report...")
    html_path = build_html.build()
    print(f"     OK - {html_path}")

    print("4/4  Building Word (.docx) report...")
    docx_path = build_docx.build()
    print(f"     OK - {docx_path}")

    print("\nDone. Open the HTML in a browser or the .docx in Word.")


if __name__ == "__main__":
    main()
