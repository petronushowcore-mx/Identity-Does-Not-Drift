"""switch_transport.py -- finite-state verification for "Identity Does Not Drift".

Verifies the note's two derived statements and one architectural premise on
declared fixtures:

  Lemma 4.2 (Switching preserves identity): a schedule whose every transition is
      TUNNELLED (identity graph map on the identity carrier M) is witness-preserving
      with constant transported period, regardless of budget drift in the channels.
  Proposition 5.1 (No sub-quantum accumulation): with integral or common-denominator
      rational witness data, the witness observable is lattice-valued. Non-tunnelled
      events may change a non-zero period (3 -> -3 or 3 -> 9); what is forbidden is
      off-lattice, sub-quantum wear.
  Section 2 premise: strict capacity forces scheduling only when full-arsenal
      coverage is also required. Coverage is therefore an explicit executable gate.

Negative controls are inline and are exercised again by the sibling real-source
mutation gate:
  S0 shows that k < N alone does not imply full coverage and rejects a run that
     claims full-arsenal execution without covering every declared channel;
  S3 replaces one switch by a collapse -> the witness is annihilated by a jump
     at that switch (period 3 -> 0, no intermediate value ever observed);
  S4b drives an orientation-reversing automorphism (period 3 -> -3);
  S5 exhaustively enumerates the reachable set {0, 3} for a finite fixture;
  S5b drives a degree-3 self-map (9, 27, ...) to separate lattice membership
     from finiteness;
  S5c verifies a rational 1/q witness lattice exactly, with no float arithmetic;
  S6 rejects malformed carriers, cycles, schedules, witnesses, budgets, and graph
     maps, including ghost data and declarations that only look tunnelled.

Self-contained and stdlib-only: the minimal graph/pairing machinery below mirrors
the ONTOSigma XIV/XV harness conventions (exact Fraction arithmetic, raise-based
checks that survive python -O) without importing across bundles.

Usage:
  python switch_transport.py     (exits non-zero on any failing check)
  python teeth_audit.py          (mutates temporary copies of this real source)
  python check_bundle.py         (runs executable and document-drift gates)
"""

from fractions import Fraction as F
from math import gcd


def check(cond, msg="check failed"):
    if not cond:
        raise AssertionError(msg)


def exact_fraction(value, label):
    """Convert declared exact data to Fraction; binary floats and booleans fail."""
    check(not isinstance(value, (float, bool)),
          "%s must use exact rational data" % label)
    try:
        return F(value)
    except (TypeError, ValueError, ZeroDivisionError):
        raise AssertionError("%s is not rational data" % label)


def lcm(a, b):
    return abs(a * b) // gcd(a, b)


def witness_quantum(eta):
    """Smallest declared 1/q lattice containing every witness cochain value."""
    q = 1
    for value in eta.values():
        q = lcm(q, exact_fraction(value, "witness datum").denominator)
    return F(1, q)


# -- minimal carrier machinery (mirror of the XV conventions) ----------------

class Carrier:
    """Finite oriented graph: vertices (hashables), edges as (tail, head) list.
    A 1-cochain is {edge_index: Fraction}; a 1-cycle is {edge_index: int}."""

    def __init__(self, V, E):
        self.V = list(V)
        self.E = list(E)
        try:
            unique_vertices = set(self.V)
        except TypeError:
            raise AssertionError("carrier vertices must be hashable")
        check(len(self.V) == len(unique_vertices), "carrier vertices must be unique")
        for edge in self.E:
            check(isinstance(edge, (tuple, list)) and len(edge) == 2,
                  "each carrier edge must be a (tail, head) pair")
            check(edge[0] in self.V and edge[1] in self.V,
                  "carrier edge references a ghost endpoint")

    def check_cycle(self, z):
        """Every vertex's signed in/out flow balances -- z is a genuine 1-cycle."""
        check(isinstance(z, dict), "a cycle must be an edge-to-integer dictionary")
        flow = {v: 0 for v in self.V}
        for e, c in z.items():
            check(isinstance(e, int) and not isinstance(e, bool)
                  and 0 <= e < len(self.E),
                  "cycle references a ghost edge %r" % e)
            check(isinstance(c, int) and not isinstance(c, bool),
                  "cycle coefficients must be genuine integers")
            t, h = self.E[e]
            flow[t] -= c
            flow[h] += c
        check(all(f == 0 for f in flow.values()), "not a cycle: unbalanced flow")


