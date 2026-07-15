"""Exhaustive protected-covector discovery for Identity Does Not Drift.

The declared finite model is a bouquet of two oriented loops x and y.  Each
edge image is a signed word of length at most two.  The search canonicalises
the induced H_1 matrices, then discovers:

* two non-identity, noncommuting unimodular events whose common fixed-covector
  space is one-dimensional;
* one further individually admissible event that collapses that common space;
* a primitive cycle on which two orders of the same two-event multiset have
  different witness outcomes, with exactly one terminal zero although either
  event alone leaves the initial pairing non-zero.

The selected events, protected covector, and distinguishing cycle are not supplied as fixtures.
The result is minimal only inside this declared bounded model.  Deterministic,
standard-library only, and safe under python -O.
"""

import argparse
from dataclasses import dataclass
from itertools import product
import json
from math import gcd
from pathlib import Path


HERE = Path(__file__).resolve().parent
CERTIFICATE_PATH = HERE / "emergence_certificate.json"
SCHEMA = "idnd-emergence-v1"
STEPS = ("x+", "y+", "x-", "y-")
STEP_VECTOR = {
    "x+": (1, 0),
    "y+": (0, 1),
    "x-": (-1, 0),
    "y-": (0, -1),
}
MAX_WORD_LENGTH = 2
GAMMA_RADIUS = 2
IDENTITY = ((1, 0), (0, 1))


def check(cond, msg="check failed"):
    if not cond:
        raise AssertionError(msg)


@dataclass(frozen=True)
class Event:
    images: tuple
    matrix: tuple
    length: int


def determinant(matrix):
    return matrix[0][0] * matrix[1][1] - matrix[0][1] * matrix[1][0]


def matmul(left, right):
    return tuple(
        tuple(sum(left[i][k] * right[k][j] for k in range(2))
              for j in range(2))
        for i in range(2)
    )


def matvec(matrix, vector):
    return tuple(sum(matrix[i][j] * vector[j] for j in range(2))
                 for i in range(2))


def pairing(covector, cycle):
    return sum(covector[i] * cycle[i] for i in range(2))


def _rank(rows):
    nonzero = [row for row in rows if row != (0, 0)]
    if not nonzero:
        return 0
    first = nonzero[0]
    for row in nonzero[1:]:
        if first[0] * row[1] != first[1] * row[0]:
            return 2
    return 1


def _fixed_rows(matrix):
    """Rows of (matrix^T - I); covectors are stored as row vectors."""
    return (
        (matrix[0][0] - 1, matrix[1][0]),
        (matrix[0][1], matrix[1][1] - 1),
    )


def common_fixed_dimension(matrices):
    rows = []
    for matrix in matrices:
        rows.extend(_fixed_rows(matrix))
    return 2 - _rank(rows)


