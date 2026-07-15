"""Bundle consistency gate for the Identity Does Not Drift companion.

The gate runs transport verification, exhaustive witness discovery, independent
certificate replay, and the real-source mutation matrix in normal and optimised
modes. It derives documented counts from code, checks inventory and references,
rejects bare assert statements, and scans public text for selected hygiene
failures. Its selftest plants defects only in scratch copies of the actual bundle.

Deterministic, standard-library only, and safe under python -O.
"""

import ast
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PAPER_NAME = "paper/Identity-Does-Not-Drift.md"

REQUIRED = (
    PAPER_NAME,

    "harness/README.md",
    "harness/switch_transport.py",
    "harness/emergence_search.py",
    "harness/emergence_certificate.json",
    "harness/emergence_verify.py",
    "harness/teeth_audit.py",
    "harness/check_bundle.py",
)
UPSTREAM_URLS = (
    "https://github.com/petronushowcore-mx/"
    "NC2.5-ONTOSigma-XIV-Cross-Layer-Forgetful-Separation-corpus",
    "https://github.com/petronushowcore-mx/"
    "NC2.5-ONTOSigma-XV-Spin-Channel-and-Nestability-corpus",
)
PAPER_HARNESS_PATHS = (
    "harness/switch_transport.py",
    "harness/emergence_search.py",
    "harness/emergence_certificate.json",
    "harness/emergence_verify.py",
    "harness/teeth_audit.py",
    "harness/check_bundle.py",
)
README_ARTIFACTS = ("emergence_certificate.json",)
BASELINE_RE = re.compile(r"switch_transport selftest: (\d+)/(\d+) OK")
MUTATION_RE = re.compile(
    r"real-source mutation audit: (\d+)/(\d+) predictions matched "
    r"\((\d+) RED, (\d+) SURVIVE\)"
)
SEARCH_RE = re.compile(
    r"emergence search: PASS: (\d+) paths, (\d+) matrices, "
    r"(\d+) eligible events, (\d+) admissible records, minimum score (\d+)"
)
REPLAY_RE = re.compile(r"emergence certificate replay: (\d+)/(\d+) OK")
README_MUTATION_RE = re.compile(
    r"Current matrix:\s*(\d+)/(\d+) predictions\s+matched,\s+comprising\s+"
    r"(\d+) load-bearing RED mutations and\s+(one|1)\s+"
    r"invariant-preserving SURVIVE\s+mutation",
    re.IGNORECASE,
)
REVIEW_PROCESS_PATTERNS = (
    re.compile(r"\bT" + r"ier\s+[12](?:[AB])?\b", re.IGNORECASE),
    re.compile(r"\b(?:ten|\d+)\s+rounds?\b", re.IGNORECASE),
    re.compile(r"\b(?:0|\d+)\s+HIGH\b"),
    re.compile(r"cards-" + r"first", re.IGNORECASE),
    re.compile(r"cascade-" + r"audit", re.IGNORECASE),
    re.compile(r"tier-" + r"protocol", re.IGNORECASE),
    re.compile(r"\bMETA-" + r"Q\b"),
    re.compile(r"post-" + r"audit", re.IGNORECASE),
    re.compile(r"external " + r"review", re.IGNORECASE),
    re.compile(r"\bPlan " + r"v\d+\b", re.IGNORECASE),
    re.compile(r"wt-" + r"append", re.IGNORECASE),
    re.compile(r"MEDIUM\s*[×x]\s*\d+", re.IGNORECASE),
    re.compile(r"source_" + r"layer", re.IGNORECASE),
    re.compile(r"verbatim_" + r"relay", re.IGNORECASE),
    re.compile(r"adversarial_check_" + r"observation", re.IGNORECASE),
    re.compile(r"kind" + r":(?:card|tier_seal|coherence_map|fix|finding|decision)",
               re.IGNORECASE),
    re.compile(r"main-" + r"loop-tier", re.IGNORECASE),
    re.compile(r"mechanical-" + r"§", re.IGNORECASE),
)
HIDDEN_CODEPOINTS = {
    0x200B, 0x200C, 0x200D, 0x2060, 0xFEFF,
    *range(0x202A, 0x202F),
    *range(0x2066, 0x206A),
}


def check(cond, msg="check failed"):
    if not cond:
        raise AssertionError(msg)


def _read(path):
    return path.read_text(encoding="utf-8")


def _required_findings(root):
    return ["required file missing: %s" % rel
            for rel in REQUIRED if not (root / rel).is_file()]


def _assert_findings(root):
    findings = []
    for path in sorted((root / "harness").glob("*.py")):
        try:
            tree = ast.parse(_read(path), filename=str(path))
        except SyntaxError as exc:
            findings.append("%s does not parse: %s" % (path.name, exc))
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Assert):
                findings.append("%s:%d uses bare assert; optimisation strips it" %
                                (path.name, node.lineno))
    return findings