def period(eta, z):
    """<eta, z> -- signed edge-sum, exact over Q (floats rejected)."""
    check(isinstance(eta, dict), "a cochain must be an edge-to-value dictionary")
    check(isinstance(z, dict), "a cycle must be an edge-to-integer dictionary")
    total = F(0)
    for e, c in z.items():
        check(isinstance(c, int) and not isinstance(c, bool),
              "cycle coefficients must be genuine integers")
        val = exact_fraction(eta.get(e, F(0)), "cochain value")
        total += val * c
    return total


def pushforward(M, emap, z):
    """phi_* z under a total edge-image declaration on the carrier M."""
    check(isinstance(emap, dict), "pushforward edge map must be a dictionary")
    check(set(emap) == set(range(len(M.E))),
          "pushforward requires an explicit image for every carrier edge")
    M.check_cycle(z)
    out = {}
    for e, c in z.items():
        for ep, sgn in emap[e]:
            out[ep] = out.get(ep, 0) + c * sgn
    return {k: c for k, c in out.items() if c != 0}


def identity_emap(M):
    return {i: [(i, +1)] for i in range(len(M.E))}


def is_tunnelled(M, vmap, emap):
    """Definition 4.1 checked on declared finite data: the carrier restriction
    of the switch is exactly the identity graph map on M, with no ghost data."""
    if not isinstance(vmap, dict) or not isinstance(emap, dict):
        return False
    if set(vmap) != set(M.V):
        return False
    if any(vmap[v] != v for v in M.V):
        return False
    if set(emap) != set(range(len(M.E))):
        return False
    for i in range(len(M.E)):
        path = emap[i]
        if not isinstance(path, (list, tuple)) or len(path) != 1:
            return False
        step = path[0]
        if not isinstance(step, (list, tuple)) or len(step) != 2:
            return False
        ep, sgn = step
        if type(ep) is not int or ep != i:
            return False
        if type(sgn) is not int or sgn != +1:
            return False
    return True


# -- schedule machinery -------------------------------------------------------

