#!/usr/bin/env python3
"""D-281 authoritative gate olcum adimi: PR'i API'den cozer, PR kodunu calistirmadan master ci_gate'i kosar, check sonucunu JSON'a yazar."""
import argparse, hashlib, json, os, re, subprocess, sys, tempfile

SHA_RE = re.compile(r"^[0-9a-f]{40}$")
REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
REF_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{0,120}$")
BRANCH_RE = re.compile(r"^d-([0-9]{3})-[a-z0-9-]+$")
RUN_NAME_RE = re.compile(r"^review-([0-9a-f]{40})-(.+)$")
VERIFY_PATH = ".github/workflows/verify.yml"
REVIEW_PATH = ".github/workflows/review.yml"


def gh_json(path):
    p = subprocess.run(["gh", "api", path], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    if p.returncode != 0: raise OSError("gh api rc=%d" % p.returncode)
    try: return json.loads(p.stdout.decode("utf-8", "replace"))
    except ValueError: raise OSError("gh api JSON degil")


def valid_ref(x):
    return isinstance(x, str) and bool(REF_RE.fullmatch(x)) and not x.startswith(("/", "-")) and ".." not in x and not x.endswith(("/", ".lock"))


def valid_prno(x): return type(x) is int and x > 0


def one_pr_from_commit(repo, sha, branch, fetch_json):
    if not SHA_RE.fullmatch(sha or "") or not valid_ref(branch): raise ValueError("commit/dal cozumu gecersiz")
    rows = fetch_json("repos/%s/commits/%s/pulls" % (repo, sha))
    if not isinstance(rows, list): raise ValueError("commit pulls liste degil")
    out = []
    for x in rows:
        if not isinstance(x, dict): continue
        h, hr = x.get("head") or {}, x.get("head") or {}
        if x.get("state") == "open" and h.get("sha") == sha and h.get("ref") == branch and (h.get("repo") or {}).get("full_name") == repo:
            out.append(x)
    nums = sorted(set(x.get("number") for x in out if valid_prno(x.get("number"))))
    if len(nums) != 1: raise ValueError("commit+branch tek acik PR degil")
    return nums[0]


def resolve_trigger(event, repo, fetch_json=gh_json):
    """workflow_dispatch ya da workflow_run payload'undan PR numarasini guvenli cozer."""
    if not isinstance(event, dict): raise ValueError("event nesne degil")
    if isinstance(event.get("inputs"), dict) and event["inputs"].get("pr_number") not in (None, ""):
        try: prn = int(str(event["inputs"].get("pr_number")))
        except (TypeError, ValueError): raise ValueError("workflow_dispatch pr_number sayi degil")
        if not valid_prno(prn): raise ValueError("workflow_dispatch pr_number gecersiz")
        return prn, "workflow_dispatch"
    wr = event.get("workflow_run")
    if not isinstance(wr, dict): raise ValueError("workflow_run payload yok")
    path = str(wr.get("path", "")).split("@")[0]
    if path not in (VERIFY_PATH, REVIEW_PATH): raise ValueError("beklenmeyen kaynak workflow")
    prs = wr.get("pull_requests") or []
    if isinstance(prs, list) and len(prs) == 1 and valid_prno((prs[0] or {}).get("number")):
        return int(prs[0]["number"]), "workflow_run.pull_requests"
    if len(prs) > 1: raise ValueError("workflow_run birden cok PR ile bagli")
    sha, branch = "", ""
    if path == VERIFY_PATH:
        sha, branch = wr.get("head_sha") or "", wr.get("head_branch") or ""
    else:
        for val in (wr.get("name"), wr.get("display_title")):
            m = RUN_NAME_RE.fullmatch(val) if isinstance(val, str) else None
            if m: sha, branch = m.group(1), m.group(2); break
    return one_pr_from_commit(repo, sha, branch, fetch_json), "commit_fallback"


def resolve_pr(repo, prn, fetch_json=gh_json):
    if not REPO_RE.fullmatch(repo or "") or not valid_prno(prn): raise ValueError("repo/pr numarasi gecersiz")
    pr = fetch_json("repos/%s/pulls/%d" % (repo, prn))
    if not isinstance(pr, dict) or pr.get("state") != "open": raise ValueError("PR acik degil/okunamadi")
    head, base, user = pr.get("head") or {}, pr.get("base") or {}, pr.get("user") or {}
    sha, branch, bref, login = head.get("sha"), head.get("ref"), base.get("ref"), user.get("login")
    if (head.get("repo") or {}).get("full_name") != repo: raise ValueError("fork PR desteklenmiyor")
    if not SHA_RE.fullmatch(sha or "") or not valid_ref(branch) or not valid_ref(bref) or not isinstance(login, str) or not login:
        raise ValueError("PR head/base/user alanlari gecersiz")
    return {"number": prn, "head_sha": sha, "head_ref": branch, "base_ref": bref, "user": login,
            "url": pr.get("html_url") or ""}


def fetch_pr_objects(root, pr):
    if not valid_ref(pr["base_ref"]): raise ValueError("base ref gecersiz")
    spec = "+refs/pull/%d/head:refs/agentos/pr-%d" % (pr["number"], pr["number"])
    base = "+refs/heads/%s:refs/remotes/origin/%s" % (pr["base_ref"], pr["base_ref"])
    p = subprocess.run(["git", "-C", root, "fetch", "--no-tags", "origin", spec, base], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=90)
    if p.returncode != 0: raise ValueError("git fetch rc=%d" % p.returncode)
    q = subprocess.run(["git", "-C", root, "rev-parse", "refs/agentos/pr-%d^{commit}" % pr["number"]], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20)
    if q.returncode != 0 or q.stdout.decode().strip() != pr["head_sha"]: raise ValueError("fetch edilen PR head API sha ile uyusmuyor")


def gate_env(root, pr, event_file):
    env = dict(os.environ)
    env.update({"CI_EVENT": "pull_request", "CI_BASE_REF": pr["base_ref"], "CI_HEAD_REF": pr["head_ref"], "CI_HEAD_SHA": pr["head_sha"], "GITHUB_EVENT_PATH": event_file})
    return env


def run_ci_gate(root, pr, event_file):
    env = gate_env(root, pr, event_file)
    script = os.path.join(root, "scripts", "ci_gate.py")
    return subprocess.run([sys.executable, script, "--root", root, "--from-env"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, timeout=300)


def report_facts(root, pr, repo):
    m = BRANCH_RE.fullmatch(pr.get("head_ref") or "")
    if not m: return "", "", ""
    dec = "D-" + m.group(1)
    path = "superagent/03_briefs/%s_INDEPENDENT_REVIEW.md" % dec
    q = subprocess.run(["git", "-C", root, "show", "%s:%s" % (pr["head_sha"], path)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    if q.returncode != 0: return "", "", ""
    hx = hashlib.sha256(q.stdout).hexdigest()
    url = "https://github.com/%s/blob/%s/%s" % (repo, pr["head_sha"], path)
    return hx, path, url


def make_result(root, repo, pr, rc, output, trigger):
    hx, rp, ru = report_facts(root, pr, repo)
    artifact_hx = re.search(r"BOOTSTRAP_RAPOR_SHA256=([0-9a-f]{64})", output or "")
    if artifact_hx: hx = artifact_hx.group(1)
    concl = "success" if rc == 0 else "failure"
    tail = "\n".join((output or "").splitlines()[-80:])
    return {"version": 1, "repo": repo, "pr_number": pr["number"], "head_sha": pr["head_sha"], "head_ref": pr["head_ref"], "base_ref": pr["base_ref"],
            "conclusion": concl, "gate_rc": rc, "trigger": trigger, "report_sha256": hx, "report_path": rp, "report_url": ru,
            "output_tail": tail[-60000:]}


def write_job_summary(path, result):
    if not path: return
    code = (result.get("report_sha256") or "")[:16]
    rows = ["# agentos-gate olcum ozeti", "", "PR: #%s" % result["pr_number"], "HEAD: `%s`" % result["head_sha"], "Sonuc: `%s`" % result["conclusion"]]
    if code:
        rows += ["", "Operator GitHub onayina kopyalanacak satir:", "", "`RAPOR: %s`" % code, "", "Rapor: " + result.get("report_url", "")]
    rows += ["", "```", result.get("output_tail", "")[-12000:], "```"]
    with open(path, "a", encoding="utf-8") as fh: fh.write("\n".join(rows) + "\n")


def compute(root, repo, event, outpath, fetch_json=gh_json, fetch_objects=fetch_pr_objects, gate_runner=run_ci_gate, summary_path=""):
    prn, trigger = resolve_trigger(event, repo, fetch_json)
    pr = resolve_pr(repo, prn, fetch_json)
    fetch_objects(root, pr)
    fd, ep = tempfile.mkstemp(prefix="agentos-gate-event-", dir=root)
    os.close(fd)
    try:
        with open(ep, "w", encoding="utf-8") as fh: json.dump({"pull_request": {"number": pr["number"], "user": {"login": pr["user"]}}}, fh)
        p = gate_runner(root, pr, ep)
        result = make_result(root, repo, pr, p.returncode, p.stdout.decode("utf-8", "replace"), trigger)
    finally:
        try: os.unlink(ep)
        except OSError: pass
    with open(outpath, "w", encoding="utf-8") as fh: json.dump(result, fh, ensure_ascii=False, sort_keys=True)
    write_job_summary(summary_path or os.environ.get("GITHUB_STEP_SUMMARY", ""), result)
    print("AUTHORITATIVE_GATE_%s pr=%d head=%s rc=%d" % (result["conclusion"].upper(), pr["number"], pr["head_sha"], result["gate_rc"]))
    return result


def failure_result(repo, outpath, err):
    result = {"version": 1, "repo": repo, "pr_number": 0, "head_sha": "0" * 40, "head_ref": "", "base_ref": "", "conclusion": "failure",
              "gate_rc": 2, "trigger": "setup", "report_sha256": "", "report_path": "", "report_url": "", "output_tail": "kurulum/cozumleme hatasi: " + str(err)[:500]}
    try:
        with open(outpath, "w", encoding="utf-8") as fh: json.dump(result, fh, ensure_ascii=False, sort_keys=True)
    except OSError: pass
    return result


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="."); ap.add_argument("--out", default="gate-result.json"); ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test: return self_test()
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    try:
        if not REPO_RE.fullmatch(repo or ""): raise ValueError("GITHUB_REPOSITORY gecersiz")
        event = json.load(open(os.environ.get("GITHUB_EVENT_PATH", ""), encoding="utf-8"))
        result = compute(a.root, repo, event, a.out)
        return 0 if result["conclusion"] == "success" else 1
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as e:
        failure_result(repo, a.out, e)
        print("AUTHORITATIVE_GATE_SETUP_FAIL " + str(e)[:240])
        return 2


def self_test():
    ok = 0
    def t(name, cond):
        nonlocal ok; ok += bool(cond); print(("[OK]   " if cond else "[FAIL] ") + name)
    sha, branch, repo = "a" * 40, "d-281-x", "o/r"
    def fj(path):
        if "/commits/" in path: return [{"state": "open", "number": 7, "head": {"sha": sha, "ref": branch, "repo": {"full_name": repo}}}]
        if "/pulls/7" in path: return {"state": "open", "number": 7, "html_url": "u", "user": {"login": "devin"}, "head": {"sha": sha, "ref": branch, "repo": {"full_name": repo}}, "base": {"ref": "master"}}
        raise OSError("unknown")
    t("G01 workflow_dispatch pr_number cozulur", resolve_trigger({"inputs": {"pr_number": "7"}}, repo, fj)[0] == 7)
    ev = {"workflow_run": {"path": VERIFY_PATH, "head_sha": sha, "head_branch": branch, "pull_requests": []}}
    t("G02 verify workflow_run fallback commit+branch tek PR cozer", resolve_trigger(ev, repo, fj)[0] == 7)
    ev2 = {"workflow_run": {"path": REVIEW_PATH, "name": "review-%s-%s" % (sha, branch), "pull_requests": []}}
    t("G03 review run adi fallback cozer", resolve_trigger(ev2, repo, fj)[0] == 7)
    try: resolve_trigger({"inputs": {"pr_number": "x"}}, repo, fj); bad = False
    except ValueError: bad = True
    t("G04 bozuk workflow_dispatch input fail-closed", bad)
    pr = resolve_pr(repo, 7, fj)
    t("G05 PR API alanlari sha/ref/user dogrulanir", pr["head_sha"] == sha and pr["user"] == "devin")
    try: fetch_pr_objects(".", dict(pr, base_ref="master;evil")); fb = False
    except ValueError as x: fb = str(x) == "base ref gecersiz"
    t("G06 base ref enjeksiyonu reddedilir", fb)
    root = os.getcwd()
    class P:
        returncode = 1
        stdout = b"[FAIL] x\nCI_GATE FAIL\n"
    calls = []
    try:
        out = os.path.join(root, "_ag_selftest_result.json")
        compute(root, repo, {"inputs": {"pr_number": "7"}}, out, fetch_json=fj, fetch_objects=lambda r, p: calls.append("fetch"), gate_runner=lambda r, p, e: P(), summary_path="")
        data = json.load(open(out, encoding="utf-8"))
        os.unlink(out)
        okc = data["conclusion"] == "failure" and data["head_sha"] == sha and calls == ["fetch"]
    except Exception:
        okc = False
    t("G07 gate rc!=0 failure result yazar ve PR nesnesi fetch edilir", okc)
    wf = open(".github/workflows/authoritative-gate.yml", encoding="utf-8").read()
    t("G08 workflow master ref/environment gate/workflow_run+dispatch tanimli", "ref: master" in wf and "environment: gate" in wf and "workflow_run:" in wf and "workflow_dispatch:" in wf and "cancel-in-progress: false" in wf)
    pre, post = wf.split("- name: agentos-gate check-run yaz", 1)
    t("G09 App private key yalniz check yazan son adimda", "AGENTOS_GATE_PRIVATE_KEY" not in pre and "AGENTOS_GATE_PRIVATE_KEY" in post and "neutral" not in post and "skipped" not in post)
    vw = open(".github/workflows/verify.yml", encoding="utf-8").read()
    t("G10 promote gecis donemi: App ID yoksa eski gate, varsa app.id-pinli agentos-gate; eski gate job kalir",
      "AGENTOS_GATE_APP_ID" in vw and ".app.id ==" in vw and 'select(. == "gate" or . == "ubuntu" or . == "windows")' in vw and "  gate:" in vw)
    def fjfork(path):
        if "/pulls/7" in path: return {"state": "open", "number": 7, "user": {"login": "devin"}, "head": {"sha": sha, "ref": branch, "repo": {"full_name": "evil/fork"}}, "base": {"ref": "master"}}
        raise OSError("unknown")
    try: resolve_pr(repo, 7, fjfork); ff = False
    except ValueError: ff = True
    t("G11 fork PR authoritative gate'de desteklenmez", ff)
    try: resolve_trigger({"workflow_run": {"path": ".github/workflows/evil.yml", "head_sha": sha, "head_branch": branch, "name": "review-%s-%s" % (sha, branch), "pull_requests": []}}, repo, fj); uw = False
    except ValueError: uw = True
    t("G12 beklenmeyen workflow_run kaynagi reddedilir", uw)
    def fjbadsha(path):
        if "/pulls/7" in path: return {"state": "open", "number": 7, "user": {"login": "devin"}, "head": {"sha": "xyz", "ref": branch, "repo": {"full_name": repo}}, "base": {"ref": "master"}}
        raise OSError("unknown")
    try: resolve_pr(repo, 7, fjbadsha); bs = False
    except ValueError: bs = True
    t("G13 API head_sha hex degilse FAIL", bs)
    rw = open(".github/workflows/review.yml", encoding="utf-8").read()
    t("G14 review job izinlerinde pull-requests read var", "pull-requests: read" in rw)
    t("G15 review workflow acikca master checkout eder", "ref: master" in rw)
    outx = make_result(root, repo, pr, 1, "x\nBOOTSTRAP_RAPOR_SHA256=" + "e" * 64 + "\n", "test")
    t("G16 ozet RAPOR kodu ci_gate'in artifact-hash ciktisindan gelir", outx.get("report_sha256") == "e" * 64)
    cs = open("scripts/ci_gate.py", encoding="utf-8").read()
    t("G17 ci_gate artifact hash'ini bootstrap olcum ciktisina yazar", "BOOTSTRAP_RAPOR_SHA256=" in cs and "artifact_facts.get" in cs)
    print("SELFTEST %s (%d/17)" % ("PASS" if ok == 17 else "FAIL", ok))
    return 0 if ok == 17 else 1


if __name__ == "__main__":
    sys.exit(main())
