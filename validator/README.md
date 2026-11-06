# Validate the submission

From the project root, with the dependency installed:

    python -m validator.validate cases.xlsx --seed 42
    python -m validator.run_tests --workbook cases.xlsx --seed 42

The first command checks the full workbook against V1-V8. The second checks it,
recreates the fixture workbooks, exercises their positive and negative checks,
and writes validation_report.txt. A failed run exits nonzero. To rerun a
single isolated fixture:

    python -m validator.validate validator/tests/42-00_broken_zero_weight.xlsx --seed 42 --case 0

Fixture workbooks contain the required headers and one case. The explicit
case option skips the 50-case and cross-case checks for these files. The
default mode always checks the full dataset.

The generator enumerates the tier-S optimum claims. The validator independently
computes them with dynamic programming, memoized subset tours and edge
branching. For fewest-road routes it computes the minimum cost over all
fewest-hop paths before comparing that cost with Dijkstra's result. For trap
49 it checks periodic coverage and counts prefixes over valid full-pattern
start positions. Repetition is checked as a phase-aligned block or a long
contiguous periodic run.
