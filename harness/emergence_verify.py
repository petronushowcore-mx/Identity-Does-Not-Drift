"""Independent replay for the discovered protected-covector certificate.

This module deliberately does not import emergence_search.py.  It rebuilds the
bounded path universe, induced matrices, canonical representatives, fixed-space
dimensions, the full admissible record-key space, its global minimum score and
deterministic tie-break winner, the map products, and both schedule traces from
the checked-in JSON certificate. Its negative controls tamper with one declared
dependency at a time and must all be rejected.

Deterministic, standard-library only, and safe under python -O.
"""

from copy import deepcopy
from fractions import Fraction
from itertools import product
import json
from math import gcd
from pathlib import Path


HERE = Path(__file__).resolve().parent
CERTIFICATE_PATH = HERE / "emergence_certificate.json"
EXPECTED_SCHEMA = "idnd-emergence-v1"
EXPECTED_SCOPE = "exhaustive within the declared bounded bouquet model"
EXPECTED_CARRIER = "one-vertex bouquet of two oriented loops"
EXPECTED_HOMOLOGY_BASIS = ("x", "y")
EXPECTED_MATRIX_CONVENTION = (
    "columns are abelianised images of x and y; cycles are column vectors; "
    "[P,Q] applies P first and Q second, yielding QP gamma"
)
EXPECTED_SELECTION_OBJECTIVE = (
    "minimum total image-word length over every eligible ordered generator pair, "
    "critical event, protected driver, and bounded primitive cycle; then canonical "
    "signed-word, event-role, driver, and primitive-cycle order"
)
EXPECTED_STEPS = ("x+", "y+", "x-", "y-")
VECTORS = {
    "x+": (1, 0),
    "y+": (0, 1),
    "x-": (-1, 0),
    "y-": (0, -1),
}
IDENTITY = ((1, 0), (0, 1))
BASELINE_MARKER = "emergence certificate replay: 17/17 OK"


def check(cond, msg="check failed"):
    if not cond:
        raise AssertionError(msg)


def _exact_fraction(value, label):
    check(type(value) is int or isinstance(value, str),
          "%s must use exact rational data" % label)
    try:
        return Fraction(value)
    except (ValueError, ZeroDivisionError) as exc:
        raise AssertionError("%s is not a valid rational: %s" % (label, exc))


def _matrix(value, label="matrix"):
    check(isinstance(value, list) and len(value) == 2,
          "%s must have two rows" % label)
    rows = []
    for row in value:
        check(isinstance(row, list) and len(row) == 2,
              "%s must be 2 by 2" % label)
        check(all(type(item) is int for item in row),
              "%s entries must be genuine integers" % label)
        rows.append(tuple(row))
    return tuple(rows)


def _vector(value, label="vector"):
    check(isinstance(value, list) and len(value) == 2
          and all(type(item) is int for item in value),
          "%s must be an integer pair" % label)
    return tuple(value)


def _det(matrix):
    return matrix[0][0] * matrix[1][1] - matrix[0][1] * matrix[1][0]


def _multiply(left, right):
    return tuple(tuple(sum(left[i][k] * right[k][j] for k in range(2))
                       for j in range(2)) for i in range(2))


def _apply(matrix, vector):
    return tuple(sum(matrix[i][j] * vector[j] for j in range(2))
                 for i in range(2))


def _period(covector, cycle):
    return covector[0] * cycle[0] + covector[1] * cycle[1]


def _rank(rows):
    nonzero = [row for row in rows if row != (0, 0)]
    if not nonzero:
        return 0
    pivot = nonzero[0]
    if any(pivot[0] * row[1] != pivot[1] * row[0]
           for row in nonzero[1:]):
        return 2
    return 1


def _constraints(matrix):
    return ((matrix[0][0] - 1, matrix[1][0]),
            (matrix[0][1], matrix[1][1] - 1))


def _fixed_dimension(matrices):
    equations = []
    for matrix in matrices:
        equations.extend(_constraints(matrix))
    return 2 - _rank(equations)


