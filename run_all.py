"""Run the whole pipeline: python run_all.py

1. acquire     download raw tables if missing, write the source manifest
2. transform   raw -> tidy facts in data/processed/
3. validate    keys, ranges, flags, coverage + reconciliation with StatCan's Web Data Service
4. analyze     metrics.json, findings, figures
5. excel       docs/indicator_dictionary.xlsx
6. powerbi     regenerate the PBIP, validate it against Microsoft's schemas, and - if Power BI
               Desktop has it open - refresh the model and test every visual's query
7. docs        README.md and the research brief (md + pdf)
"""
import subprocess
import sys
import time
from pathlib import Path

SRC = Path(__file__).resolve().parent / "src"
STEPS = [
    ("acquire", ["acquire.py"]),
    ("transform", ["transform.py"]),
    ("validate", ["validate.py"]),
    ("analyze", ["analyze.py"]),
    ("excel", ["build_excel.py"]),
    ("powerbi", ["build_pbip.py", "validate_pbir.py", "check_powerbi.py"]),
    ("docs", ["render_docs.py"]),
]


def main():
    t0 = time.time()
    for name, scripts in STEPS:
        for s in scripts:
            print(f"\n== {name}: {s}")
            r = subprocess.run([sys.executable, s], cwd=SRC)
            if r.returncode != 0:
                sys.exit(f"Step '{name}' failed in {s}")
    print(f"\nDone in {time.time() - t0:.0f}s.")


if __name__ == "__main__":
    main()
