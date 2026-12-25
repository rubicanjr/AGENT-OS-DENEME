#!/usr/bin/env python3
"""D-281: Actions artifact provenance'indan kapanis dosyalari uretir (stdlib-only).
Yalniz yerel dosya yazar; git ve ag kullanmaz. Kullanim:
python3 scripts/review_closing.py --artifact-dir review-artifact --root . --repo OWNER/REPO --artifact-id 123 --artifact-digest sha256:<64hex>
"""
import hashlib, json, os, re, subprocess, sys, tempfile

SHA_RE = re.compile(r"^[0-9a-f]{40}$")
DIGEST_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
VERDICT_RE = re.compile(r"^\s*(?:\*\*)?Y[UÜ]KSEK\s*:?\s*(\d+)\s+ORTA\s*:?\s*(\d+)\s+D[UÜ]S[UÜ]K\s*:?\s*(\d+)(?:\*\*)?\s*$", re.I | re.M)
BRIEFS = "superagent/03_briefs/"
QA = "superagent/04_docs_memory_context/qa_reports/"
LOG = "superagent/00_charter/DECISION_LOG.md"


def arg_value(name, default=None):
    if name not in sys.argv: return default
    i = sys.argv.index(name)
    if i + 1 >= len(sys.argv): raise ValueError(name + " deger eksik")
    return sys.argv[i + 1]


def read_artifact(adir):
    report = open(os.path.join(adir, "review.md"), "rb").read()
    prov = json.loads(open(os.path.join(adir, "provenance.json"), "r", encoding="utf-8").read())
    return report, prov


def verdict(report):
    rows = VERDICT_RE.findall(report.decode("utf-8", "replace"))
    if len(rows) != 1: raise ValueError("raporda tam bir verdict satiri yok")
    return tuple(int(x) for x in rows[0])


def clean_identity(value):
    return isinstance(value, str) and 0 < len(value) <= 120 and not any(ord(c) < 32 or ord(c) == 127 for c in value)


def build_record(prov, report, repo, artifact_id, digest, builder=None, builder_model=None):
    if not isinstance(prov, dict) or prov.get("schema") != 5: raise ValueError("provenance schema 5 degil")
    decision, sha = prov.get("decision"), prov.get("reviewed_sha")
    if not isinstance(decision, str) or not re.fullmatch(r"D-[0-9]{3}", decision): raise ValueError("decision gecersiz")
    if not isinstance(sha, str) or not SHA_RE.fullmatch(sha): raise ValueError("reviewed_sha gecersiz")
    if hashlib.sha256(report).hexdigest() != prov.get("report_sha256"): raise ValueError("rapor hash provenance ile uyusmuyor")
    builder = prov.get("builder") if builder is None else builder
    builder_model = prov.get("builder_model") if builder_model is None else builder_model
    reviewer_model = prov.get("reviewer_model")
    if not re.fullmatch(r"[a-z0-9_-]{1,64}", builder or ""): raise ValueError("builder provenance kimligi gecersiz")
    if not clean_identity(builder_model) or not clean_identity(reviewer_model): raise ValueError("builder/reviewer model provenance kimligi gecersiz")
    text = report.decode("utf-8", "replace")
    for key, val in (("builder_model", builder_model), ("reviewer_model", reviewer_model)):
        rows = re.findall(r"^\s*" + key + r"\s*:\s*(.+?)\s*$", text, re.I | re.M)
        if rows != [val]: raise ValueError(key + " raporda deterministic degerle uyusmuyor")
    yuksek, orta, dusuk = verdict(report)
    sums = [0, 0, 0]
    for part in prov.get("parts") or []:
        for i, key in enumerate(("yuksek", "orta", "dusuk")): sums[i] += int(part.get(key) or 0)
    if (yuksek, orta, dusuk) != tuple(sums): raise ValueError("parca verdict toplami raporla uyusmuyor")
    run_id, source = prov.get("run_id"), prov.get("source_run_id")
    if type(run_id) is not int or type(source) is not int: raise ValueError("run/source id int degil")
    if type(artifact_id) is not int or artifact_id <= 0 or not DIGEST_RE.fullmatch(digest or ""): raise ValueError("artifact id/digest gecersiz")
    return {"decision_id": decision, "reviewer": "github-actions", "builder": builder, "reviewed_sha": sha,
            "yuksek": yuksek, "orta": orta, "dusuk": dusuk, "report_sha256": hashlib.sha256(report).hexdigest(), "session_url": "",
            "reviewer_model": reviewer_model, "builder_model": builder_model,
            "not": "GitHub Actions review workflow artifact'indan provenance ile uretildi; kayit kapanisi yerel review_closing.py ile yazildi.",
            "kanit": prov.get("kanit"),
            "provenance": {"run_url": "https://github.com/%s/actions/runs/%d" % (repo, run_id), "artifact_id": artifact_id,
                           "artifact_digest": digest, "source_run_id": source}}


