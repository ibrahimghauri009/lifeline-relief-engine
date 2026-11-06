"""Synthetic disaster-relief inputs, constructed from a group seed and case number."""

from collections import defaultdict
import random
import re
from math import ceil

from generator.claims import cargo_best, closed_length, cover_best, drum_best, tour_best, window_best
from schema import ALPHABET, HEADERS, PATTERN_LENGTHS, limits, module_fingerprints, tier_for


def size(rng, name, number, spread=None):
    low, high = limits(name, number)
    return rng.randint(low, min(high, low + spread) if spread is not None else high)


def cargo(rng, number, story):
    count = size(rng, "crates", number, 4 if number < 20 else 130)
    expiry = [rng.randint(0, 999) for _ in range(count)]
    categories = [rng.randrange(5) for _ in range(count)]
    if number < 46:
        quotas = {1: ((0, 1), .60), 2: ((2, 3), .50),
                  4: ((4,), .15), 6: ((1, 2), .60)}
        if story in quotas:
            choices, fraction = quotas[story]
            for i in rng.sample(range(count), ceil(count * fraction)):
                categories[i] = rng.choice(choices)
        if story == 6:
            for i in rng.sample(range(count), ceil(count * .60)):
                expiry[i] = rng.randint(0, 300)

    serial = rng.sample(range(10000000, 100000000), count)
    weights = [rng.randint(1, 20) for _ in range(count)]
    values = [rng.randint(10, 100) for _ in range(count)]
    if number == 46:
        weights.sort()
        values.sort()
        expiry.sort()
        serial.sort()
    if number < 6 or number == 47:
        # A tiny high-density item blocks the one crate that fills the truck.
        if number == 47:
            count = 12
        weights = [1, 20] + [rng.randint(14, 17) for _ in range(count - 2)]
        values = [10, 100] + [rng.randint(10, 13) for _ in range(count - 2)]
        capacity = 20
    else:
        capacity = sum(weights) * rng.randint(20, 55) // 100
    rows = [(i + 1, categories[i], weights[i], values[i], expiry[i], serial[i])
            for i in range(count)]
    return rows, capacity


