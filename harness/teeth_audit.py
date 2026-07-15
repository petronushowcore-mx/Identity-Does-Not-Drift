"""Real-source mutation gate for the Identity Does Not Drift harness.

Every row edits one exact site in a temporary copy of an actual executable and
runs that copy as a separate process. No alternate fixture implementation and
no in-memory monkeypatching are used. A load-bearing mutation must make the real
selftest RED; an invariant-preserving mutation must SURVIVE. Exact one-match
anchors make source drift fail closed.

Deterministic, standard-library only, and safe under python -O.
"""

from dataclasses import dataclass
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
CERTIFICATE = HERE / "emergence_certificate.json"
SOURCE_MARKERS = {
    "switch_transport.py": "switch_transport selftest: 10/10 OK",
    "emergence_search.py": "emergence search: PASS:",
    "emergence_verify.py": "emergence certificate replay: 17/17 OK",
}
SWITCH_MARKER = SOURCE_MARKERS["switch_transport.py"]


def check(cond, msg="check failed"):
    if not cond:
        raise AssertionError(msg)


@dataclass(frozen=True)
class Mutation:
    name: str
    before: str
    after: str
    expected: str
    source: str = "switch_transport.py"


MUTATIONS = (
    Mutation(
        "exact-data float/bool guard removed",
        "    check(not isinstance(value, (float, bool)),\n"
        "          \"%s must use exact rational data\" % label)",
        "    check(True,\n"
        "          \"%s must use exact rational data\" % label)",
        "RED",
    ),
    Mutation(
        "witness denominator accumulation erased",
        "        q = lcm(q, exact_fraction(value, \"witness datum\").denominator)",
        "        q = q",
        "RED",
    ),
    Mutation(
        "capacity constructor admits k equals N",
        "              and 1 <= k < n_channels,",
        "              and 1 <= k <= n_channels,",
        "RED",
    ),
    Mutation(
        "per-window capacity guard removed",
        "        check(len(active_list) <= self.k, \"capacity violated: |A_j| > k\")",
        "        check(True, \"capacity violated: |A_j| > k\")",
        "RED",
    ),
    Mutation(
        "non-negative budget guard removed",
        "        check(all(i >= 0 for i in exact_inc.values()),\n"
        "              \"burden increments are prefix differences: non-negative\")",
        "        check(True,\n"
        "              \"burden increments are prefix differences: non-negative\")",
        "RED",
    ),
    Mutation(
        "coverage union erased",
        "            covered.update(active)",
        "            covered.update(())",
        "RED",
    ),
    Mutation(
        "edge-path continuity guard removed",
        "                check(pos == (t if sgn == +1 else h),\n"
        "                      \"not a graph map: edge-path breaks before edge %r\" % ep)",
        "                check(True,\n"
        "                      \"not a graph map: edge-path breaks before edge %r\" % ep)",
        "RED",
    ),
    Mutation(
        "mapped-head terminal guard removed",
        "            check(pos == vmap[head],\n"
        "                  \"not a graph map: edge-path ends off the mapped head\")",
        "            check(True,\n"
        "                  \"not a graph map: edge-path ends off the mapped head\")",
        "RED",
    ),
    Mutation(
        "accepted switch keeps caller edge map",
        "        self.switches.append((dict(vmap), sealed_emap))",
        "        self.switches.append((dict(vmap), emap))",
        "RED",
    ),
    Mutation(
        "schedule shape guard removed",
        "        check(len(self.switches) == len(self.windows) - 1,\n"
        "              \"schedule shape: m windows need m-1 switches\")",
        "        check(True,\n"
        "              \"schedule shape: m windows need m-1 switches\")",
        "RED",
    ),
    Mutation(
        "full-coverage gate disabled",
        "        if require_full_coverage:",
        "        if False and require_full_coverage:",
        "RED",
    ),
    Mutation(
        "input recurrence cycle guard removed",
        "        self.M.check_cycle(gamma)",
        "        check(True, \"input recurrence cycle guard bypassed\")",
        "RED",
    ),
    Mutation(
        "witness-bearing precondition removed",
        "        check(period(eta, gamma) != 0, \"witness-bearing precondition\")",
        "        check(True, \"witness-bearing precondition\")",
        "RED",
    ),
    Mutation(
        "budget accumulator erased",
        "            spent += sum(inc.get(c, F(0)) for c in active)",
        "            spent += F(0)",
        "RED",
    ),
    Mutation(
        "pushforward orientation sign erased",
        "            out[ep] = out.get(ep, 0) + c * sgn",
        "            out[ep] = out.get(ep, 0) + c",
        "RED",
    ),
    Mutation(
        "tunnel positive-orientation guard removed",
        "        if type(sgn) is not int or sgn != +1:",
        "        if type(sgn) is not int:",
        "RED",
    ),
    Mutation(
        "period cycle coefficient erased",
        "        total += val * c",
        "        total += val",
        "RED",
    ),
    Mutation(
        "denominator iteration order reversed",
        "    for value in eta.values():",
        "    for value in reversed(list(eta.values())):",
        "SURVIVE",
    ),
    Mutation(
        "protected common fixed-space filter disabled",
        "            if common_fixed_dimension((a.matrix, b.matrix)) != 1:\n"
        "                continue",
        "            if False:\n"
        "                continue",
        "RED",
        source="emergence_search.py",
    ),
    Mutation(
        "single-event nonzero discriminator disabled",
        "                        if first[1][1] == 0 or second[1][1] == 0:\n"
        "                            continue",
        "                        if False:\n"
        "                            continue",
        "RED",
        source="emergence_search.py",
    ),
    Mutation(
        "protected covector injected instead of discovered",
        "            eta = common_fixed_covector((a.matrix, b.matrix))",
        "            eta = (1, 0)",
        "RED",
        source="emergence_search.py",
    ),
    Mutation(
        "global pair enumeration narrowed by determinant",
        "    records = []\n"
        "    for a in eligible:\n"
        "        for b in eligible:\n"
        "            if a == b:\n"
        "                continue",
        "    records = []\n"
        "    for a in tuple(event for event in eligible\n"
        "                   if determinant(event.matrix) == -1):\n"
        "        for b in tuple(event for event in eligible\n"
        "                       if determinant(event.matrix) == 1):\n"
        "            if a == b:\n"
        "                continue",
        "RED",
        source="emergence_search.py",
    ),
    Mutation(
        "exact schedule rational guard removed",
        "    check(type(value) is int or isinstance(value, str),\n"
        "          \"%s must use exact rational data\" % label)",
        "    check(True,\n"
        "          \"%s must use exact rational data\" % label)",
        "RED",
        source="emergence_verify.py",
    ),
    Mutation(
        "canonical path representative guard removed",
        "    check(images == representatives[matrix][1],\n"
        "          \"event images are not the canonical representative for its matrix\")",
        "    check(True,\n"
        "          \"event images are not the canonical representative for its matrix\")",
        "RED",
        source="emergence_verify.py",
    ),
    Mutation(
        "canonical global argmin guard removed",
        "    check(selected_record_key == minimum_record_key,\n"
        "          \"selected certificate record is not the canonical global argmin\")",
        "    check(True,\n"
        "          \"selected certificate record is not the canonical global argmin\")",
        "RED",
        source="emergence_verify.py",
    ),
    Mutation(
        "same-event-multiset replay guard removed",
        "    check(sorted(first_events) == sorted(second_events),\n"
        "          \"order schedules do not use the same event multiset\")",
        "    check(True,\n"
        "          \"order schedules do not use the same event multiset\")",
        "RED",
        source="emergence_verify.py",
    ),
    Mutation(
        "period-trace replay guard removed",
        "        check(periods == tuple(schedule.get(\"period_trace\", ())),\n"
        "              \"certificate period trace does not replay\")",
        "        check(True,\n"
        "              \"certificate period trace does not replay\")",
        "RED",
        source="emergence_verify.py",
    ),
    Mutation(
        "certificate scope guard removed",
        "    check(certificate.get(\"scope\") == EXPECTED_SCOPE,\n"
        "          \"certificate scope mismatch\")",
        "    check(True,\n"
        "          \"certificate scope mismatch\")",
        "RED",
        source="emergence_verify.py",
    ),
    Mutation(
        "certificate carrier guard removed",
        "    check(model.get(\"carrier\") == EXPECTED_CARRIER, "
        "\"carrier declaration drift\")",
        "    check(True, \"carrier declaration drift\")",
        "RED",
        source="emergence_verify.py",
    ),
    Mutation(
        "certificate homology-basis guard removed",
        "    check(tuple(model.get(\"homology_basis\", ())) "
        "== EXPECTED_HOMOLOGY_BASIS,\n"
        "          \"homology-basis declaration drift\")",
        "    check(True,\n"
        "          \"homology-basis declaration drift\")",
        "RED",
        source="emergence_verify.py",
    ),
    Mutation(
        "certificate matrix-convention guard removed",
        "    check(model.get(\"matrix_convention\") "
        "== EXPECTED_MATRIX_CONVENTION,\n"
        "          \"matrix-convention declaration drift\")",
        "    check(True,\n"
        "          \"matrix-convention declaration drift\")",
        "RED",
        source="emergence_verify.py",
    ),
    Mutation(
        "certificate selection-objective guard removed",
        "    check(selection.get(\"objective\") "
        "== EXPECTED_SELECTION_OBJECTIVE,\n"
        "          \"selection-objective declaration drift\")",
        "    check(True,\n"
        "          \"selection-objective declaration drift\")",
        "RED",
        source="emergence_verify.py",
    ),
    Mutation(
        "complete vertex-map guard removed",
        "        check(set(vmap) == set(self.M.V),\n"
        "              \"switch vmap must declare every carrier vertex exactly once\")",
        "        check(True,\n"
        "              \"switch vmap must declare every carrier vertex exactly once\")",
        "RED",
    ),
    Mutation(
        "complete pushforward edge-map guard removed",
        "    check(set(emap) == set(range(len(M.E))),\n"
        "          \"pushforward requires an explicit image for every carrier edge\")",
        "    check(True,\n"
        "          \"pushforward requires an explicit image for every carrier edge\")",
        "RED",
    ),
)