class Schedule:
    """Windows with active channel sets under a capacity bound k, plus a
    transition (vmap, emap on the identity carrier) between consecutive windows.
    Budget: each window adds a declared increment to each active channel
    (prefix-difference discipline; monotone, never refunded)."""

    def __init__(self, M, n_channels, k):
        check(isinstance(n_channels, int) and not isinstance(n_channels, bool)
              and n_channels > 1,
              "N must be an integer greater than one")
        check(isinstance(k, int) and not isinstance(k, bool)
              and 1 <= k < n_channels,
              "capacity bound must satisfy 1 <= k < N")
        self.M, self.N, self.k = M, n_channels, k
        self.windows = []       # (active_set, {channel: increment})
        self.switches = []      # (vmap, emap) between consecutive windows

    def add_window(self, active, increments):
        check(isinstance(increments, dict),
              "budget increments must be a channel-to-value dictionary")
        try:
            active_list = list(active)
        except TypeError:
            raise AssertionError("active channels must be iterable")
        check(all(type(c) is int and 0 <= c < self.N for c in active_list),
              "ghost channel in active set")
        check(len(active_list) == len(set(active_list)),
              "active channel declarations must not contain duplicates")
        check(len(active_list) <= self.k, "capacity violated: |A_j| > k")
        check(all(type(c) is int and 0 <= c < self.N for c in increments),
              "ghost channel in budget increments")
        active_set = set(active_list)
        check(all(c in active_set for c in increments),
              "budget increment declared for an inactive channel")
        exact_inc = {c: exact_fraction(i, "budget increment")
                     for c, i in increments.items()}
        check(all(i >= 0 for i in exact_inc.values()),
              "burden increments are prefix differences: non-negative")
        self.windows.append((active_set, exact_inc))

    def has_full_coverage(self):
        covered = set()
        for active, _ in self.windows:
            covered.update(active)
        return covered == set(range(self.N))

    def add_switch(self, vmap, emap):
        """A switch declaration is accepted only as a genuine graph map on the
        carrier: every edge-path must run from the mapped tail to the mapped
        head (sign -1 traverses an edge backwards). Lying declarations are
        rejected here -- the mechanical form of the section-7 audit."""
        check(isinstance(vmap, dict) and isinstance(emap, dict),
              "switch maps must be dictionaries")
        check(set(vmap) == set(self.M.V),
              "switch vmap must declare every carrier vertex exactly once")
        check(set(emap) == set(range(len(self.M.E))),
              "switch emap must declare every carrier edge exactly once")
        for v, w in vmap.items():
            check(v in self.M.V, "switch vmap references a ghost vertex %r" % v)
            check(w in self.M.V, "switch vmap targets a ghost vertex %r" % w)
        for e in emap:
            check(type(e) is int and 0 <= e < len(self.M.E),
                  "switch emap references a ghost source edge %r" % e)
        for e in range(len(self.M.E)):
            path = emap[e]   # an explicit [] is a declared edge collapse
            check(isinstance(path, (list, tuple)),
                  "switch edge image must be a declared edge-path")
            tail, head = self.M.E[e]
            pos = vmap[tail]
            for step in path:
                check(isinstance(step, (list, tuple)) and len(step) == 2,
                      "each edge-path step must be a (destination, sign) pair")
                ep, sgn = step
                check(type(ep) is int and 0 <= ep < len(self.M.E),
                      "switch emap references a ghost destination edge %r" % ep)
                check(type(sgn) is int and sgn in (+1, -1),
                      "switch emap carries an illegal sign %r" % sgn)
                t, h = self.M.E[ep]
                check(pos == (t if sgn == +1 else h),
                      "not a graph map: edge-path breaks before edge %r" % ep)
                pos = h if sgn == +1 else t
            check(pos == vmap[head],
                  "not a graph map: edge-path ends off the mapped head")
        sealed_emap = {
            e: [tuple(step) for step in path] for e, path in emap.items()
        }
        self.switches.append((dict(vmap), sealed_emap))

    def run(self, eta, gamma, require_full_coverage=False):
        """Returns (per-window transported periods, cumulative budget per window).
        The witness ledger and the budget ledger are computed side by side --
        the two-ledgers exhibit of section 3. Full coverage is an explicit gate."""
        check(isinstance(require_full_coverage, bool),
              "coverage gate must be a boolean")
        check(isinstance(eta, dict), "witness data must be a dictionary")
        check(isinstance(gamma, dict), "recurrence-cycle data must be a dictionary")
        check(len(self.windows) > 0, "a schedule needs at least one window")
        check(len(self.switches) == len(self.windows) - 1,
              "schedule shape: m windows need m-1 switches")
        if require_full_coverage:
            check(self.has_full_coverage(),
                  "full-arsenal execution must cover every declared channel")
        check(all(isinstance(e, int) and not isinstance(e, bool)
                  and 0 <= e < len(self.M.E) for e in eta),
              "witness cochain references a ghost edge")
        witness_quantum(eta)   # validates exact data and computes its 1/q lattice
        self.M.check_cycle(gamma)
        check(period(eta, gamma) != 0, "witness-bearing precondition")
        periods, budgets = [], []
        z = dict(gamma)
        spent = F(0)
        for j, (active, inc) in enumerate(self.windows):
            spent += sum(inc.get(c, F(0)) for c in active)
            periods.append(period(eta, z))
            budgets.append(spent)
            if j < len(self.switches):
                vmap, emap = self.switches[j]
                z = pushforward(self.M, emap, z)
                self.M.check_cycle(z)   # transported classes stay genuine cycles
        return periods, budgets