def _primitive(vector):
    divisor = gcd(abs(vector[0]), abs(vector[1]))
    check(divisor > 0, "cannot normalise the zero vector")
    vector = (vector[0] // divisor, vector[1] // divisor)
    if vector[0] < 0 or (vector[0] == 0 and vector[1] < 0):
        vector = (-vector[0], -vector[1])
    return vector


def common_fixed_covector(matrices):
    rows = []
    for matrix in matrices:
        rows.extend(_fixed_rows(matrix))
    check(_rank(rows) == 1, "common fixed-covector space must have dimension one")
    row = next(row for row in rows if row != (0, 0))
    return _primitive((row[1], -row[0]))


def _words():
    words = [()]
    for length in range(1, MAX_WORD_LENGTH + 1):
        words.extend(product(STEPS, repeat=length))
    return tuple(words)


def _word_key(word):
    order = {step: index for index, step in enumerate(STEPS)}
    return (len(word), tuple(order[step] for step in word))


def _word_vector(word):
    x = y = 0
    for step in word:
        dx, dy = STEP_VECTOR[step]
        x += dx
        y += dy
    return x, y


def _induced_matrix(images):
    x_image = _word_vector(images[0])
    y_image = _word_vector(images[1])
    return ((x_image[0], y_image[0]), (x_image[1], y_image[1]))


def _event_key(event):
    return (event.length, _word_key(event.images[0]),
            _word_key(event.images[1]), event.matrix)


def canonical_events():
    """One minimum-word representative for every induced integer matrix."""
    canonical = {}
    words = _words()
    for x_image in words:
        for y_image in words:
            images = (tuple(x_image), tuple(y_image))
            matrix = _induced_matrix(images)
            event = Event(images, matrix, len(x_image) + len(y_image))
            previous = canonical.get(matrix)
            if previous is None or _event_key(event) < _event_key(previous):
                canonical[matrix] = event
    return tuple(sorted(canonical.values(), key=_event_key))


def eligible_events(events):
    return tuple(event for event in events
                 if event.matrix != IDENTITY
                 and abs(determinant(event.matrix)) == 1
                 and common_fixed_dimension((event.matrix,)) == 1)


def _gamma_key(gamma):
    return (abs(gamma[0]) + abs(gamma[1]),
            max(abs(gamma[0]), abs(gamma[1])), gamma)


def _primitive_cycles():
    cycles = []
    for x in range(-GAMMA_RADIUS, GAMMA_RADIUS + 1):
        for y in range(-GAMMA_RADIUS, GAMMA_RADIUS + 1):
            if (x, y) == (0, 0) or gcd(abs(x), abs(y)) != 1:
                continue
            if x < 0 or (x == 0 and y < 0):
                continue
            cycles.append((x, y))
    return tuple(sorted(cycles, key=_gamma_key))


def _trace(covector, cycle, events):
    cycles = [cycle]
    periods = [pairing(covector, cycle)]
    for event in events:
        cycle = matvec(event.matrix, cycle)
        cycles.append(cycle)
        periods.append(pairing(covector, cycle))
    return tuple(cycles), tuple(periods)


def _event_record(name, event):
    return {
        "name": name,
        "images": {
            "x": list(event.images[0]),
            "y": list(event.images[1]),
        },
        "matrix": [list(row) for row in event.matrix],
        "determinant": determinant(event.matrix),
        "fixed_space_dimension": common_fixed_dimension((event.matrix,)),
        "primitive_fixed_covector": list(common_fixed_covector((event.matrix,))),
        "total_image_word_length": event.length,
    }


def _record_key(record):
    a, b, c, driver_name, gamma, _, _ = record
    return (a.length + b.length + c.length,
            _event_key(a), _event_key(b), _event_key(c),
            driver_name, _gamma_key(gamma))


def _build_certificate(record, events, eligible, admissible_record_count):
    a, b, c, driver_name, gamma, first_trace, second_trace = record
    eta = common_fixed_covector((a.matrix, b.matrix))
    driver = a if driver_name == "A" else b
    ab = matmul(a.matrix, b.matrix)
    ba = matmul(b.matrix, a.matrix)
    return {
        "schema": SCHEMA,
        "scope": "exhaustive within the declared bounded bouquet model",
        "model": {
            "carrier": "one-vertex bouquet of two oriented loops",
            "homology_basis": ["x", "y"],
            "signed_step_order": list(STEPS),
            "maximum_edge_image_word_length": MAX_WORD_LENGTH,
            "primitive_cycle_coordinate_radius": GAMMA_RADIUS,
            "matrix_convention": (
                "columns are abelianised images of x and y; cycles are column "
                "vectors; [P,Q] applies P first and Q second, yielding QP gamma"
            ),
        },
        "universe": {
            "signed_path_count": len(_words()),
            "raw_map_count": len(_words()) ** 2,
            "distinct_induced_matrix_count": len(events),
            "eligible_event_count": len(eligible),
        },
        "selection": {
            "objective": (
                "minimum total image-word length over every eligible ordered "
                "generator pair, critical event, protected driver, and bounded "
                "primitive cycle; then canonical signed-word, event-role, "
                "driver, and primitive-cycle order"
            ),
            "minimum_total_image_word_length": a.length + b.length + c.length,
            "exhaustive_admissible_record_count": admissible_record_count,
        },
        "protected_channel": {
            "generators": [_event_record("A", a), _event_record("B", b)],
            "common_fixed_space_dimension": 1,
            "primitive_common_fixed_covector": list(eta),
            "products": {
                "AB": [list(row) for row in ab],
                "BA": [list(row) for row in ba],
            },
            "noncommuting": ab != ba,
        },
        "critical_extension": {
            "event": _event_record("C", c),
            "extended_common_fixed_space_dimension": 0,
        },
        "order_effect": {
            "protected_generator_used": driver_name,
            "initial_cycle": list(gamma),
            "initial_period": pairing(eta, gamma),
            "shared_schedule_context": {
                "channel_count": 3,
                "capacity": 1,
                "channel_index_origin": 0,
                "paper_channel_index_origin": 1,
                "active_sets": [[0], [1], [2]],
                "budget_increments": ["1/3", "1/3", "1/3"],
                "full_arsenal_coverage": True,
            },
            "schedules": [
                {
                    "events": [driver_name, "C"],
                    "cycle_trace": [list(cycle) for cycle in first_trace[0]],
                    "period_trace": list(first_trace[1]),
                },
                {
                    "events": ["C", driver_name],
                    "cycle_trace": [list(cycle) for cycle in second_trace[0]],
                    "period_trace": list(second_trace[1]),
                },
            ],
            "same_event_multiset": True,
            "terminal_zero_count": 1,
        },
    }


def _validate_discovery(certificate, eligible):
    protected = certificate["protected_channel"]
    a = tuple(tuple(row) for row in protected["generators"][0]["matrix"])
    b = tuple(tuple(row) for row in protected["generators"][1]["matrix"])
    c = tuple(tuple(row) for row in
              certificate["critical_extension"]["event"]["matrix"])
    eta = tuple(protected["primitive_common_fixed_covector"])
    ab, ba = matmul(a, b), matmul(b, a)
    check(ab != ba, "protected generators must not commute")
    check(eta == common_fixed_covector((a, b)),
          "search must derive the protected common covector")
    check(common_fixed_dimension((a, b, c)) == 0,
          "critical event must collapse the common fixed space")
    record_count = certificate["selection"]["exhaustive_admissible_record_count"]
    check(type(record_count) is int and record_count > 0,
          "exhaustive admissible-record count must be positive")
    schedules = certificate["order_effect"]["schedules"]
    check(sorted(schedules[0]["events"]) == sorted(schedules[1]["events"]),
          "order schedules must use the same event multiset")
    check(sum(trace["period_trace"][-1] == 0 for trace in schedules) == 1,
          "exactly one order must have a zero terminal period")
    check(all(trace["period_trace"][1] != 0 for trace in schedules),
          "each event alone must preserve a non-zero initial pairing")
    check(len(eligible) == 16, "eligible-event universe count drift")


def discover():
    events = canonical_events()
    eligible = eligible_events(events)
    records = []
    for a in eligible:
        for b in eligible:
            if a == b:
                continue
            if common_fixed_dimension((a.matrix, b.matrix)) != 1:
                continue
            if matmul(a.matrix, b.matrix) == matmul(b.matrix, a.matrix):
                continue
            eta = common_fixed_covector((a.matrix, b.matrix))
            for c in eligible:
                if c in (a, b):
                    continue
                if common_fixed_dimension((a.matrix, b.matrix, c.matrix)) != 0:
                    continue
                for driver_name, driver in (("A", a), ("B", b)):
                    for gamma in _primitive_cycles():
                        if pairing(eta, gamma) == 0:
                            continue
                        first = _trace(eta, gamma, (driver, c))
                        second = _trace(eta, gamma, (c, driver))
                        if first[1][1] == 0 or second[1][1] == 0:
                            continue
                        if sum(value == 0 for value in
                               (first[1][-1], second[1][-1])) != 1:
                            continue
                        records.append((a, b, c, driver_name, gamma,
                                        first, second))
    check(records, "search found no admissible certificate")
    best = min(records, key=_record_key)
    certificate = _build_certificate(best, events, eligible, len(records))
    _validate_discovery(certificate, eligible)
    return certificate


def canonical_json(value):
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def _source_discipline():
    source = Path(__file__).read_text(encoding="utf-8")
    forbidden = "eta = " + "(1, 0)"
    check(forbidden not in source,
          "search source must discover rather than inject the protected covector")


def selftest():
    _source_discipline()
    discovered = discover()
    check(CERTIFICATE_PATH.is_file(), "checked-in emergence certificate missing")
    checked_in = json.loads(CERTIFICATE_PATH.read_text(encoding="utf-8"))
    check(discovered == checked_in,
          "discovered certificate differs from checked-in certificate")
    return discovered


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--emit", action="store_true",
                        help="print the discovered certificate without loading the checked-in copy")
    args = parser.parse_args()
    if args.emit:
        _source_discipline()
        print(canonical_json(discover()), end="")
        return
    certificate = selftest()
    universe = certificate["universe"]
    records = certificate["selection"]["exhaustive_admissible_record_count"]
    score = certificate["selection"]["minimum_total_image_word_length"]
    print("emergence search: PASS: %d paths, %d matrices, %d eligible events, "
          "%d admissible records, minimum score %d" %
          (universe["signed_path_count"],
           universe["distinct_induced_matrix_count"],
           universe["eligible_event_count"], records, score))


if __name__ == "__main__":
    main()
