"""Fault-injection tests: feed the engine bad data on purpose and check it is
caught cleanly, with a clear message, instead of crashing or giving a wrong answer.

Level 1: the Phase 1 broken workbooks (validator/tests) must be rejected by the
         validation layer, and the valid ones accepted.
Level 2: we corrupt one field of a good, already loaded case and check the
         per-case guard names the problem.
Level 3: modules refuse inputs they cannot handle safely.
"""

import copy
from pathlib import Path

import pytest

from src.loader import load_cases
from src.modules import geometry, hard, radio, scheduling
from src.validation import InvalidCase, case_problems, check_case, check_workbook

FIXTURES = Path(__file__).resolve().parents[1] / "validator" / "tests"
BROKEN = sorted(FIXTURES.glob("42-0[03]_broken_*.xlsx"))
VALID = sorted(FIXTURES.glob("42-0[03]_valid.xlsx"))


def case_number(path):
    return int(path.name[3:5])


@pytest.mark.parametrize("path", BROKEN, ids=lambda p: p.stem)
def test_broken_workbook_is_rejected(path):
    problems = check_workbook(path, 42, [case_number(path)])
    assert problems, f"{path.name} should have been rejected"


@pytest.mark.parametrize("path", VALID, ids=lambda p: p.stem)
def test_valid_fixture_is_accepted(path):
    assert check_workbook(path, 42, [case_number(path)]) == {}


def test_there_are_enough_fixtures():
    assert len(BROKEN) >= 10 and len(VALID) == 2


def corrupt(case, sheet, row, column, value):
    bad = copy.deepcopy(case)
    rows = bad.sheets[sheet]
    changed = list(rows[row])
    changed[column] = value
    rows[row] = tuple(changed)
    return bad


FAULTS = [
    ("negative penalty", lambda c: corrupt(c, "locations", 1, 2, -3), "penalty"),
    ("road to nowhere", lambda c: corrupt(c, "roads", 0, 2, 999), "road"),
    ("closed twice", lambda c: _dup_wave(c), "two waves"),
    ("missing road in wave", lambda c: corrupt(c, "waves", 0, 1, 9999), "does not exist"),
    ("bad radio symbol", lambda c: corrupt(c, "radio_log", 0, 1, "abc!"), "alphabet"),
    ("ticks go back", lambda c: corrupt(c, "incidents", 3, 1, 0) if c.incidents[3][1] else corrupt(c, "incidents", 0, 1, 5), "backwards"),
    ("priority 11", lambda c: corrupt(c, "incidents", 0, 2, 11), "priority"),
    ("window ends before start", lambda c: corrupt(c, "windows", 0, 2, 0), "window"),
    ("unknown switch", lambda c: corrupt(c, "safety_rules", 0, 1, 500), "switch"),
    ("zero weight crate", lambda c: corrupt(c, "crates", 0, 2, 0), "weight"),
    ("zero drum price", lambda c: corrupt(c, "drum_prices", 0, 1, 0), "drum"),
    ("repeated site", lambda c: _dup_site(c), "sites"),
    ("empty crates sheet", lambda c: _empty(c, "crates"), "crates"),
]


def _dup_wave(case):
    bad = copy.deepcopy(case)
    bad.sheets["waves"].append((99, bad.sheets["waves"][0][1]))
    return bad


def _dup_site(case):
    bad = copy.deepcopy(case)
    first = bad.sheets["sites"][0]
    second = bad.sheets["sites"][1]
    bad.sheets["sites"][1] = (second[0], first[1], first[2])
    return bad


def _empty(case, sheet):
    bad = copy.deepcopy(case)
    bad.sheets[sheet] = []
    return bad


@pytest.mark.parametrize("name,make,word", FAULTS, ids=[f[0] for f in FAULTS])
def test_corrupted_case_is_caught(cases, name, make, word):
    good = cases["42-02"]
    assert case_problems(good) == []
    bad = make(good)
    with pytest.raises(InvalidCase) as error:
        check_case(bad)
    assert word in str(error.value)


def test_every_real_case_passes_the_guard(cases):
    for case in cases.values():
        check_case(case)


def test_missing_workbook_file():
    with pytest.raises(FileNotFoundError):
        load_cases("no_such_file.xlsx")


def test_modules_refuse_unsafe_inputs():
    with pytest.raises(ValueError):
        radio.kmp_search("ABC", "")
    with pytest.raises(ValueError):
        geometry.closest_pair([(1, 1)])
    with pytest.raises(ValueError):
        hard.held_karp([(i, i) for i in range(30)])
    with pytest.raises(ValueError):
        hard.subset_sum_mitm(list(range(1, 60)), 10)
    with pytest.raises(ValueError):
        scheduling.brute_force([(i, 0, 1, 1) for i in range(40)])


def test_cover_search_stops_at_its_budget():
    # a 30-node ring with chords; a budget of one search node must stop the search
    edges = [(i, (i + 1) % 30) for i in range(30)] + [(i, (i + 7) % 30) for i in range(30)]
    edges = sorted({tuple(sorted(e)) for e in edges})
    with pytest.raises(hard.SearchBudgetExceeded):
        hard.vertex_cover_at_most(edges, 18, node_budget=1)