# -- fixtures -----------------------------------------------------------------

def selftest():
    results = []

    # Identity carrier: a triangle a->b->c->a; witness eta = 1 on each edge.
    M = Carrier(["a", "b", "c"], [("a", "b"), ("b", "c"), ("c", "a")])
    eta = {0: F(1), 1: F(1), 2: F(1)}
    gamma = {0: 1, 1: 1, 2: 1}                 # the recurrence class; period 3
    ident = (dict((v, v) for v in M.V), identity_emap(M))
    collapse = (dict((v, "a") for v in M.V), {0: [], 1: [], 2: []})

    # --- S0: capacity alone does not supply full-arsenal coverage ------------
    partial = Schedule(M, n_channels=3, k=1)
    partial.add_window({0}, {0: F(1, 3)})
    check(not partial.has_full_coverage(),
          "S0: k < N alone must not be mistaken for full coverage")
    try:
        partial.run(eta, gamma, require_full_coverage=True)
        raise RuntimeError("S0: a partial schedule must fail the coverage gate")
    except AssertionError:
        pass
    results.append("S0 capacity without coverage rejected as full-arsenal run: OK")

    # --- S1: tunnelled schedule -> period constant across all windows -------
    s = Schedule(M, n_channels=3, k=1)
    for j in range(4):
        s.add_window({j % 3}, {j % 3: F(1, 3)})
        if j < 3:
            check(is_tunnelled(M, *ident), "S1 switch must verify as tunnelled")
            s.add_switch(*ident)
    check(s.has_full_coverage(),
          "S1: the declared full arsenal must be covered")
    periods, budgets = s.run(eta, gamma, require_full_coverage=True)
    check(all(p == F(3) for p in periods),
          "Lemma 4.2: transported period constant across a tunnelled schedule")
    results.append("S1 tunnelled full-coverage schedule: period always 3: OK")

    # --- S2: the two ledgers -- budget strictly drifts, witness constant ----
    check(all(budgets[i] < budgets[i + 1] for i in range(len(budgets) - 1)),
          "budget ledger must strictly accumulate window over window")
    check(len(set(periods)) == 1, "witness ledger must show no motion at all")
    results.append("S2 two ledgers: budget drifts %s -> %s, witness still: OK"
                   % (budgets[0], budgets[-1]))

    # --- S3: negative control -- one non-tunnelled switch kills by a JUMP ---
    s3 = Schedule(M, n_channels=3, k=1)
    for j in range(3):
        s3.add_window({j % 3}, {j % 3: F(1, 3)})
    check(not is_tunnelled(M, *collapse),
          "S3 collapse must NOT verify as tunnelled (the declaration audit)")
    s3.add_switch(*ident)
    s3.add_switch(*collapse)
    periods3, _ = s3.run(eta, gamma, require_full_coverage=True)
    check(periods3[0] == F(3) and periods3[1] == F(3) and periods3[2] == F(0),
          "S3: witness must die exactly at the collapse switch")
    check(all(p in (F(3), F(0)) for p in periods3),
          "S3: death is a jump -- no intermediate period may ever appear")
    results.append("S3 non-tunnelled switch: 3 -> 3 -> 0, a jump not a decay: OK")

    # --- S4: fidelity of the tunnel audit on a sneaky near-identity map -----
    sneaky_emap = identity_emap(M)
    sneaky_emap[2] = [(2, -1)]                  # one edge silently reversed
    check(not is_tunnelled(M, dict((v, v) for v in M.V), sneaky_emap),
          "S4: a reversed edge is not a tunnel and must be caught")
    results.append("S4 tunnel audit catches a single reversed edge: OK")

    # --- S4b: orientation-reversing automorphism -- the sign path has teeth --
    # Reflection of the triangle: a fixed, b <-> c; every edge maps to the
    # reverse of another. Pushforward must carry period 3 to -3 exactly;
    # a sign-broken pushforward reports +3 and fails here.
    reflect = ({"a": "a", "b": "c", "c": "b"},
               {0: [(2, -1)], 1: [(1, -1)], 2: [(0, -1)]})
    check(not is_tunnelled(M, *reflect),
          "S4b: a reflection is not a tunnel and must not verify as one")
    s4b = Schedule(M, n_channels=3, k=1)
    s4b.add_window({0}, {0: F(1, 2)})
    s4b.add_window({1}, {1: F(1, 2)})
    s4b.add_switch(*reflect)
    periods4b, _ = s4b.run(eta, gamma)
    check(periods4b == [F(3), F(-3)],
          "S4b: reflection must carry period 3 to -3, sign-exact")
    results.append("S4b reflection: period 3 -> -3, sign path exact: OK")

    # --- S5: Proposition 5.1 on the fixture -- lattice-valued, set {0, 3} ---
    alphabet = [ident, collapse]
    reachable, frontier = set(), [dict(gamma)]
    seen = []
    while frontier:
        z = frontier.pop()
        p = period(eta, z)
        reachable.add(p)
        key = tuple(sorted(z.items()))
        if key in seen:
            continue
        seen.append(key)
        for vmap, emap in alphabet:
            frontier.append(pushforward(M, emap, z))
    check(reachable == {F(3), F(0)},
          "Prop 5.1: reachable witness observables must be exactly {3, 0}")
    lattice_quantum = witness_quantum(eta)
    reachable_gap = sorted(reachable)[1] - sorted(reachable)[0]
    check(lattice_quantum == F(1),
          "S5: integral witness data declare lattice quantum 1")
    check(reachable_gap == F(3) and
          (reachable_gap / lattice_quantum).denominator == 1,
          "S5: reachable-set gap 3 must be a multiple, not the definition, of quantum 1")
    results.append("S5 reachable {0, 3}: gap 3 lies on quantum-1 integer lattice: OK")

    # --- S5b: lattice without finiteness -- a degree-3 self-map -------------
    # z -> z^3 on the triangle: every vertex to "a", every edge to the full
    # cycle; a legal carrier-coherent graph map whose pushforward triples the
    # class. The reachable value set is infinite; Proposition 5.1's content is
    # that every value still lies on the integer lattice.
    triple = (dict((v, "a") for v in M.V),
              {i: [(0, +1), (1, +1), (2, +1)] for i in range(3)})
    check(not is_tunnelled(M, *triple),
          "S5b: a degree-3 self-map must not verify as tunnelled")
    triple_audit = Schedule(M, n_channels=3, k=1)
    triple_audit.add_switch(*triple)  # must be accepted as a genuine graph map
    z, seen_periods = dict(gamma), []
    for k in range(1, 6):
        z = pushforward(M, triple[1], z)
        p = period(eta, z)
        check(p == F(3 ** (k + 1)), "S5b: degree-3 transport must triple the period")
        check(p.denominator == 1,
              "S5b: every reachable value must stay on the integer lattice")
        seen_periods.append(p)
    check(len(set(seen_periods)) == 5,
          "S5b: the value set is NOT finite -- quantisation is lattice membership")
    results.append("S5b degree-3 events: periods 9..729 all integral, unbounded set: OK")

    # --- S5c: common-denominator rational witness lattice -------------------
    eta_half = {0: F(1, 2), 1: F(1, 2), 2: F(1, 2)}
    quantum = witness_quantum(eta_half)
    check(quantum == F(1, 2),
          "S5c: common denominator 2 must declare the 1/2 lattice")
    rational_periods = [
        period(eta_half, pushforward(M, event[1], gamma))
        for event in (ident, reflect, triple, collapse)
    ]
    check(rational_periods == [F(3, 2), F(-3, 2), F(9, 2), F(0)],
          "S5c: tunnel, reflection, degree-3, and collapse periods must be exact")
    check(all((p / quantum).denominator == 1 for p in rational_periods),
          "S5c: every transported period must remain on the declared 1/q lattice")
    results.append("S5c rational lattice: 3/2, -3/2, 9/2, 0 all on 1/2 Z: OK")

    # --- S6: rejection controls ---------------------------------------------
    try:
        Schedule(M, n_channels=3, k=3)
        raise RuntimeError("capacity k = N must be rejected")
    except AssertionError:
        pass
    try:
        Schedule(M, n_channels=3, k=0)
        raise RuntimeError("capacity k = 0 must be rejected")
    except AssertionError:
        pass
    try:
        Carrier(["a", "a"], [])
        raise RuntimeError("duplicate carrier vertices must be rejected")
    except AssertionError:
        pass
    try:
        Carrier([["a"]], [])
        raise RuntimeError("unhashable carrier vertices must be rejected cleanly")
    except AssertionError:
        pass
    try:
        Carrier(["a"], [("a", "ghost")])
        raise RuntimeError("carrier edges with ghost endpoints must be rejected")
    except AssertionError:
        pass
    try:
        M.check_cycle({0: F(1, 2), 1: F(1, 2), 2: F(1, 2)})
        raise RuntimeError("fractional cycle coefficients must be rejected")
    except AssertionError:
        pass

    run_guard = Schedule(M, n_channels=3, k=1)
    run_guard.add_window({0}, {0: F(0)})
    try:
        run_guard.run(eta, {0: 1})
        raise RuntimeError("a non-cycle recurrence must be rejected at run time")
    except AssertionError:
        pass
    zero_eta = {e: F(0) for e in eta}
    try:
        run_guard.run(zero_eta, gamma)
        raise RuntimeError("a non-witness-bearing recurrence must be rejected")
    except AssertionError:
        pass

    incomplete = Schedule(M, n_channels=3, k=1)
    incomplete.add_window({0}, {0: F(0)})
    incomplete.add_window({1}, {1: F(0)})
    try:
        incomplete.run(eta, gamma)
        raise RuntimeError("two windows without a switch must be rejected")
    except AssertionError:
        pass

    s6 = Schedule(M, n_channels=3, k=2)
    try:
        s6.add_window({0, 1, 2}, {})
        raise RuntimeError("capacity-violating window must be rejected")
    except AssertionError:
        pass
    try:
        s6.add_window([0, 0], {0: F(1)})
        raise RuntimeError("duplicate active-channel declarations must be rejected")
    except AssertionError:
        pass
    try:
        s6.add_window(0, {})
        raise RuntimeError("non-iterable active-channel data must be rejected cleanly")
    except AssertionError:
        pass
    try:
        s6.add_window({0}, [(0, F(1))])
        raise RuntimeError("non-dictionary budget data must be rejected")
    except AssertionError:
        pass
    try:
        s6.add_window({0}, {1: F(1)})
        raise RuntimeError("increments on inactive channels must be rejected")
    except AssertionError:
        pass
    try:
        s6.add_window({0}, {0: 0.5})
        raise RuntimeError("float budget increments must be rejected")
    except AssertionError:
        pass
    try:
        s6.add_window({0}, {0: F(-1)})
        raise RuntimeError("negative budget increments must be rejected")
    except AssertionError:
        pass

    try:
        s6.add_switch({"ghost": "a"}, identity_emap(M))
        raise RuntimeError("ghost vertex in a switch must be rejected")
    except AssertionError:
        pass
    ident_v = dict((v, v) for v in M.V)
    try:
        s6.add_switch(ident_v, {0: [(99, +1)]})
        raise RuntimeError("ghost destination edge must be rejected")
    except AssertionError:
        pass
    try:
        s6.add_switch(ident_v, {0: [(1, +1)], 1: [], 2: []})
        raise RuntimeError("endpoint-inconsistent edge-path must be rejected")
    except AssertionError:
        pass
    broken_middle = {
        0: [(0, +1), (2, +1), (0, +1)],
        1: [(1, +1)],
        2: [(2, +1)],
    }
    try:
        s6.add_switch(ident_v, broken_middle)
        raise RuntimeError("an internally discontinuous edge-path must be rejected")
    except AssertionError:
        pass
    wrong_terminal = {
        0: [(0, +1), (1, +1)],
        1: [(1, +1)],
        2: [(2, +1)],
    }
    try:
        s6.add_switch(ident_v, wrong_terminal)
        raise RuntimeError("an edge-path ending off the mapped head must be rejected")
    except AssertionError:
        pass

    try:
        s6.add_switch(ident_v, {0: [(0, 2)], 1: [], 2: []})
        raise RuntimeError("illegal sign in an edge-path must be rejected")
    except AssertionError:
        pass
    try:
        s6.add_switch(ident_v, {0: [(0, True)], 1: [], 2: []})
        raise RuntimeError("boolean edge signs must not pass as +1")
    except AssertionError:
        pass
    try:
        s6.add_switch(ident_v, {0: "not-a-path", 1: [], 2: []})
        raise RuntimeError("non-sequence edge paths must be rejected cleanly")
    except AssertionError:
        pass
    try:
        s6.add_switch(ident_v, {0: [(0,)], 1: [], 2: []})
        raise RuntimeError("malformed edge-path steps must be rejected cleanly")
    except AssertionError:
        pass
    isolated = Carrier(["a", "b"], [("a", "a")])
    isolated_schedule = Schedule(isolated, n_channels=3, k=1)
    try:
        isolated_schedule.add_switch({"a": "a"}, {0: [(0, +1)]})
        raise RuntimeError("incomplete vertex map must be rejected")
    except AssertionError:
        pass
    check(not is_tunnelled(M, {}, identity_emap(M)),
          "incomplete vertex map must not pass the tunnel audit")
    try:
        pushforward(M, {}, {})
        raise RuntimeError("incomplete direct pushforward map must be rejected")
    except AssertionError:
        pass
    try:
        s6.add_switch(ident_v, {})
        raise RuntimeError("incomplete edge map must be rejected")
    except AssertionError:
        pass
    try:
        s6.add_switch(ident_v, {99: []})
        raise RuntimeError("ghost source edge must be rejected")
    except AssertionError:
        pass

    try:
        period({0: 0.5}, gamma)
        raise RuntimeError("float cochain must be rejected")
    except AssertionError:
        pass
    ghost_eta = dict(eta)
    ghost_eta[99] = F(1)
    ghost_witness_schedule = Schedule(M, n_channels=3, k=1)
    ghost_witness_schedule.add_window({0}, {0: F(0)})
    try:
        ghost_witness_schedule.run(ghost_eta, gamma)
        raise RuntimeError("ghost witness edge must be rejected")
    except AssertionError:
        pass

    check(not is_tunnelled(M, {"ghost": "ghost"}, identity_emap(M)),
          "ghost vmap data must not pass the tunnel audit")
    ghost_identity_emap = identity_emap(M)
    ghost_identity_emap[99] = []
    check(not is_tunnelled(M, ident_v, ghost_identity_emap),
          "ghost emap data must not pass the tunnel audit")
    boolean_identity_emap = identity_emap(M)
    boolean_identity_emap[0] = [(0, True)]
    check(not is_tunnelled(M, ident_v, boolean_identity_emap),
          "boolean +1 lookalikes must not pass the tunnel audit")

    mutable_identity_emap = identity_emap(M)
    sealed_switch_schedule = Schedule(M, n_channels=3, k=1)
    sealed_switch_schedule.add_switch(ident_v, mutable_identity_emap)
    mutable_identity_emap[0] = []
    check(is_tunnelled(M, *sealed_switch_schedule.switches[0]),
          "accepted switch data must be sealed against caller mutation")
    results.append("S6 malformed carrier/schedule/witness/budget/map data rejected: OK")

    return results


if __name__ == "__main__":
    lines = selftest()
    for line in lines:
        print(" ", line)
    print("switch_transport selftest: %d/%d OK" % (len(lines), len(lines)))