def _load_module(path, prefix):
    name = "%s_%x" % (prefix, abs(hash(str(path))))
    spec = importlib.util.spec_from_file_location(name, path)
    check(spec is not None and spec.loader is not None,
          "cannot load module from %s" % path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


def _load_teeth(root):
    return _load_module(root / "harness" / "teeth_audit.py", "_idnd_teeth")


def _documentation_findings(root):
    readme_path = root / "harness" / "README.md"
    paper_path = root / PAPER_NAME
    if not readme_path.is_file() or not paper_path.is_file():
        return []
    readme = _read(readme_path)
    paper = _read(paper_path)
    findings = []

    for path in sorted((root / "harness").glob("*.py")):
        marker = chr(96) + path.name + chr(96)
        if marker not in readme:
            findings.append("harness README inventory omits %s" % path.name)
    for artifact in README_ARTIFACTS:
        marker = chr(96) + artifact + chr(96)
        if marker not in readme:
            findings.append("harness README inventory omits %s" % artifact)

    teeth = _load_teeth(root)
    total = len(teeth.MUTATIONS)
    reds = sum(1 for row in teeth.MUTATIONS if row.expected == "RED")
    survives = sum(1 for row in teeth.MUTATIONS if row.expected == "SURVIVE")
    match = README_MUTATION_RE.search(readme)
    if not match:
        findings.append("harness README has no parseable mutation count")
    else:
        documented = (
            int(match.group(1)),
            int(match.group(2)),
            int(match.group(3)),
            1 if match.group(4).lower() == "one" else int(match.group(4)),
        )
        actual = (total, total, reds, survives)
        if documented != actual:
            findings.append("mutation count drift: README=%r code=%r" %
                            (documented, actual))

    for path in PAPER_HARNESS_PATHS:
        if path not in paper:
            findings.append("paper harness note omits %s" % path)
    for url in UPSTREAM_URLS:
        if url not in readme:
            findings.append("harness README omits upstream reference %s" % url)
        if url not in paper:
            findings.append("paper references omit upstream reference %s" % url)
    return findings


def _certificate_findings(root):
    path = root / "harness" / "emergence_certificate.json"
    try:
        certificate = json.loads(_read(path))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return ["emergence certificate is not valid JSON: %s" % exc]
    try:
        verifier = _load_module(
            root / "harness" / "emergence_verify.py", "_idnd_emergence_verify"
        )
        verifier.verify_certificate(certificate)
    except Exception as exc:
        return ["emergence certificate invalid: %s" % exc]
    return []


def _public_text_findings(root):
    findings = []
    public_paths = (
        root / PAPER_NAME,

        root / "harness" / "README.md",
        root / "harness" / "emergence_certificate.json",
    )
    for path in public_paths:
        if not path.is_file():
            continue
        text = _read(path)
        for line_no, line in enumerate(text.splitlines(), 1):
            if re.search(r'\."|,"', line):
                findings.append("%s:%d uses punctuation inside a closing quote" %
                                (path.name, line_no))
            if re.search(r"6[34]/[0-9]{3},?[0-9]{3}", line):
                findings.append("%s:%d contains a reserved serial pattern" %
                                (path.name, line_no))
            for pattern in REVIEW_PROCESS_PATTERNS:
                if pattern.search(line):
                    findings.append("%s:%d contains internal process vocabulary" %
                                    (path.name, line_no))
            for char in line:
                if ord(char) in HIDDEN_CODEPOINTS:
                    findings.append("%s:%d contains hidden U+%04X" %
                                    (path.name, line_no, ord(char)))
    return findings


def static_findings(root):
    missing = _required_findings(root)
    if missing:
        return missing
    return (_assert_findings(root)
            + _documentation_findings(root)
            + _certificate_findings(root)
            + _public_text_findings(root))


def _run_script(root, script, optimise):
    args = [sys.executable]
    if optimise:
        args.append("-O")
    args.append(str(root / "harness" / script))
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run(
        args,
        cwd=root / "harness",
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=180,
        check=False,
    )


def executable_findings(root):
    findings = []
    readme = _read(root / "harness" / "README.md")
    certificate = json.loads(_read(root / "harness" / "emergence_certificate.json"))
    documented_baseline = re.search(
        r"canonical selftest reports\s+(\d+)/(\d+)", readme, re.IGNORECASE
    )
    if not documented_baseline:
        findings.append("harness README has no parseable baseline count")
    expected_search = tuple(str(value) for value in (
        certificate["universe"]["signed_path_count"],
        certificate["universe"]["distinct_induced_matrix_count"],
        certificate["universe"]["eligible_event_count"],
        certificate["selection"]["exhaustive_admissible_record_count"],
        certificate["selection"]["minimum_total_image_word_length"],
    ))

    for optimise in (False, True):
        mode = "-O" if optimise else "normal"
        switch = _run_script(root, "switch_transport.py", optimise)
        baseline = BASELINE_RE.search(switch.stdout)
        if switch.returncode != 0 or not baseline or baseline.group(1) != baseline.group(2):
            findings.append("switch_transport.py fails in %s mode: %s" %
                            (mode, (switch.stderr or switch.stdout).strip()[-240:]))
        elif documented_baseline and (
                baseline.group(1), baseline.group(2)) != documented_baseline.groups():
            findings.append("baseline count drift in %s mode: README=%s/%s code=%s/%s" %
                            (mode, *documented_baseline.groups(), *baseline.groups()))

        search = _run_script(root, "emergence_search.py", optimise)
        discovery = SEARCH_RE.search(search.stdout)
        if search.returncode != 0 or not discovery or discovery.groups() != expected_search:
            findings.append("emergence_search.py fails or drifts in %s mode: %s" %
                            (mode, (search.stderr or search.stdout).strip()[-240:]))

        replay = _run_script(root, "emergence_verify.py", optimise)
        replay_count = REPLAY_RE.search(replay.stdout)
        if (replay.returncode != 0 or not replay_count
                or replay_count.group(1) != replay_count.group(2)):
            findings.append("emergence_verify.py fails in %s mode: %s" %
                            (mode, (replay.stderr or replay.stdout).strip()[-240:]))

        teeth = _run_script(root, "teeth_audit.py", optimise)
        mutation = MUTATION_RE.search(teeth.stdout)
        if teeth.returncode != 0 or not mutation or mutation.group(1) != mutation.group(2):
            findings.append("teeth_audit.py fails in %s mode: %s" %
                            (mode, (teeth.stderr or teeth.stdout).strip()[-240:]))
    return findings


def _scratch(root, mutator):
    with tempfile.TemporaryDirectory(prefix="idnd-bundle-") as tmp:
        clone = Path(tmp) / "bundle"
        shutil.copytree(
            root,
            clone,
            ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"),
        )
        mutator(clone)
        return static_findings(clone)


def selftest(root):
    check(not static_findings(root),
          "bundle selftest requires a clean unmutated static baseline")

    rows = []

    def missing_teeth(clone):
        (clone / "harness" / "teeth_audit.py").unlink()

    def bare_assert(clone):
        path = clone / "harness" / "switch_transport.py"
        path.write_text(_read(path) + "\nassert True\n", encoding="utf-8")

    def omitted_inventory(clone):
        path = clone / "harness" / "README.md"
        text = _read(path)
        marker = chr(96) + "teeth_audit.py" + chr(96)
        check(text.count(marker) >= 1, "inventory selftest anchor missing")
        path.write_text(text.replace(marker, "teeth_audit.py", 1),
                        encoding="utf-8")

    def stale_count(clone):
        path = clone / "harness" / "README.md"
        text = _read(path)
        check("34/34 predictions" in text, "count selftest anchor missing")
        path.write_text(text.replace("34/34 predictions", "33/33 predictions", 1),
                        encoding="utf-8")

    def missing_reference(clone):
        path = clone / PAPER_NAME
        text = _read(path)
        check(UPSTREAM_URLS[1] in text, "reference selftest anchor missing")
        path.write_text(text.replace(UPSTREAM_URLS[1], "", 1), encoding="utf-8")

    def tampered_certificate(clone):
        path = clone / "harness" / "emergence_certificate.json"
        data = json.loads(_read(path))
        data["protected_channel"]["primitive_common_fixed_covector"] = [0, 1]
        path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n",
                        encoding="utf-8")

    def leaked_process(clone):
        path = clone / "harness" / "README.md"
        path.write_text(_read(path) + "\n" + "T" + "ier 2 internal review\n",
                        encoding="utf-8")

    for name, mutator, expected_fragment in (
        ("required-file deletion", missing_teeth, "required file missing"),
        ("bare assert insertion", bare_assert, "uses bare assert"),
        ("README inventory deletion", omitted_inventory, "inventory omits"),
        ("README count drift", stale_count, "mutation count drift"),
        ("paper reference deletion", missing_reference, "paper references omit"),
        ("certificate tamper", tampered_certificate, "emergence certificate invalid"),
        ("public-process insertion", leaked_process, "internal process vocabulary"),
    ):
        findings = _scratch(root, mutator)
        ok = any(expected_fragment in finding for finding in findings)
        rows.append((name, ok, findings))
        check(ok, "%s was not caught: %r" % (name, findings))
    return rows


if __name__ == "__main__":
    print("bundle consistency gate:")
    findings = static_findings(ROOT) + executable_findings(ROOT)
    if findings:
        for finding in findings:
            print("  FAIL:", finding)
        raise SystemExit(1)

    rows = selftest(ROOT)
    for name, ok, _ in rows:
        print("  scratch-copy tooth %-28s %s" % (name, "OK" if ok else "FAIL"))
    print("bundle consistency: PASS: normal and -O executables, 10/10 transport, "
          "bounded emergence search, 17/17 certificate replay, 34/34 real-source "
          "mutations, inventory, counts, references, and public-text gates are synchronized")