def write_closing(root, report, record, append_log=True):
    decision = record["decision_id"]
    rp = os.path.join(root, BRIEFS + decision + "_INDEPENDENT_REVIEW.md")
    jp = os.path.join(root, QA + decision + "-review.json")
    os.makedirs(os.path.dirname(rp), exist_ok=True); os.makedirs(os.path.dirname(jp), exist_ok=True)
    open(rp, "wb").write(report)
    open(jp, "w", encoding="utf-8").write(json.dumps(record, ensure_ascii=False, indent=2) + "\n")
    lp = os.path.join(root, LOG)
    if append_log and os.path.exists(lp):
        body = open(lp, "r", encoding="utf-8").read()
        if ("| **%s** |" % decision) not in body:
            note = "| **%s** | Actions review provenance artifact_id %s; reviewed_sha %s; kayit provenance'tan uretildi |\n" % (decision, record["provenance"]["artifact_id"], record["reviewed_sha"])
            with open(lp, "a", encoding="utf-8") as fh: fh.write(note)
    return rp, jp


def main():
    try:
        adir = arg_value("--artifact-dir", "review-artifact")
        root = arg_value("--root", ".")
        repo = arg_value("--repo")
        artifact_id = int(arg_value("--artifact-id", "0"))
        digest = arg_value("--artifact-digest")
        if not repo: raise ValueError("--repo OWNER/REPO gerekli")
        report, prov = read_artifact(adir)
        rec = build_record(prov, report, repo, artifact_id, digest)
        rp, jp = write_closing(root, report, rec, append_log="--no-log" not in sys.argv)
        print("CLOSING_OK decision=%s report=%s record=%s" % (rec["decision_id"], rp, jp))
        return 0
    except (OSError, ValueError, KeyError, TypeError) as x:
        print("CLOSING_FAIL %s: %s" % (type(x).__name__, str(x)[:220]))
        return 1


def fixture(tmp):
    sha, mb = "a" * 40, "b" * 40
    ev = [{"komut": "cmd1", "exit": 0}, {"komut": "cmd2", "exit": 0}, {"komut": "cmd3", "exit": 1}]
    report = ("# Bagimsiz inceleme\nbuilder_model: bildirilmedi\nreviewer_model: deepseek-v4.1-flash-free\nINCELENDI_SHA: %s\nYUKSEK: 0 ORTA: 0 DUSUK: 0\n## PARCA 1/1\n--- RUNNER_KANIT_DETERMINISTIK ---\ncmd1 -> exit 0\ncmd2 -> exit 0\ncmd3 -> exit 1\n" % sha).encode()
    prov = {"schema": 5, "decision": "D-999", "reviewed_sha": sha, "merge_base": mb, "run_id": 42, "source_run_id": 7, "report_sha256": hashlib.sha256(report).hexdigest(),
            "builder": "devin", "builder_model": "bildirilmedi", "reviewer_model": "deepseek-v4.1-flash-free",
            "parts": [{"paths": ["x"], "yuksek": 0, "orta": 0, "dusuk": 0}], "kanit": ev}
    ad = os.path.join(tmp, "artifact"); os.makedirs(ad)
    open(os.path.join(ad, "review.md"), "wb").write(report)
    open(os.path.join(ad, "provenance.json"), "w").write(json.dumps(prov))
    return ad, report, prov