def _normalised_kernel(matrices):
    equations = []
    for matrix in matrices:
        equations.extend(_constraints(matrix))
    check(_rank(equations) == 1, "fixed-space kernel is not one-dimensional")
    a, b = next(row for row in equations if row != (0, 0))
    vector = (b, -a)
    divisor = gcd(abs(vector[0]), abs(vector[1]))
    vector = (vector[0] // divisor, vector[1] // divisor)
    if vector[0] < 0 or (vector[0] == 0 and vector[1] < 0):
        vector = (-vector[0], -vector[1])
    return vector


def _all_words(steps, maximum):
    words = [()]
    for length in range(1, maximum + 1):
        words.extend(tuple(word) for word in product(steps, repeat=length))
    return tuple(words)


def _word_vector(word):
    result = [0, 0]
    for token in word:
        check(token in VECTORS, "unknown signed path token")
        delta = VECTORS[token]
        result[0] += delta[0]
        result[1] += delta[1]
    return tuple(result)


def _induced(images):
    x_image, y_image = (_word_vector(images[0]), _word_vector(images[1]))
    return ((x_image[0], y_image[0]), (x_image[1], y_image[1]))


def _word_key(word, order):
    positions = {token: index for index, token in enumerate(order)}
    return len(word), tuple(positions[token] for token in word)


def _representative_key(images, order):
    return (len(images[0]) + len(images[1]),
            _word_key(images[0], order), _word_key(images[1], order))


def _rebuild_universe(steps, maximum):
    words = _all_words(steps, maximum)
    representatives = {}
    for images in product(words, repeat=2):
        images = tuple(tuple(word) for word in images)
        matrix = _induced(images)
        key = _representative_key(images, steps)
        old = representatives.get(matrix)
        if old is None or key < old[0]:
            representatives[matrix] = (key, images)
    return words, representatives


def _eligible(representatives):
    return {
        matrix: data for matrix, data in representatives.items()
        if matrix != IDENTITY and abs(_det(matrix)) == 1
        and _fixed_dimension((matrix,)) == 1
    }


def _event(record, expected_name, representatives):
    check(isinstance(record, dict) and record.get("name") == expected_name,
          "event role/name mismatch for %s" % expected_name)
    images_record = record.get("images")
    check(isinstance(images_record, dict)
          and set(images_record) == {"x", "y"},
          "%s images must declare x and y" % expected_name)
    images = (tuple(images_record["x"]), tuple(images_record["y"]))
    matrix = _matrix(record.get("matrix"), "%s matrix" % expected_name)
    check(_induced(images) == matrix,
          "%s signed paths do not induce its stored matrix" % expected_name)
    check(matrix in representatives, "%s matrix lies outside the universe" % expected_name)
    check(images == representatives[matrix][1],
          "event images are not the canonical representative for its matrix")
    length = len(images[0]) + len(images[1])
    check(record.get("total_image_word_length") == length,
          "%s image-word length mismatch" % expected_name)
    check(record.get("determinant") == _det(matrix),
          "%s determinant mismatch" % expected_name)
    check(record.get("fixed_space_dimension") == _fixed_dimension((matrix,)),
          "%s fixed-space dimension mismatch" % expected_name)
    check(_vector(record.get("primitive_fixed_covector"),
                  "%s fixed covector" % expected_name)
          == _normalised_kernel((matrix,)),
          "%s primitive fixed covector mismatch" % expected_name)
    return matrix, length


def _replay(covector, cycle, names, matrices):
    cycles = [cycle]
    periods = [_period(covector, cycle)]
    for name in names:
        check(name in matrices, "schedule references an unknown event")
        cycle = _apply(matrices[name], cycle)
        cycles.append(cycle)
        periods.append(_period(covector, cycle))
    return tuple(cycles), tuple(periods)


def _cycle_key(cycle):
    return (abs(cycle[0]) + abs(cycle[1]),
            max(abs(cycle[0]), abs(cycle[1])), cycle)


def _primitive_cycles(radius):
    cycles = []
    for x in range(-radius, radius + 1):
        for y in range(-radius, radius + 1):
            if (x, y) == (0, 0) or gcd(abs(x), abs(y)) != 1:
                continue
            if x < 0 or (x == 0 and y < 0):
                continue
            cycles.append((x, y))
    return tuple(sorted(cycles, key=_cycle_key))


def _event_key(matrix, representatives):
    representative_key, _ = representatives[matrix]
    return representative_key + (matrix,)


def _record_key(a, b, c, driver_name, gamma, representatives):
    return (
        sum(representatives[matrix][0][0] for matrix in (a, b, c)),
        _event_key(a, representatives),
        _event_key(b, representatives),
        _event_key(c, representatives),
        driver_name,
        _cycle_key(gamma),
    )


def _admissible_record_keys(eligible, representatives, radius):
    matrices = tuple(eligible)
    record_keys = []
    for a in matrices:
        for b in matrices:
            if a == b or _fixed_dimension((a, b)) != 1:
                continue
            if _multiply(a, b) == _multiply(b, a):
                continue
            eta = _normalised_kernel((a, b))
            for c in matrices:
                if c in (a, b) or _fixed_dimension((a, b, c)) != 0:
                    continue
                for driver_name, driver in (("A", a), ("B", b)):
                    for gamma in _primitive_cycles(radius):
                        if _period(eta, gamma) == 0:
                            continue
                        first_step = _apply(driver, gamma)
                        reverse_first_step = _apply(c, gamma)
                        if (_period(eta, first_step) == 0
                                or _period(eta, reverse_first_step) == 0):
                            continue
                        terminals = (
                            _period(eta, _apply(c, first_step)),
                            _period(eta, _apply(driver, reverse_first_step)),
                        )
                        if sum(value == 0 for value in terminals) != 1:
                            continue
                        record_keys.append(_record_key(
                            a, b, c, driver_name, gamma, representatives))
    return tuple(record_keys)


def verify_certificate(certificate):
    check(isinstance(certificate, dict), "certificate must be a JSON object")
    check(certificate.get("schema") == EXPECTED_SCHEMA, "certificate schema mismatch")
    check(certificate.get("scope") == EXPECTED_SCOPE,
          "certificate scope mismatch")
    model = certificate.get("model")
    check(isinstance(model, dict), "model declaration missing")
    check(model.get("carrier") == EXPECTED_CARRIER, "carrier declaration drift")
    check(tuple(model.get("homology_basis", ())) == EXPECTED_HOMOLOGY_BASIS,
          "homology-basis declaration drift")
    check(model.get("matrix_convention") == EXPECTED_MATRIX_CONVENTION,
          "matrix-convention declaration drift")
    steps = tuple(model.get("signed_step_order", ()))
    maximum = model.get("maximum_edge_image_word_length")
    radius = model.get("primitive_cycle_coordinate_radius")
    check(steps == EXPECTED_STEPS, "signed-step order drift")
    check(type(maximum) is int and maximum == 2, "word-length bound drift")
    check(type(radius) is int and radius == 2, "cycle-radius bound drift")

    words, representatives = _rebuild_universe(steps, maximum)
    eligible = _eligible(representatives)
    universe = certificate.get("universe", {})
    expected_counts = {
        "signed_path_count": len(words),
        "raw_map_count": len(words) ** 2,
        "distinct_induced_matrix_count": len(representatives),
        "eligible_event_count": len(eligible),
    }
    check(universe == expected_counts, "bounded-universe count mismatch")

    protected = certificate.get("protected_channel", {})
    generators = protected.get("generators")
    check(isinstance(generators, list) and len(generators) == 2,
          "protected channel must have two generators")
    a, length_a = _event(generators[0], "A", representatives)
    b, length_b = _event(generators[1], "B", representatives)
    critical = certificate.get("critical_extension", {})
    c, length_c = _event(critical.get("event"), "C", representatives)
    matrices = {"A": a, "B": b, "C": c}

    check(a in eligible and b in eligible and c in eligible,
          "certificate event is not individually eligible")
    check(_fixed_dimension((a, b)) == 1,
          "protected common fixed-space dimension is not one")
    check(protected.get("common_fixed_space_dimension") == 1,
          "stored protected fixed-space dimension mismatch")
    eta = _vector(protected.get("primitive_common_fixed_covector"),
                  "protected common covector")
    check(eta == _normalised_kernel((a, b)),
          "protected common covector does not replay")
    ab, ba = _multiply(a, b), _multiply(b, a)
    products = protected.get("products", {})
    check(_matrix(products.get("AB"), "AB product") == ab
          and _matrix(products.get("BA"), "BA product") == ba,
          "stored noncommutation products do not replay")
    check(ab != ba and protected.get("noncommuting") is True,
          "protected generators are not certified as noncommuting")
    check(_fixed_dimension((a, b, c)) == 0,
          "critical event does not collapse the protected fixed space")
    check(critical.get("extended_common_fixed_space_dimension") == 0,
          "stored critical fixed-space dimension mismatch")

    admissible_record_keys = _admissible_record_keys(eligible, representatives, radius)
    check(admissible_record_keys, "independent replay found no admissible record")
    selection = certificate.get("selection", {})
    check(selection.get("objective") == EXPECTED_SELECTION_OBJECTIVE,
          "selection-objective declaration drift")
    check(selection.get("exhaustive_admissible_record_count")
          == len(admissible_record_keys),
          "exhaustive admissible-record count mismatch")
    score = selection.get("minimum_total_image_word_length")
    minimum_record_key = min(admissible_record_keys)
    check(score == length_a + length_b + length_c
          and score == minimum_record_key[0],
          "minimum image-word score is not global in the bounded model")

    order_effect = certificate.get("order_effect", {})
    gamma = _vector(order_effect.get("initial_cycle"), "initial cycle")
    check(max(abs(gamma[0]), abs(gamma[1])) <= radius
          and gcd(abs(gamma[0]), abs(gamma[1])) == 1
          and (gamma[0] > 0 or (gamma[0] == 0 and gamma[1] > 0)),
          "initial cycle is not a canonical primitive cycle in the search bound")
    check(order_effect.get("initial_period") == _period(eta, gamma) != 0,
          "initial witness period mismatch")

    context = order_effect.get("shared_schedule_context", {})
    n_channels, capacity = context.get("channel_count"), context.get("capacity")
    origin = context.get("channel_index_origin")
    paper_origin = context.get("paper_channel_index_origin")
    active_sets = context.get("active_sets")
    increments = context.get("budget_increments")
    check(type(n_channels) is int and type(capacity) is int
          and 1 <= capacity < n_channels,
          "shared schedule capacity declaration invalid")
    check(type(origin) is int and origin == 0
          and type(paper_origin) is int and paper_origin == 1,
          "schedule channel-index correspondence invalid")
    check(isinstance(active_sets, list) and isinstance(increments, list)
          and len(active_sets) == len(increments) == 3,
          "shared schedule window declaration invalid")
    check(all(isinstance(active, list) and len(active) <= capacity
              and len(active) == len(set(active))
              and all(type(channel) is int
                      and origin <= channel < origin + n_channels
                      for channel in active) for active in active_sets),
          "shared schedule violates capacity or channel typing")
    check(set(channel for active in active_sets for channel in active)
          == set(range(origin, origin + n_channels))
          and context.get("full_arsenal_coverage") is True,
          "shared schedule does not cover the full arsenal")
    exact_increments = tuple(_exact_fraction(value, "budget increment")
                             for value in increments)
    check(all(value >= 0 for value in exact_increments),
          "shared budget increments must be exact and non-negative")

    schedules = order_effect.get("schedules")
    check(isinstance(schedules, list) and len(schedules) == 2,
          "order effect needs two schedules")
    first_events = schedules[0].get("events")
    second_events = schedules[1].get("events")
    check(isinstance(first_events, list) and isinstance(second_events, list)
          and len(first_events) == len(second_events) == 2,
          "each order schedule must contain two events")
    driver = order_effect.get("protected_generator_used")
    check(driver in ("A", "B") and first_events == [driver, "C"]
          and second_events[0] == "C",
          "protected-generator schedule role mismatch")
    selected_record_key = _record_key(
        a, b, c, driver, gamma, representatives)
    check(selected_record_key == minimum_record_key,
          "selected certificate record is not the canonical global argmin")
    check(sorted(first_events) == sorted(second_events),
          "order schedules do not use the same event multiset")
    replayed = []
    for schedule in schedules:
        cycles, periods = _replay(eta, gamma, schedule["events"], matrices)
        check(cycles == tuple(tuple(cycle) for cycle in schedule.get("cycle_trace", ())),
              "certificate cycle trace does not replay")
        check(periods == tuple(schedule.get("period_trace", ())),
              "certificate period trace does not replay")
        check(len(active_sets) == len(schedule["events"]) + 1,
              "shared schedule windows do not match event count")
        replayed.append(periods)
    check(all(periods[1] != 0 for periods in replayed),
          "one event alone annihilates the selected initial pairing")
    terminal_zero_count = sum(periods[-1] == 0 for periods in replayed)
    check(terminal_zero_count == 1
          and order_effect.get("terminal_zero_count") == 1,
          "order effect must have exactly one zero terminal period")
    check(order_effect.get("same_event_multiset") is True,
          "same-event-multiset declaration missing")
    return {
        "paths": len(words),
        "matrices": len(representatives),
        "eligible": len(eligible),
        "score": score,
    }


def _load():
    check(CERTIFICATE_PATH.is_file(), "emergence certificate missing")
    return json.loads(CERTIFICATE_PATH.read_text(encoding="utf-8"))


def _must_reject(original, name, mutate):
    damaged = deepcopy(original)
    mutate(damaged)
    try:
        verify_certificate(damaged)
    except AssertionError:
        return name
    raise AssertionError("tamper %s must be rejected" % name)


def selftest():
    original = _load()
    verify_certificate(original)
    cases = ["baseline certificate replay"]

    cases.append(_must_reject(
        original, "schema mismatch",
        lambda data: data.__setitem__("schema", "wrong-schema")))
    cases.append(_must_reject(
        original, "scope mismatch",
        lambda data: data.__setitem__("scope", "wrong-scope")))
    cases.append(_must_reject(
        original, "carrier mismatch",
        lambda data: data["model"].__setitem__("carrier", "wrong-carrier")))
    cases.append(_must_reject(
        original, "homology-basis mismatch",
        lambda data: data["model"].__setitem__("homology_basis", ["y", "x"])))
    cases.append(_must_reject(
        original, "matrix-convention mismatch",
        lambda data: data["model"].__setitem__(
            "matrix_convention", "wrong-convention")))
    cases.append(_must_reject(
        original, "selection-objective mismatch",
        lambda data: data["selection"].__setitem__("objective", "wrong-objective")))

    def noncanonical_path(data):
        data["protected_channel"]["generators"][1]["images"]["x"] = ["y+", "x+"]
    cases.append(_must_reject(original, "canonical-path mismatch", noncanonical_path))

    def wrong_common_covector(data):
        data["protected_channel"]["primitive_common_fixed_covector"] = [0, 1]
    cases.append(_must_reject(original, "common-covector mismatch", wrong_common_covector))

    def wrong_product(data):
        data["protected_channel"]["products"]["AB"][1][0] += 1
    cases.append(_must_reject(original, "product mismatch", wrong_product))

    def wrong_collapse_dimension(data):
        data["critical_extension"]["extended_common_fixed_space_dimension"] = 1
    cases.append(_must_reject(original, "collapse-dimension mismatch",
                              wrong_collapse_dimension))

    def mismatched_multiset(data):
        eta = tuple(data["protected_channel"]["primitive_common_fixed_covector"])
        gamma = tuple(data["order_effect"]["initial_cycle"])
        event_records = (data["protected_channel"]["generators"]
                         + [data["critical_extension"]["event"]])
        matrices = {record["name"]: tuple(tuple(row) for row in record["matrix"])
                    for record in event_records}
        schedule = data["order_effect"]["schedules"][1]
        schedule["events"] = ["C", "A"]
        cycles, periods = _replay(eta, gamma, schedule["events"], matrices)
        schedule["cycle_trace"] = [list(cycle) for cycle in cycles]
        schedule["period_trace"] = list(periods)
    cases.append(_must_reject(original, "event-multiset mismatch", mismatched_multiset))

    def wrong_channel_origin(data):
        data["order_effect"]["shared_schedule_context"]["channel_index_origin"] = 1
    cases.append(_must_reject(original, "channel-index mismatch",
                              wrong_channel_origin))

    def inexact_budget_increment(data):
        data["order_effect"]["shared_schedule_context"]["budget_increments"][0] = 1 / 3
    cases.append(_must_reject(original, "exact-budget mismatch",
                              inexact_budget_increment))

    def wrong_period_trace(data):
        data["order_effect"]["schedules"][1]["period_trace"][1] -= 1
    cases.append(_must_reject(original, "period-trace mismatch", wrong_period_trace))

    def noncanonical_argmin(data):
        protected = data["protected_channel"]
        first, second = protected["generators"]
        protected["generators"] = [second, first]
        protected["generators"][0]["name"] = "A"
        protected["generators"][1]["name"] = "B"
        products = protected["products"]
        products["AB"], products["BA"] = products["BA"], products["AB"]
        role_swap = {"A": "B", "B": "A", "C": "C"}
        order_effect = data["order_effect"]
        order_effect["protected_generator_used"] = role_swap[
            order_effect["protected_generator_used"]]
        for schedule in order_effect["schedules"]:
            schedule["events"] = [role_swap[name] for name in schedule["events"]]
    cases.append(_must_reject(
        original, "canonical-argmin mismatch", noncanonical_argmin))

    def wrong_minimum(data):
        data["selection"]["minimum_total_image_word_length"] += 1
    cases.append(_must_reject(original, "minimum-score mismatch", wrong_minimum))

    check(len(cases) == 17, "certificate replay selftest count drift")
    return cases


if __name__ == "__main__":
    rows = selftest()
    for row in rows:
        print(" ", row + ": OK")
    print(BASELINE_MARKER)