EVIDENCE = {
    "exact-data float/bool guard removed": "float budget increments must be rejected",
    "witness denominator accumulation erased": "common denominator 2 must declare the 1/2 lattice",
    "capacity constructor admits k equals N": "capacity k = N must be rejected",
    "per-window capacity guard removed": "capacity-violating window must be rejected",
    "non-negative budget guard removed": "negative budget increments must be rejected",
    "coverage union erased": "the declared full arsenal must be covered",
    "edge-path continuity guard removed": "internally discontinuous edge-path must be rejected",
    "mapped-head terminal guard removed": "edge-path ending off the mapped head must be rejected",
    "accepted switch keeps caller edge map": "accepted switch data must be sealed against caller mutation",
    "schedule shape guard removed": "two windows without a switch must be rejected",
    "full-coverage gate disabled": "partial schedule must fail the coverage gate",
    "input recurrence cycle guard removed": "non-cycle recurrence must be rejected at run time",
    "witness-bearing precondition removed": "non-witness-bearing recurrence must be rejected",
    "budget accumulator erased": "budget ledger must strictly accumulate window over window",
    "pushforward orientation sign erased": "reflection must carry period 3 to -3, sign-exact",
    "tunnel positive-orientation guard removed": "reversed edge is not a tunnel and must be caught",
    "period cycle coefficient erased": "reflection must carry period 3 to -3, sign-exact",
    "denominator iteration order reversed": SWITCH_MARKER,
    "protected common fixed-space filter disabled":
        "common fixed-covector space must have dimension one",
    "single-event nonzero discriminator disabled":
        "each event alone must preserve a non-zero initial pairing",
    "protected covector injected instead of discovered":
        "search source must discover rather than inject the protected covector",
    "global pair enumeration narrowed by determinant":
        "discovered certificate differs from checked-in certificate",
    "exact schedule rational guard removed":
        "tamper exact-budget mismatch must be rejected",
    "canonical path representative guard removed":
        "tamper canonical-path mismatch must be rejected",
    "canonical global argmin guard removed":
        "tamper canonical-argmin mismatch must be rejected",
    "same-event-multiset replay guard removed":
        "tamper event-multiset mismatch must be rejected",
    "period-trace replay guard removed":
        "tamper period-trace mismatch must be rejected",
    "certificate scope guard removed":
        "tamper scope mismatch must be rejected",
    "certificate carrier guard removed":
        "tamper carrier mismatch must be rejected",
    "certificate homology-basis guard removed":
        "tamper homology-basis mismatch must be rejected",
    "certificate matrix-convention guard removed":
        "tamper matrix-convention mismatch must be rejected",
    "certificate selection-objective guard removed":
        "tamper selection-objective mismatch must be rejected",
    "complete vertex-map guard removed":
        "incomplete vertex map must be rejected",
    "complete pushforward edge-map guard removed":
        "incomplete direct pushforward map must be rejected",
}


