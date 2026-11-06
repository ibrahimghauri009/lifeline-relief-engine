"""Workbook contract shared by the generator and the validator."""

HEADERS = {
    "cases": "case_id group_seed case_no tier scenario capacity target_0 target_1 target_2 edit_bound tour_length sensor_nodes sensor_k safety_vars rations_target",
    "crates": "case_id crate_id cat weight value expiry serial",
    "locations": "case_id loc_id type penalty",
    "roads": "case_id road_no u v minutes cable",
    "waves": "case_id wave_no road_no",
    "radio_log": "case_id part text",
    "radio_patterns": "case_id pattern_no pattern count",
    "radio_reports": "case_id report_a report_b",
    "windows": "case_id window_id start finish value",
    "incidents": "case_id alarm_id tick priority",
    "sites": "case_id site_no x y",
    "tour": "case_id step site_no",
    "pipeline_dims": "case_id idx dim",
    "drum_prices": "case_id length price",
    "sensor_edges": "case_id u v",
    "sensor_cover": "case_id node",
    "safety_rules": "case_id rule_no lit_1 lit_2 lit_3",
    "safety_planted": "case_id switch value",
    "rations": "case_id item value planted",
    "claims": "case_id cargo_opt window_count_opt window_value_opt drum_opt tour_opt cover_min",
}
HEADERS = {sheet: tuple(header.split()) for sheet, header in HEADERS.items()}
TEXT = {
    "cases": {"tier"},
    "locations": {"type"},
    "radio_log": {"text"},
    "radio_patterns": {"pattern"},
    "radio_reports": {"report_a", "report_b"},
}
ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-"
PATTERN_LENGTHS = (2, 4, 8, 12, 20, 40)

RANGES = {
    "crates": ((8, 20), (40, 200), (500, 1500)),
    "locations": ((6, 12), (30, 150), (500, 2000)),
    "wave_count": ((2, 5), (2, 5), (2, 5)),
    "log_length": ((200, 500), (2000, 10000), (20000, 100000)),
    "report_length": ((10, 30), (30, 150), (200, 1000)),
    "windows": ((8, 20), (50, 300), (1000, 3000)),
    "incidents": ((10, 40), (200, 1000), (2000, 5000)),
    "sites": ((5, 9), (10, 16), (200, 500)),
    "pipeline_stages": ((4, 8), (15, 60), (100, 300)),
    "drum_prices": ((5, 14), (40, 200), (500, 2000)),
    "sensor_nodes": ((6, 14), (20, 40), (100, 400)),
    "safety_vars": ((6, 15), (20, 50), (20, 50)),
    "rations": ((8, 20), (24, 40), (50, 100)),
}


def tier_for(case_no):
    if case_no < 20:
        return "S"
    if case_no < 40:
        return "M"
    if case_no < 46:
        return "L"
    return "X"


def limits(key, case_no):
    exceptions = {
        (46, "crates"): (1500, 3000),
        (47, "crates"): (12, 60),
        (48, "locations"): (1500, 3000),
        (49, "log_length"): (50000, 100000),
    }
    if (case_no, key) in exceptions:
        return exceptions[case_no, key]
    return RANGES[key][min("SMLX".index(tier_for(case_no)), 2)]



def module_fingerprints(data):
    """Compare payloads without case IDs, including strings stored across parts."""
    fingerprints = {sheet: tuple(rows) for sheet, rows in data.items()
                    if len(rows) >= 8 and sheet not in {"tour", "safety_planted", "waves"}}
    log = "".join(part for _, part in data["radio_log"])
    if len(log) >= 8:
        fingerprints["assembled log"] = log
    if data["radio_reports"]:
        for index, report in enumerate(data["radio_reports"][0]):
            if len(report) >= 8:
                fingerprints[f"report {index}"] = report
    return fingerprints
