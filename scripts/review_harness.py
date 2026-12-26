#!/usr/bin/env python3
"""D-282 ortak harness yol siniflandirmasi; runner ve provenance validator ayni kaynagi kullanir."""
import os

EXACT = {
    "scripts/ci_verify.sh": "CI test ornegi",
    "scripts/ci_verify.ps1": "CI test ornegi",
    "scripts/ci_gate.py": "karar kapisi",
    "scripts/authoritative_gate.py": "authoritative gate olcumu",
    "scripts/github_app_check.py": "authoritative check yazimi",
    "scripts/ci_protected_paths.txt": "korunan yol tanimi",
    ".github/codeowners": "zorunlu kod sahibi onayi tanimi",
    "tools/role_gate.py": "rol kapisi",
    "superagent/00_charter/reviewer_registry.json": "reviewer enforcement ve bootstrap_operator tanimi",
    "superagent/00_charter/role_separation.md": "rol/merge yetki belgesi",
    "superagent/00_charter/review.md": "reviewer inceleme sozlesmesi",
    "superagent/00_charter/review_brief_template.md": "reviewer brief sablonu",
    "scripts/office_verifier_d139.ps1": "verifier sablonu",
}
PREFIXES = (
    (".github/workflows/", "workflow tanimi"),
    ("scripts/review_", "review runner/provenance yardimcisi"),
)
ROOT_AUTHORITY = ("agents.md", "claude.md", "gemini.md", "qwen.md")


def norm(path):
    return str(path).replace("\\", "/").casefold()


def harness_reason(path):
    q = norm(path)
    if q in EXACT: return EXACT[q]
    for prefix, why in PREFIXES:
        if q.startswith(prefix): return why
    base = q.rsplit("/", 1)[-1]
    if base in ROOT_AUTHORITY: return "ajan yetki talimati"
    return ""


def is_harness_path(path):
    return bool(harness_reason(path))


def harness_paths(files):
    return [p for p in files if is_harness_path(p)]


def self_test():
    cases = [(".github/workflows/verify.yml", True), (".github/workflows/authoritative-gate.yml", True), ("scripts/ci_verify.sh", True), ("scripts/ci_gate.py", True),
             ("scripts/review_runner.py", True), ("scripts/review_bootstrap.py", True), ("scripts/authoritative_gate.py", True), ("scripts/github_app_check.py", True), ("scripts/ci_protected_paths.txt", True),
             ("superagent/00_charter/REVIEWER_REGISTRY.json", True), ("superagent/00_charter/ROLE_SEPARATION.md", True), ("superagent/00_charter/REVIEW.md", True),
             ("AGENTS.md", True), (".github/CODEOWNERS", True), ("tools/role_gate.py", True), ("tools/test.py", False), ("superagent/03_briefs/D-999_BRIEF.md", False),
             ("scripts/ci_regression.txt", False)]
    bad = [(p, want) for p, want in cases if is_harness_path(p) != want]
    ok = not bad and norm("Scripts\\CI_GATE.PY") == "scripts/ci_gate.py"
    print(("[OK]   " if ok else "[FAIL] ") + "H1 ortak harness siniflandirma: is/ci_verify/review_*/registry/protected/authority True; normal kod False")
    root = os.path.dirname(os.path.abspath(__file__))
    rr = open(os.path.join(root, "review_runner.py"), encoding="utf-8").read()
    rp = open(os.path.join(root, "review_provenance.py"), encoding="utf-8").read()
    ok2 = "import review_harness" in rr and "import review_harness" in rp and "HARNESS_EXACT" not in rr and 'startswith(".github/workflows/")' not in rp
    print(("[OK]   " if ok2 else "[FAIL] ") + "H2 runner/validator ortak modulu kullanir; yerel harness listesi kalmadi")
    print("SELFTEST %s (%d/2)" % ("PASS" if ok and ok2 else "FAIL", int(ok) + int(ok2)))
    return 0 if ok and ok2 else 1


if __name__ == "__main__":
    raise SystemExit(self_test())
