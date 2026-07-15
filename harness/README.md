# Identity Does Not Drift — finite-state harness

This directory contains the executable companion for the transport statements,
the protected-covector result, the order-sensitive finite certificate, and the
capacity-plus-coverage premise in *Identity Does Not Drift*. It is a finite-state
witness and regression suite, not a proof-assistant formalisation, a biological
model, or a deployment certificate.

## Files

- `switch_transport.py` — exact-rational carrier, schedule, graph-map, tunnel,
  budget, and witness-lattice verifier. Vertex and edge maps are total
  declarations; a collapse must appear explicitly as an empty edge image.
  Its canonical selftest reports 10/10.
- `emergence_search.py` — exhaustive search over signed edge words of length at
  most two on a two-loop bouquet. It canonicalises 441 raw maps into 169 induced
  matrices, filters 16 eligible events, exhausts all 544 admissible records,
  and discovers the global minimum protected channel and order-sensitive
  certificate without receiving their witness, maps, or cycle as inputs.
- `emergence_certificate.json` — deterministic machine-readable result of that
  bounded search: three maps, the discovered common covector, fixed-space
  dimensions, noncommutation products, a primitive cycle, and both exact traces.
- `emergence_verify.py` — independent replay. It imports no search code, rebuilds
  the bounded universe, all 544 admissible record keys, the global minimum score, and the
  deterministic tie-break winner, reconstructs every matrix from its signed paths, and binds the declared scope,
  carrier, basis, matrix convention, and selection objective, and reports 17/17
  certificate and tamper checks.
- `teeth_audit.py` — real-source mutation gate over the transport verifier,
  search, and replay executables. Current matrix: 34/34 predictions matched,
  comprising 33 load-bearing RED mutations and one invariant-preserving SURVIVE
  mutation.
- `check_bundle.py` — executable, certificate, inventory, count,
  source-discipline, reference, and public-text consistency gate. Its selftest
  plants defects in a scratch copy of the actual bundle.

The mutation runner does not maintain a second implementation of the fixtures
and does not monkeypatch imported functions. Each row mutates one exact site in
a temporary copy of an actual executable and runs its genuine selftest in a
separate process. Anchor drift, a syntactically invalid mutation, a surviving
load-bearing mutation, or a failing invariant-preserving mutation makes the gate
exit non-zero. Each row also names the expected failure marker, so an unrelated
crash cannot count as a valid RED.

## Claims exercised

| Paper claim | Executable evidence | Load-bearing mutation classes |
|---|---|---|
| Capacity forces scheduling only together with full-arsenal coverage | S0, S1 | constructor/window capacity, coverage union, coverage gate |
| Tunnelled switching preserves the transported period exactly | S1, S4, S4b | tunnel orientation, signed pushforward, edge-path typing |
| Budget accumulates while the tunnelled witness ledger stays fixed | S2 | budget accumulator |
| Non-tunnelled events are lattice jumps rather than sub-quantum wear | S3, S5, S5b, S5c | period coefficient, orientation sign, denominator accumulation |
| A non-tunnel alphabet can share a discovered exact witness channel | emergence_search.py + canonical-argmin replay | common fixed-space gate, witness non-injection, canonical path replay |
| Adding one individually valid event can destroy that channel, and event order can change the selected witness verdict | emergence_search.py + order-trace replay | single-event non-zero gate, same-event-multiset replay, exact period trace |
| Malformed declarations and certificates are rejected before scoring | S6 + replay tamper controls | exact data, schedule shape, cycle/witness guards, graph-map continuity, complete map declarations, sealing, certificate metadata binding and tamper controls |

## Run

From this directory:

```bash
python switch_transport.py
python emergence_search.py
python emergence_verify.py
python teeth_audit.py
python check_bundle.py

python -O switch_transport.py
python -O emergence_search.py
python -O emergence_verify.py
python -O teeth_audit.py
python -O check_bundle.py
```

All modules use the Python standard library. Verification uses unconditional
`check()` calls, so optimisation does not strip the predicates.

## Design antecedents

The local harness is self-contained and imports no code from the upstream
bundles. Its exact-rational and fail-closed conventions were informed by:

- [ONTOΣ XIV — Cross-Layer Forgetful Separation corpus](https://github.com/petronushowcore-mx/NC2.5-ONTOSigma-XIV-Cross-Layer-Forgetful-Separation-corpus).
- [ONTOΣ XV — Spin-Channel and Nestability corpus](https://github.com/petronushowcore-mx/NC2.5-ONTOSigma-XV-Spin-Channel-and-Nestability-corpus).

## Scope and licence

The executables establish only the declared finite fixtures, bounded search
model, exact certificate, and rejection controls. Here `emergent` means that a
global invariant covector is derived from local map actions rather than supplied
to the search; it is not a claim of empirical biological emergence. The harness
does not convert the paper's Illustration-level perceptual or biological readings
into evidence. It also cannot certify carrier completeness, witness relevance,
channel coverage, or budget calibration/provenance for a real system; those are
correspondence obligations outside the finite replay. Licence: CC BY-NC-ND 4.0.

