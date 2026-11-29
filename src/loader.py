"""Data loader: reads cases.xlsx and turns each case into one Case object.

openpyxl only does the Excel reading. Everything after that is plain Python.
"""

from dataclasses import dataclass, field
from pathlib import Path

from openpyxl import load_workbook

CASE_FIELDS = ("group_seed", "case_no", "tier", "scenario", "capacity", "target_0", "target_1",
               "target_2", "edit_bound", "tour_length", "sensor_nodes", "sensor_k",
               "safety_vars", "rations_target")


@dataclass
class Case:
    case_id: str
    info: dict                      # the row of the cases sheet, by column name
    sheets: dict = field(default_factory=dict)   # sheet name -> list of row tuples (case_id removed)

    # Friendly views used by the modules -------------------------------------------------
    @property
    def number(self):
        return self.info["case_no"]

    @property
    def tier(self):
        return self.info["tier"]

    @property
    def crates(self):
        """List of dicts: id, cat, weight, value, expiry, serial (in crate_id order)."""
        keys = ("id", "cat", "weight", "value", "expiry", "serial")
        return [dict(zip(keys, row)) for row in self.sheets["crates"]]

    @property
    def location_count(self):
        return len(self.sheets["locations"])

    @property
    def penalties(self):
        return [row[2] for row in self.sheets["locations"]]

    @property
    def roads(self):
        """List of (road_no, u, v, minutes, cable)."""
        return list(self.sheets["roads"])

    @property
    def waves(self):
        """Dict wave_no -> list of closed road numbers, in wave order."""
        waves = {}
        for wave_no, road_no in self.sheets["waves"]:
            waves.setdefault(wave_no, []).append(road_no)
        return dict(sorted(waves.items()))

    @property
    def targets(self):
        return [self.info["target_0"], self.info["target_1"], self.info["target_2"]]

    @property
    def radio_log(self):
        return "".join(text for _, text in sorted(self.sheets["radio_log"]))

    @property
    def radio_patterns(self):
        return [(no, pattern, count) for no, pattern, count in self.sheets["radio_patterns"]]

    @property
    def reports(self):
        return self.sheets["radio_reports"][0]

    @property
    def windows(self):
        """List of (window_id, start, finish, value)."""
        return list(self.sheets["windows"])

    @property
    def incidents(self):
        """List of (alarm_id, tick, priority)."""
        return list(self.sheets["incidents"])

    @property
    def sites(self):
        """List of (x, y) indexed by site_no."""
        return [(x, y) for _, x, y in self.sheets["sites"]]

    @property
    def dims(self):
        return [dim for _, dim in self.sheets["pipeline_dims"]]

    @property
    def drum_prices(self):
        """prices[j - 1] is the price of a piece of length j."""
        return [price for _, price in self.sheets["drum_prices"]]

    @property
    def sensor_edges(self):
        return list(self.sheets["sensor_edges"])

    @property
    def safety_rules(self):
        return [tuple(row[1:]) for row in self.sheets["safety_rules"]]

    @property
    def ration_values(self):
        return [value for _, value, _ in self.sheets["rations"]]

    @property
    def claims(self):
        rows = self.sheets.get("claims") or []
        if not rows:
            return None
        keys = ("cargo_opt", "window_count_opt", "window_value_opt", "drum_opt", "tour_opt", "cover_min")
        return dict(zip(keys, rows[0]))


def load_cases(path="cases.xlsx"):
    """Read the workbook once and return {case_id: Case} in case order."""
    path = Path(path)
    workbook = load_workbook(path, read_only=True)
    try:
        sheets = {}
        for name in workbook.sheetnames:
            rows = workbook[name].iter_rows(values_only=True)
            header = next(rows)
            sheets[name] = (header, [row for row in rows if row and row[0] is not None])
    finally:
        workbook.close()

    header, case_rows = sheets["cases"]
    cases = {}
    for row in case_rows:
        cases[row[0]] = Case(case_id=row[0], info=dict(zip(CASE_FIELDS, row[1:])),
                             sheets={name: [] for name in sheets})
    for name, (_, rows) in sheets.items():
        for row in rows:
            if row[0] in cases:
                cases[row[0]].sheets[name].append(tuple(row[1:]))
    return cases