def _command(path):
    mode = ["-O"] if sys.flags.optimize else []
    return [sys.executable] + mode + [str(path)]


def _run(path):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run(
        _command(path),
        cwd=path.parent,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=20,
        check=False,
    )


def _verdict(proc, marker):
    if proc.returncode == 0 and marker in proc.stdout:
        return "SURVIVE"
    return "RED"


def _detail(proc):
    lines = (proc.stderr + "\n" + proc.stdout).strip().splitlines()
    return lines[-1][:140] if lines else "no output"


def _mutated_source(source, mutation):
    count = source.count(mutation.before)
    check(count == 1, "%s: anchor count must be 1, got %d" % (mutation.name, count))
    check(mutation.before != mutation.after, "%s: mutation is a no-op" % mutation.name)
    mutated = source.replace(mutation.before, mutation.after, 1)
    try:
        compile(mutated, mutation.name, "exec")
    except SyntaxError as exc:
        raise AssertionError("%s: mutation is not syntactically valid: %s" %
                             (mutation.name, exc))
    return mutated


def run(verbose=True):
    check(set(EVIDENCE) == {mutation.name for mutation in MUTATIONS},
          "mutation evidence registry drift")
    check(all(mutation.source in SOURCE_MARKERS for mutation in MUTATIONS),
          "mutation source registry drift")

    sources = {}
    for source_name in sorted({mutation.source for mutation in MUTATIONS}):
        source_path = HERE / source_name
        sources[source_name] = source_path.read_text(encoding="utf-8")
        baseline = _run(source_path)
        check(_verdict(baseline, SOURCE_MARKERS[source_name]) == "SURVIVE",
              "unmutated %s must pass before mutation: %s" %
              (source_name, _detail(baseline)))

    rows = []
    for mutation in MUTATIONS:
        mutated = _mutated_source(sources[mutation.source], mutation)
        with tempfile.TemporaryDirectory(prefix="idnd-mutant-") as tmp:
            mutant = Path(tmp) / mutation.source
            mutant.write_text(mutated, encoding="utf-8")
            shutil.copy2(CERTIFICATE, Path(tmp) / CERTIFICATE.name)
            proc = _run(mutant)
        actual = _verdict(proc, SOURCE_MARKERS[mutation.source])
        output = proc.stderr + "\n" + proc.stdout
        evidence_ok = EVIDENCE[mutation.name] in output
        ok = actual == mutation.expected and evidence_ok
        rows.append((mutation.name, mutation.expected, actual, ok, _detail(proc)))
        if verbose:
            print("  %-44s expect %-7s got %-7s %s" %
                  (mutation.name, mutation.expected, actual, "OK" if ok else "MISMATCH"))
            if not ok:
                print("    " + _detail(proc))
    return rows


def selftest(verbose=False):
    rows = run(verbose=verbose)
    bad = [row for row in rows if not row[3]]
    check(not bad, "%d mutation prediction(s) failed: %r" % (len(bad), bad))
    reds = sum(1 for row in rows if row[2] == "RED")
    survives = sum(1 for row in rows if row[2] == "SURVIVE")
    return len(rows), reds, survives


if __name__ == "__main__":
    print("baselines: all real executable selftests pass")
    total, reds, survives = selftest(verbose=True)
    print("real-source mutation audit: %d/%d predictions matched "
          "(%d RED, %d SURVIVE)" % (total, total, reds, survives))

