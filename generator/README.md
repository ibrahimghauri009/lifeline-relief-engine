# Generate Group 42's workbook

Use Python 3.10 or later. Run these commands from the extracted project root:

    python -m pip install -r requirements.txt
    python -m generator.generate --seed 42 --output cases.xlsx

The second command rebuilds all 50 cases and writes the 20 sheets. A case's
random generator is seeded with the text formed by the group seed and case
number. When a sizable module repeats an earlier case, a deterministic retry
suffix creates a different stream for that case. There are no external datasets. Only openpyxl handles Excel I/O.
The source in this package constructs all data and computes all claims.

Numbering conventions where the handout is silent: wave and rule IDs start at
one, tour steps start at zero, and nearest-neighbor ties use the lower site ID.
The two cargo density ties, if any, use the lower crate ID first. A road is
undirected but its step cost includes the destination location's penalty.

Tier X uses Tier L ranges except the four explicit trap overrides. All workbook
rows are generated, including tier-S optimum claims. The tests under
validator/tests are separate workbooks and are deliberately invalid where named
broken. Changes to raw data belong in the generator.
