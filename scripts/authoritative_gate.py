#!/usr/bin/env python3
"""D-281 authoritative gate olcum adimi: PR'i API'den cozer, PR kodunu calistirmadan master ci_gate'i kosar, check sonucunu JSON'a yazar."""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, textwrap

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
    if not m: return "", ""
    dec = "D-" + m.group(1)
    path = "superagent/03_briefs/%s_INDEPENDENT_REVIEW.md" % dec
    q = subprocess.run(["git", "-C", root, "show", "%s:%s" % (pr["head_sha"], path)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    if q.returncode != 0: return "", ""
    url = "https://github.com/%s/blob/%s/%s" % (repo, pr["head_sha"], path)
    return path, url


def artifact_hash_from_output(output):
    """Yalniz satir basindaki gecerli ci_gate artifact-hash isaretini okur; birden cok farkli/bozuk degerde kod yok."""
    rows = re.findall(r"(?m)^BOOTSTRAP_RAPOR_SHA256=([^\r\n]*)", (output or "").replace("\r\n", "\n"))
    if not rows: return ""
    good = [x for x in rows if re.fullmatch(r"[0-9a-f]{64}", x)]
    return good[0] if len(good) == len(rows) and len(set(good)) == 1 else ""


def make_result(root, repo, pr, rc, output, trigger):
    rp, ru = report_facts(root, pr, repo)
    hx = artifact_hash_from_output(output)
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
    else:
        rows += ["", "UYARI: dogrulanmis artifact raporu yok; bu ozetteki hicbir metni onay kodu olarak kullanmayin. PR'daki rapor dosyasinin hash'i tek basina yeterli degildir."]
    rows += ["", "```", result.get("output_tail", "")[-12000:], "```"]
    with open(path, "a", encoding="utf-8") as fh: fh.write("\n".join(rows) + "\n")


def finish_result(root, repo, pr, rc, output, trigger, outpath, summary_path):
    result = make_result(root, repo, pr, rc, output, trigger)
    with open(outpath, "w", encoding="utf-8") as fh: json.dump(result, fh, ensure_ascii=False, sort_keys=True)
    write_job_summary(summary_path or os.environ.get("GITHUB_STEP_SUMMARY", ""), result)
    print("AUTHORITATIVE_GATE_%s pr=%d head=%s rc=%d" % (result["conclusion"].upper(), pr["number"], pr["head_sha"], result["gate_rc"]))
    return result


def compute(root, repo, event, outpath, fetch_json=gh_json, fetch_objects=fetch_pr_objects, gate_runner=run_ci_gate, summary_path=""):
    prn, trigger = resolve_trigger(event, repo, fetch_json)
    pr = resolve_pr(repo, prn, fetch_json)
    if pr["base_ref"] != "master":
        msg = "BASE_REF_MASTER_DEGIL: base=%s. Zorunlu kontrol commit SHA uzerinden tum PR'lara uygulanir; tabani master yapip workflow_dispatch ile yeniden kos." % pr["base_ref"]
        return finish_result(root, repo, pr, 2, msg, trigger, outpath, summary_path or os.environ.get("GITHUB_STEP_SUMMARY", ""))
    fd, ep = tempfile.mkstemp(prefix="agentos-gate-event-", dir=root)
    os.close(fd)
    try:
        try:
            fetch_objects(root, pr)
            with open(ep, "w", encoding="utf-8") as fh: json.dump({"pull_request": {"number": pr["number"], "user": {"login": pr["user"]}}}, fh)
            p = gate_runner(root, pr, ep)
            return finish_result(root, repo, pr, p.returncode, p.stdout.decode("utf-8", "replace"), trigger, outpath, summary_path or os.environ.get("GITHUB_STEP_SUMMARY", ""))
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as e:
            return finish_result(root, repo, pr, 2, "olcum kurulamadi; failure gercek head'e yazilir: " + str(e)[:500], trigger, outpath, summary_path or os.environ.get("GITHUB_STEP_SUMMARY", ""))
    finally:
        try: os.unlink(ep)
        except OSError: pass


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
    ok, total = 0, 0
    def t(name, cond):
        nonlocal ok, total; total += 1; ok += bool(cond); print(("[OK]   " if cond else "[FAIL] ") + name)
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
    pr_run = textwrap.dedent(vw.split("  promote:\n", 1)[1].split("        run: |\n", 1)[1])
    def promote(app, gate=1):
        """Gercek promote betigini sahte gh ile kosar: butun check'ler success; stable yazimi `yaz` dosyasina duser."""
        d = tempfile.mkdtemp(prefix="_ag_promote_", dir=root)
        try:
            with open(os.path.join(d, "gh"), "w", encoding="utf-8") as fh:
                fh.write('#!/bin/sh\ncase "$*" in *"/pulls"*) echo %s ;; *agentos-gate*) echo %d ;; *check-runs*gate*) echo 3 ;; *check-runs*) echo 2 ;; *PATCH*|*POST*) echo x > "%s/yaz" ;; esac\n' % (sha, gate, d))
            os.chmod(os.path.join(d, "gh"), 0o755)
            p = subprocess.run(["bash", "-c", pr_run], env={"PATH": d + os.pathsep + os.environ["PATH"], "REPO": repo, "SHA": sha, "AGENTOS_GATE_APP_ID": app}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30)
            return p.returncode, os.path.exists(os.path.join(d, "yaz"))
        finally: shutil.rmtree(d, ignore_errors=True)
    t("G10 promote: App ID yok/bozuksa stable yazilmaz, App-pinli success varsa yazilir",
      promote("") == (1, False) and promote("12x") == (1, False) and promote("123", 0) == (1, False) and promote("123") == (0, True) and ".app.id ==" in vw)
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
    def fjtaban(path):
        if "/pulls/7" in path: return {"state": "open", "number": 7, "html_url": "u", "user": {"login": "devin"}, "head": {"sha": sha, "ref": branch, "repo": {"full_name": repo}}, "base": {"ref": "taban"}}
        raise OSError("unknown")
    called = []
    out = os.path.join(root, "_ag_selftest_result.json")
    try:
        rb = compute(root, repo, {"inputs": {"pr_number": "7"}}, out, fetch_json=fjtaban, fetch_objects=lambda r, p: called.append("fetch"), gate_runner=lambda r, p, e: called.append("gate"), summary_path="")
        data = json.load(open(out, encoding="utf-8"))
        os.unlink(out)
        baseok = rb["conclusion"] == "failure" and data["gate_rc"] == 2 and not called and "workflow_dispatch" in data["output_tail"]
    except Exception:
        baseok = False
    t("G18 compute base master degilse success yazmaz ve kurtarma metni verir", baseok)
    vals = artifact_hash_from_output("  BOOTSTRAP_RAPOR_SHA256=" + "e" * 64 + "\nBOOTSTRAP_RAPOR_SHA256=" + "f" * 64 + "\nBOOTSTRAP_RAPOR_SHA256=x\n")
    vals2 = artifact_hash_from_output("BOOTSTRAP_RAPOR_SHA256=" + "e" * 64 + "\nBOOTSTRAP_RAPOR_SHA256=" + "e" * 64 + "\n")
    t("G19 hash isareti satir basi+tek farkli deger; coklu/bozuk degerde kod yok", vals == "" and vals2 == "e" * 64)
    sp = os.path.join(root, "_ag_summary.md")
    try:
        write_job_summary(sp, {"pr_number": 7, "head_sha": sha, "conclusion": "failure", "report_sha256": "", "report_url": "", "output_tail": "x"})
        sm = open(sp, encoding="utf-8").read(); os.unlink(sp)
        smok = "dogrulanmis artifact raporu yok" in sm and "RAPOR: " not in sm
    except Exception:
        smok = False
    t("G20 dogrulanmis artifact yoksa operator ozeti onay kodu gostermez", smok)
    oldrf = globals()["report_facts"]
    try:
        globals()["report_facts"] = lambda r, p, rr: ("committed-report", "u")
        committed_only = make_result(root, repo, pr, 1, "hic isaret yok", "test").get("report_sha256") == ""
    finally:
        globals()["report_facts"] = oldrf
    t("G23 artifact hash yoksa PR'daki committed rapor hash'i koda donusmez", committed_only)
    def boom_fetch(r, p): raise ValueError("fetch-boom")
    try:
        rf = compute(root, repo, {"inputs": {"pr_number": "7"}}, out, fetch_json=fj, fetch_objects=boom_fetch, gate_runner=lambda r, p, e: P(), summary_path="")
        data = json.load(open(out, encoding="utf-8")); os.unlink(out)
        failhead = rf["conclusion"] == "failure" and data["head_sha"] == sha and data["pr_number"] == 7
    except Exception:
        failhead = False
    t("G21 PR/head cozulebildiyse olcum hatasi gercek head'e failure yazar", failhead)
    e2eok = False
    tmp = tempfile.mkdtemp(prefix="_ag_e2e_", dir=root)
    try:
        import ci_gate as cg
        q = cg._Repo(tmp, "r")
        q.g("checkout", "-q", "master")
        os.makedirs(os.path.join(q.root, "scripts"), exist_ok=True)
        shutil.copyfile(os.path.join(root, "scripts", "ci_gate.py"), os.path.join(q.root, "scripts", "ci_gate.py"))
        q.g("add", "scripts/ci_gate.py"); q.g("commit", "-q", "-m", "trusted-gate")
        q.g("update-ref", "refs/remotes/origin/master", "master")
        q.g("checkout", "-q", "-b", "taban", "master"); q.commit({"tools/office_control.py": "c = 2\n"})
        q.g("update-ref", "refs/remotes/origin/taban", "taban")
        q.g("checkout", "-q", "-b", "duzeltme-notu", "taban"); hsha = q.commit({"agentos99-test.md": "# not\n"})
        fd, ep = tempfile.mkstemp(prefix="ag-e2e-event-", dir=q.root); os.close(fd)
        with open(ep, "w", encoding="utf-8") as fh: json.dump({"pull_request": {"number": 7, "user": {"login": "devin"}}}, fh)
        prt = {"number": 7, "head_sha": hsha, "head_ref": "duzeltme-notu", "base_ref": "taban", "user": "devin"}
        prm = dict(prt, base_ref="master")
        pt = run_ci_gate(q.root, prt, ep); pm = run_ci_gate(q.root, prm, ep)
        os.unlink(ep)
        def fjh(path):
            if "/pulls/7" in path: return {"state": "open", "number": 7, "html_url": "u", "user": {"login": "devin"}, "head": {"sha": hsha, "ref": "duzeltme-notu", "repo": {"full_name": repo}}, "base": {"ref": "taban"}}
            raise OSError("unknown")
        out = os.path.join(root, "_ag_e2e_result.json")
        rr = compute(q.root, repo, {"inputs": {"pr_number": "7"}}, out, fetch_json=fjh, fetch_objects=lambda r, p: None, summary_path="")
        data = json.load(open(out, encoding="utf-8")); os.unlink(out)
        e2eok = pt.returncode == 0 and pm.returncode != 0 and rr["conclusion"] == "failure" and rr["gate_rc"] == 2 and data["base_ref"] == "taban"
    except Exception as e:
        print("G22DEBUG " + repr(e)[:300])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    t("G22 gercek ci_gate repro: taban PASS/master FAIL; authoritative base guard success uretmez", e2eok)
    def fjmulti(path):
        if "/commits/" in path: return [
            {"state": "open", "number": 7, "head": {"sha": sha, "ref": branch, "repo": {"full_name": repo}}},
            {"state": "open", "number": 8, "head": {"sha": sha, "ref": branch, "repo": {"full_name": repo}}}]
        raise OSError("unknown")
    try: resolve_trigger(ev, repo, fjmulti); multi = False
    except ValueError: multi = True
    t("G24 ayni SHA+dal icin birden cok acik PR commit-fallback'de fail-closed", multi)
    print("SELFTEST %s (%d/%d)" % ("PASS" if ok == total else "FAIL", ok, total))
    return 0 if ok == total else 1


if __name__ == "__main__":
    sys.exit(main())