def self_test():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    res = []
    def t(name, ok):
        res.append(bool(ok)); print(("[OK]   " if ok else "[FAIL] ") + name)
    tmp = tempfile.mkdtemp(prefix="review-closing-test-")
    ad, report, prov = fixture(tmp)
    rec = build_record(prov, report, "o/r", 11, "sha256:" + "0" * 64, "devin", "bildirilmedi")
    t("C1 provenance'tan review record uretildi", rec["reviewer"] == "github-actions" and rec["provenance"]["artifact_id"] == 11)
    root = os.path.join(tmp, "root"); os.makedirs(root)
    rp, jp = write_closing(root, report, rec)
    t("C2 rapor bayt-esit yazildi", open(rp, "rb").read() == report)
    t("C3 review json yazildi", json.load(open(jp))["reviewed_sha"] == "a" * 40)
    bad = dict(prov, report_sha256="0" * 64)
    try: build_record(bad, report, "o/r", 11, "sha256:" + "0" * 64, "devin", "bildirilmedi"); ok = False
    except ValueError: ok = True
    t("C4 hash uyusmazligi FAIL", ok)
    # ci_gate.check_review ayni commit'te: kucuk gercek git reposu; uretici kendisi git kullanmaz.
    import ci_gate as gate
    gr = os.path.join(tmp, "gitroot"); os.makedirs(gr)
    def g(*a):
        p = subprocess.run(["git", "-C", gr] + list(a), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if p.returncode != 0: raise RuntimeError(a)
    g("init", "-q"); g("config", "user.email", "t@t"); g("config", "user.name", "t"); g("checkout", "-q", "-b", "master")
    os.makedirs(os.path.join(gr, "superagent/00_charter"))
    reg = {"version": 1, "reviewers": [{"kimlik": "github-actions", "model": "actions/review-workflow", "url_tipi": "yok", "kritik": True, "zorunlu": True}]}
    open(os.path.join(gr, gate.REGISTRY), "w").write(json.dumps(reg))
    g("add", "."); g("commit", "-q", "-m", "base"); base = subprocess.check_output(["git", "-C", gr, "rev-parse", "HEAD"]).decode().strip()
    g("update-ref", "refs/remotes/origin/master", base)
    real_report = report.replace(("a" * 40).encode(), base.encode())
    real_prov = dict(prov, reviewed_sha=base, report_sha256=hashlib.sha256(real_report).hexdigest())
    real_rec = build_record(real_prov, real_report, "o/r", 11, "sha256:" + "0" * 64, "devin", "bildirilmedi")
    write_closing(gr, real_report, real_rec)
    g("add", "."); g("commit", "-q", "-m", "closing"); head = subprocess.check_output(["git", "-C", gr, "rev-parse", "HEAD"]).decode().strip()
    rr = gate.R(quiet=True)
    gate.check_review(rr, gr, base, head, "999", critical=True, branch="d-999-x", review_check=lambda *a: [])
    t("C5 zorunlu=true fixture: check_review ayni closing commit PASS", rr.fail == 0)
    try: build_record(prov, report.replace(b"builder_model: bildirilmedi", b"builder_model: baska/model"), "o/r", 11, "sha256:" + "0" * 64, "devin", "bildirilmedi"); ok = False
    except ValueError: ok = True
    t("C6 builder_model celiskisi FAIL", ok)
    print("SELFTEST PASS (%d/%d)" % (len(res), len(res)) if all(res) else "SELFTEST FAIL (%d/%d)" % (sum(res), len(res)))
    return 0 if all(res) else 1


if __name__ == "__main__":
    sys.exit(self_test() if "--self-test" in sys.argv else main())