def network(rng, number, story):
    tier = tier_for(number)
    spread = {"S": 6, "M": 80, "L": 340, "X": 230}[tier]
    count = size(rng, "locations", number, spread)
    targets = (1, 3, count - 1)
    types = [rng.choice("JJJSH") for _ in range(count)]
    penalties = [rng.choice((0, 1, 2, 4, 6)) for _ in range(count)]
    if story == 3 and number < 46:
        pool = [i for i in range(1, count) if i not in targets]
        for i in rng.sample(pool, max(0, ceil(count / 4) - 2)):
            types[i] = "S"
    for i, label in zip((0,) + targets, "DSHS"):
        types[i] = label
    penalties[0] = 0
    if story == 1 and number < 46:
        for i in rng.sample(range(1, count), ceil(.40 * count)):
            penalties[i] = rng.choice((2, 4, 6))

    pairs = {(i, i + 1) for i in range(count - 1)}
    if number < 6 or number == 48:
        pairs.add((0, 2))
    if number != 48:
        if story == 5:
            edge_goal = len(pairs)
        else:
            density = {1: 1.4, 2: 1.15, 3: 1.5, 4: 2.0, 6: 1.45}
            edge_goal = round(density[story] * count)
        while len(pairs) < edge_goal:
            u, v = sorted(rng.sample(range(count), 2))
            pairs.add((u, v))

    roads = []
    for road_no, (u, v) in enumerate(sorted(pairs)):
        minutes = rng.randint(2, 50)
        if number < 6 or number == 48:
            minutes = {(0, 1): 60, (0, 2): 1, (1, 2): 1}.get((u, v), minutes)
        roads.append((road_no, u, v, minutes, rng.randint(1, 100)))

    wave_count = rng.randint(3 if story in (1, 3, 5) and number < 46 else 2,
                             min(5, len(roads)))
    pool = [row[0] for row in roads]
    rng.shuffle(pool)
    if story == 5 and number < 46:
        # The last path edge is a bridge into the remote target.
        bridge = next(road for road, u, v, _, _ in roads if v == count - 1)
        pool.remove(bridge)
        pool.insert(0, bridge)
    waves = [(wave, pool[wave - 1]) for wave in range(1, wave_count + 1)]
    cursor = wave_count
    for wave in range(1, wave_count + 1):
        extra = rng.randint(0, min(max(1, len(roads) // 4) - 1,
                                   len(pool) - cursor, max(1, len(roads) // 18)))
        waves.extend((wave, road) for road in pool[cursor:cursor + extra])
        cursor += extra
    return list(zip(range(count), types, penalties)), roads, waves, targets


def radio(rng, number, story):
    length = size(rng, "log_length", number, 8500)
    if number == 49:
        prefix = length * 94 // 100
        log = "A" * prefix + "".join(rng.choices(ALPHABET[2:], k=length - prefix))
        patterns = ["A" * n if i < 2 else "A" * (n - 1) + "B"
                    for i, n in enumerate(PATTERN_LENGTHS)]
    else:
        if story == 6:
            block = rng.choice(ALPHABET) * 5 + "".join(rng.choices(ALPHABET, k=3))
            prefix = length * 60 // 100
            log = (block * (prefix // len(block) + 1))[:prefix]
            log += "".join(rng.choices(ALPHABET, k=length - prefix))
        else:
            prefix = "".join(rng.sample(ALPHABET, len(ALPHABET))) if story == 3 else ""
            log = prefix + "".join(rng.choices(ALPHABET, k=length - len(prefix)))
        patterns = []
        for i, n in enumerate(PATTERN_LENGTHS):
            if i < 4:
                start = rng.randint(0, length - n)
                patterns.append(log[start:start + n])
            else:
                candidate = "".join(rng.choices(ALPHABET, k=n))
                while candidate in log:
                    candidate = "".join(rng.choices(ALPHABET, k=n))
                patterns.append(candidate)
    counts = [(i, pattern, sum(1 for _ in re.finditer("(?=" + re.escape(pattern) + ")", log)))
              for i, pattern in enumerate(patterns)]
    log_parts = [(i // 10000 + 1, log[i:i + 10000]) for i in range(0, len(log), 10000)]

    report_length = size(rng, "report_length", number, 140)
    report_a = "".join(rng.choices(ALPHABET[:-1], k=report_length))
    report_b = list(report_a)
    edits = rng.randint(1, min(18, report_length // 3))
    for i in rng.sample(range(report_length), edits):
        report_b[i] = "-"
    return log_parts, counts, [(report_a, "".join(report_b))], edits


def rescue(rng, number, story):
    count = size(rng, "windows", number, 280)
    intervals = [(0, 10), (0, 10), (5, 15), (5, 15), (10, 20), (10, 20)]
    anchor = 5
    for i in range(count - len(intervals)):
        if story == 3:
            # Each group has at least three genuinely overlapping short windows.
            remaining = count - 6
            if i % 3 == 0 and i + 3 <= remaining:
                anchor = rng.randrange(25, 1380)
            start = anchor + rng.randrange(4)
            duration = rng.randint(10, 35)
        else:
            start = rng.randrange(1416)
            duration = rng.randint(5, min(1440 - start, 220))
        intervals.append((start, start + duration))
    windows = [(i, start, finish, rng.randint(1, 100))
               for i, (start, finish) in enumerate(intervals, 1)]

    alarms = size(rng, "incidents", number, 850)
    rate = rng.uniform(1.53, 1.76) if story == 4 else rng.uniform(1.28, 1.53)
    ticks = round(alarms / rate)
    priorities = [1, 6, 7, 8, 9, 10]
    start = 7 if story == 2 else 1
    priorities += [rng.randint(start, 10) for _ in range(alarms - len(priorities))]
    rng.shuffle(priorities)
    incidents = [(i + 1, i * (ticks - 1) // (alarms - 1), priority)
                 for i, priority in enumerate(priorities)]
    return windows, incidents


def sites_and_tour(rng, number):
    count = size(rng, "sites", number, 120)
    points = [divmod(p, 1000) for p in rng.sample(range(1000000), count)]
    unvisited = set(range(1, count))
    tour = [0]
    while unvisited:
        x, y = points[tour[-1]]
        closest = min(unvisited, key=lambda i: (abs(x - points[i][0]) + abs(y - points[i][1]), i))
        unvisited.remove(closest)
        tour.append(closest)
    return points, tour


def planning(rng, number):
    nodes = size(rng, "sensor_nodes", number, 90)
    cover = sorted(rng.sample(range(nodes), rng.randint(2, max(2, nodes // 3))))
    cover_set = set(cover)
    pairs = {tuple(sorted((i, rng.choice(cover)))) for i in range(nodes) if i not in cover_set}
    pairs.update(zip(cover, cover[1:]))
    goal = min(nodes * 2, len(cover) * (nodes - len(cover)) + len(cover) * (len(cover) - 1) // 2)
    while len(pairs) < goal:
        u, v = rng.choice(cover), rng.randrange(nodes)
        if u != v:
            pairs.add(tuple(sorted((u, v))))

    switches = size(rng, "safety_vars", number)
    assignment = [rng.randrange(2) for _ in range(switches)]
    ratio = (3 if number < 26 else 4 if number < 38 else 5)
    rule_count = ratio * switches if 20 <= number < 46 else rng.randint(2 * switches, 6 * switches)
    rules = []
    for i in range(1, rule_count + 1):
        variables = rng.sample(range(1, switches + 1), 3)
        witness, *other = variables
        literals = [witness if assignment[witness - 1] else -witness]
        literals.extend(x * rng.choice((-1, 1)) for x in other)
        rng.shuffle(literals)
        rules.append((i, *literals))

    quantities = size(rng, "rations", number, 30)
    chosen = set(rng.sample(range(quantities), rng.randint(2, quantities // 2)))
    ration_rows = [(i, rng.randint(1, 1000), int(i in chosen)) for i in range(quantities)]
    return nodes, cover, sorted(pairs), switches, assignment, rules, ration_rows


def make_case(seed, number, attempt=0):
    case_seed = f"{seed}:{number}"
    if attempt:
        case_seed += f":{attempt}"
    rng = random.Random(case_seed)
    story = number % 6 + 1
    tier = tier_for(number)
    data = {}
    data["crates"], capacity = cargo(rng, number, story)
    data["locations"], data["roads"], data["waves"], targets = network(rng, number, story)
    data["radio_log"], data["radio_patterns"], data["radio_reports"], edit_bound = radio(rng, number, story)
    data["windows"], data["incidents"] = rescue(rng, number, story)
    points, tour = sites_and_tour(rng, number)
    data["sites"] = [(i, *point) for i, point in enumerate(points)]
    data["tour"] = list(enumerate(tour))

    dims = size(rng, "pipeline_stages", number, 95) + 1
    data["pipeline_dims"] = [(i, rng.randint(2, 100)) for i in range(dims)]
    drum_length = size(rng, "drum_prices", number, 330)
    prices = [rng.randint(1, min(500, 15 * i + 40)) for i in range(1, drum_length + 1)]
    if prices[1] == 2 * prices[0]:
        prices[1] += 1
    data["drum_prices"] = list(enumerate(prices, 1))

    nodes, cover, data["sensor_edges"], switches, assignment, data["safety_rules"], data["rations"] = planning(rng, number)
    data["sensor_cover"] = [(i,) for i in cover]
    data["safety_planted"] = list(enumerate(assignment, 1))
    target = sum(value for _, value, selected in data["rations"] if selected)
    data["cases"] = [(seed, number, tier, story, capacity, *targets, edit_bound,
                      closed_length(points, tour), nodes, len(cover), switches, target)]
    data["claims"] = []
    if tier == "S":
        best_count, best_value = window_best(data["windows"])
        data["claims"] = [(cargo_best(data["crates"], capacity), best_count, best_value,
                           drum_best(prices), tour_best(points),
                           cover_best(nodes, data["sensor_edges"], len(cover)))]
    case_id = f"{seed}-{number:02d}"
    return {sheet: [(case_id, *row) for row in sorted(data[sheet])] for sheet in HEADERS}



def make_world(seed):
    """Regenerate a case if a sizable module repeats an earlier payload."""
    seen = defaultdict(set)
    for number in range(50):
        for attempt in range(100):
            case = make_case(seed, number, attempt)
            data = {sheet: [row[1:] for row in rows] for sheet, rows in case.items()}
            fingerprints = module_fingerprints(data)
            if all(payload not in seen[name] for name, payload in fingerprints.items()):
                for name, payload in fingerprints.items():
                    seen[name].add(payload)
                yield case
                break
        else:
            raise ValueError(f"Unable to construct a distinct case {number:02d} for seed {seed}")
