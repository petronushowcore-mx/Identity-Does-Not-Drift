<p align="center">
  <img src="assets/Identity-Does-Not-Drift-cover.png" alt="Identity Does Not Drift" width="100%">
</p>

# Identity Does Not Drift

## Channel Switching, the Two Ledgers, and the Parallel Tunnel — a Structural Note in NC2.5

**Author:** Maksim Barziankou (MxBv)  
**Affiliation:** Navigational Cybernetics 2.5 · The Urgrund Laboratory  
**Released:** July 2026  
**DOI:** [10.17605/OSF.IO/4NMTW](https://doi.org/10.17605/OSF.IO/4NMTW)  
**Axiomatic core:** [NC2.5 v2.1](https://doi.org/10.17605/OSF.IO/NHTC5)  
**License:** CC BY-NC-ND 4.0

This repository contains the paper, its protected publication artifacts, and the reproducible finite-state harness. The paper separates a drifting budget ledger from a witness ledger that can remain exactly constant through tunnelled switching or through a non-trivial event alphabet with a shared fixed covector.

## Core results

- Capacity plus full-arsenal coverage forces a switching schedule.
- Identity-restricted tunnel maps preserve the sealed witness period exactly while channel costs continue to accumulate.
- Integral or common-denominator rational witness data admit lattice jumps, not sub-quantum wear.
- A non-tunnel, noncommuting alphabet can preserve one exact witness channel through a common fixed covector.
- Exhaustive search discovers a minimum score-seven certificate inside the declared bounded two-loop model and independent replay reconstructs it.

## Repository map

| Path | Contents |
|---|---|
| [paper/Identity-Does-Not-Drift.md](paper/Identity-Does-Not-Drift.md) | Canonical Markdown source |
| [paper/Identity-Does-Not-Drift.pdf](paper/Identity-Does-Not-Drift.pdf) | Protected publication PDF |
| [harness/](harness/) | Standard-library transport, search, replay, mutation, and bundle checks |
| [assets/Identity-Does-Not-Drift-cover.png](assets/Identity-Does-Not-Drift-cover.png) | Publication cover |
| [provenance/](provenance/) | Detached GPG signatures and OpenTimestamps proof |
| [SHA256SUMS](SHA256SUMS) | Artifact hashes |

## Reproduce the harness

Python 3 and the standard library are sufficient.

```bash
python harness/check_bundle.py
python -O harness/check_bundle.py
```

The bundle gate runs both interpreter modes and reports 10/10 transport checks, the bounded exhaustive search, 17/17 certificate replay checks, 34/34 real-source mutation predictions, and seven scratch-copy defect checks.

Individual components can also be run directly:

```bash
python harness/switch_transport.py
python harness/emergence_search.py
python harness/emergence_verify.py
python harness/teeth_audit.py
```

The search result is an exact finite certificate within its declared bounded model. It is not an empirical claim about biological emergence.

## Verify provenance

Import the PETRONUS Research public key, then run:

```bash
gpg --verify "provenance/Identity-Does-Not-Drift.md.sig" "paper/Identity-Does-Not-Drift.md"
gpg --verify "provenance/Identity-Does-Not-Drift.pdf.sig" "paper/Identity-Does-Not-Drift.pdf"
gpg --verify "provenance/Identity-Does-Not-Drift-cover.png.sig" "assets/Identity-Does-Not-Drift-cover.png"
ots verify "provenance/Identity-Does-Not-Drift.md.ots"
```

## License

The paper, harness, and cover are distributed under CC BY-NC-ND 4.0. No separate software licence is granted.
