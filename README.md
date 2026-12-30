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

> GitHub does not show all formulas of the note correctly. [The article on petronus.eu](https://petronus.eu/blog/identity-does-not-drift/) shows all of them, and an unsigned PDF reading copy is in [reading-copies/](reading-copies/). The signature of the Markdown source is in [provenance/](provenance/).

---

### Run it

Python 3, standard library only, nothing to install:

```bash
python harness/check_bundle.py
```

**What a green run establishes.** The declared finite fixtures, the bounded search
model, its exact certificate and the rejection controls. The certificate is
re-derived by [`harness/emergence_verify.py`](harness/emergence_verify.py), which
imports nothing from the search and rebuilds the model itself, so the replay is
independent of the thing it checks. The gate additionally holds the code, the
harness notes and the paper in agreement with one another.

**What it does not establish.** Correspondence to any real system. In the harness's
own words, it "cannot certify carrier completeness, witness relevance, channel
coverage, or budget calibration/provenance for a real system; those are
correspondence obligations outside the finite replay"
([`harness/README.md`](harness/README.md)). It is a finite-state witness and
regression suite, not a proof-assistant formalisation: the paper's lemmas are
instantiated on exact-rational fixtures, they are not machine-checked as theorems.

---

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

Signatures are made by **PETRONUS Research** `<research@petronus.eu>`, primary key fingerprint `9E80 3F80 37EE 98E5 846C  E38B 0C7F 9CBB 6D54 185D` (the signing subkey is `AA88 B5D4 FAB3 24D0 A798 8F73 6710 A075 F83B 340B`). The key is published as `PETRONUS-Research-public-key.asc` in the [NCNC corpus repository](https://github.com/petronushowcore-mx/REPO-NCNC-corpus). Import it, then run:

```bash
gpg --verify "provenance/Identity-Does-Not-Drift.md.sig" "paper/Identity-Does-Not-Drift.md"
gpg --verify "provenance/Identity-Does-Not-Drift.pdf.sig" "paper/Identity-Does-Not-Drift.pdf"
gpg --verify "provenance/Identity-Does-Not-Drift-cover.png.sig" "assets/Identity-Does-Not-Drift-cover.png"
ots verify "provenance/Identity-Does-Not-Drift.md.ots" -f "paper/Identity-Does-Not-Drift.md"
```

## License

The paper, harness, and cover are distributed under CC BY-NC-ND 4.0. No separate software licence is granted.
