#!/usr/bin/env python3
"""D-281 v7.5 taslak: Actions artifact provenance dogrulayici (stdlib-only).
Artifact yalniz zip verisi olarak okunur. reviewed_sha kaynak verify run.head_sha'ya baglidir; kapanis commit'i head'i ilerletebilir. Public repoda attestation zorunlu ek katmandir."""
import hashlib, io, json, os, re, subprocess, sys, tempfile, zipfile

RUN_RE = re.compile(r"^https://github\.com/([^/]+/[^/]+)/actions/runs/([0-9]+)$")
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
DIGEST_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
VERDICT_RE = re.compile(r"^\s*(?:\*\*)?Y[UÜ]KSEK\s*:?\s*(\d+)\s+ORTA\s*:?\s*(\d+)\s+D[UÜ]S[UÜ]K\s*:?\s*(\d+)(?:\*\*)?\s*$", re.I | re.M)
MAX_ARTIFACT = 2 * 1024 * 1024
MAX_REPORT = 256 * 1024
MAX_MEMBER = 512 * 1024
REVIEW_WORKFLOW = ".github/workflows/review.yml"
VERIFY_WORKFLOW = ".github/workflows/verify.yml"


def verify_source_result_error(src, jobs_payload):
    """Korunan PR'in ilk gate'i review kaydi yokken kirmizi olabilir; bu yuzden run conclusion success sarti degil job olcusu kullanilir."""
    if src.get("status") != "completed": return "kaynak verify run completed degil"
    jobs = jobs_payload.get("jobs") if isinstance(jobs_payload, dict) else None
    if not isinstance(jobs, list): return "kaynak verify jobs listesi yok"
    if jobs_payload.get("total_count", len(jobs)) != len(jobs): return "kaynak verify jobs sayfasi eksik"
    by = {}
    for job in jobs:
        if not isinstance(job, dict) or not isinstance(job.get("name"), str): return "kaynak verify job satiri gecersiz"
        if job.get("status") != "completed" or job.get("conclusion") in (None, "cancelled", "timed_out", "action_required"):
            return "kaynak verify job tamamlanmamis/iptal: " + job.get("name", "?")
        by.setdefault(job["name"], []).append(job)
    for name in ("ubuntu", "windows", "gate"):
        if len(by.get(name) or []) != 1: return "kaynak verify job eksik/tekrarli: " + name
    if any((by[name][0].get("conclusion") != "success") for name in ("ubuntu", "windows")): return "ubuntu/windows job success degil"
    if by["gate"][0].get("conclusion") not in ("success", "failure"): return "gate job success/failure disinda"
    extra = [j for j in jobs if j.get("name") not in ("ubuntu", "windows", "gate") and j.get("conclusion") not in ("success", "neutral", "skipped")]
    if extra: return "bilinmeyen verify job success degil: " + str(extra[0].get("name"))
    return None


def gh_json(path):
    p = subprocess.run(["gh", "api", path], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
    if p.returncode != 0: raise OSError("gh api %s rc=%d" % (path, p.returncode))
    return json.loads(p.stdout.decode("utf-8", "replace"))


def gh_bytes(path):
    p = subprocess.run(["gh", "api", path], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
    if p.returncode != 0: raise OSError("gh api %s rc=%d" % (path, p.returncode))
    return p.stdout


def gh_attestation_verify(path, repo, runner=subprocess.run):
    """Tek dosyayi gh CLI ile dogrular; hata metni dondurur, None = gecerli. stderr/secret loglanmaz."""
    vp = runner(["gh", "--version"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    vm = re.search(r"gh version (\d+)\.(\d+)\.(\d+)", vp.stdout.decode("utf-8", "replace")) if vp.returncode == 0 else None
    if not vm or tuple(int(x) for x in vm.groups()) < (2, 102, 0):
        return "gh cli >=2.102.0 gerekli (signer-workflow/source-ref CVE duzeltmesi)"
    cmd = ["gh", "attestation", "verify", path, "--repo", repo,
           "--signer-workflow", repo + "/" + REVIEW_WORKFLOW,
           "--source-ref", "refs/heads/master", "--deny-self-hosted-runners", "--format", "json"]
    p = runner(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
    if p.returncode != 0: return "gh attestation rc=%d" % p.returncode
    try: rows = json.loads(p.stdout.decode("utf-8", "replace"))
    except ValueError: return "gh attestation ciktisi JSON degil"
    return None if isinstance(rows, list) and rows else "gh attestation bos sonuc"


def err(errors, code, detail): errors.append((code, detail))


def verdicts(body):
    m = VERDICT_RE.findall((body or b"").decode("utf-8", "replace"))
    return None if len(m) != 1 else tuple(int(x) for x in m[0])


def validate(record, report, repo, decision, reviewed_sha, head_branch, fetch_json=gh_json, fetch_bytes=gh_bytes, verify_attestation=gh_attestation_verify):
    """Hata listesi dondurur; bos liste = gecerli. Ag/zip hatasi fail-closed."""
    errors = []
    try:
        if not isinstance(record, dict): raise ValueError("review record not object")
        prov = record.get("provenance")
        if not isinstance(prov, dict): raise ValueError("provenance yok")
        m = RUN_RE.match(prov.get("run_url") or "") if isinstance(prov.get("run_url"), str) else None
        if not m or m.group(1) != repo:
            err(errors, "run_url", "run_url bu repo biciminde degil"); raise ValueError("run_url")
        run_id = int(m.group(2))
        artifact_id, digest, source_run_id = prov.get("artifact_id"), prov.get("artifact_digest"), prov.get("source_run_id")
        if type(artifact_id) is not int or artifact_id <= 0: err(errors, "artifact_id", "pozitif int degil")
        if not isinstance(digest, str) or not DIGEST_RE.fullmatch(digest): err(errors, "artifact_digest", "sha256:<64hex> degil")
        if type(source_run_id) is not int or source_run_id <= 0: err(errors, "source_run_id", "pozitif int degil")
        if errors: raise ValueError("schema")

        run = fetch_json("repos/%s/actions/runs/%d" % (repo, run_id))
        if run.get("event") != "workflow_run": err(errors, "run_event", "review run workflow_run degil: %r" % run.get("event"))
        if str(run.get("path", "")).split("@")[0] != REVIEW_WORKFLOW: err(errors, "run_path", "review workflow path degil")
        if run.get("status") != "completed" or run.get("conclusion") != "success": err(errors, "run_result", "review run completed+success degil")
        want_run_name = "review-%s-%s" % (reviewed_sha, head_branch)
        if want_run_name not in (run.get("name"), run.get("display_title")): err(errors, "run_name_sha", "review run adi kaynak head SHA+dal tasimiyor")
        jobs = fetch_json("repos/%s/actions/runs/%d/jobs?per_page=100" % (repo, run_id)).get("jobs", [])
        if not any(j.get("name") == "review" and j.get("conclusion") == "success" for j in jobs): err(errors, "review_job", "review job success degil")
        repoinfo = fetch_json("repos/%s" % repo)
        repo_private = repoinfo.get("private")
        if repo_private not in (True, False): err(errors, "repo_visibility", "repo private alani okunamadi")

        expected_name = "%s-review-%s" % (decision, reviewed_sha)
        art = fetch_json("repos/%s/actions/artifacts/%d" % (repo, artifact_id))
        wr = art.get("workflow_run") or {}
        if wr.get("id") != run_id: err(errors, "artifact_run", "artifact baska run'a ait")
        if art.get("expired") is not False: err(errors, "artifact_expired", "artifact expired ya da alan yok")
        if art.get("digest") != digest: err(errors, "artifact_digest_api", "record digest ile API digest farkli")
        if type(art.get("size_in_bytes")) is not int or not 0 < art.get("size_in_bytes", 0) <= MAX_ARTIFACT: err(errors, "artifact_size", "artifact boyutu sinir disi")
        if art.get("name") != expected_name: err(errors, "artifact_name", "artifact adi karar+SHA+run bagli degil")
        listing = fetch_json("repos/%s/actions/artifacts?per_page=100&name=%s" % (repo, expected_name))
        arts = listing.get("artifacts") or []
        if listing.get("total_count", len(arts)) != len(arts): err(errors, "artifact_page", "artifact ad sorgusu sayfali/eksik; fail-closed")
        same = sorted([a for a in arts if isinstance(a, dict) and a.get("name") == expected_name and a.get("expired") is False], key=lambda x: int(x.get("id") or 0))
        trusted = []
        for cand in same:
            crun_id = (cand.get("workflow_run") or {}).get("id")
            if type(crun_id) is not int: continue
            try: crun = fetch_json("repos/%s/actions/runs/%d" % (repo, crun_id))
            except (OSError, ValueError, TypeError): continue
            if crun.get("event") == "workflow_run" and str(crun.get("path", "")).split("@")[0] == REVIEW_WORKFLOW \
                    and crun.get("status") == "completed" and crun.get("conclusion") == "success":
                trusted.append(cand)
        if not trusted or trusted[0].get("id") != artifact_id:
            err(errors, "artifact_trusted_first", "kayit ilk guvenilir review-workflow artifact'i degil; guvenilmeyen ayni-ad artifact yok sayilir")
        rows, total, page = [], None, 0
        while page < 10:  # ust sinir: 10 sayfa x 100 = 1000 success review run
            page += 1
            lrun = fetch_json("repos/%s/actions/workflows/%s/runs?event=workflow_run&status=success&per_page=100&page=%d" % (repo, os.path.basename(REVIEW_WORKFLOW), page))
            part = lrun.get("workflow_runs") or []
            if not isinstance(part, list): err(errors, "review_runs_page", "workflow_runs liste degil"); break
            rows += part; total = lrun.get("total_count", len(rows))
            if type(total) is not int or len(rows) >= total: break
        if type(total) is not int or len(rows) != total: err(errors, "review_runs_page", "review run listesi eksik/1000 ust sinirinda; fail-closed")
        scanned = 0
        for x in rows:
            xid = x.get("id") if isinstance(x, dict) else None
            if type(xid) is not int or want_run_name not in (x.get("name"), x.get("display_title")): continue
            scanned += 1
            if scanned > 20: err(errors, "review_run_scan_cap", "ayni SHA+dal icin 20'den fazla aday; fail-closed"); break
            xjobs = fetch_json("repos/%s/actions/runs/%d/jobs?per_page=100" % (repo, xid)).get("jobs", [])
            steps = next((j for j in xjobs if isinstance(j, dict) and j.get("name") == "review"), {}).get("steps")
            if not isinstance(steps, list): err(errors, "review_steps", "review job adimlari okunamadi"); continue
            if len(st := [q for q in steps if isinstance(q, dict) and q.get("name") == "artifact kapanis kimliklerini logla"]) != 1: err(errors, "review_steps", "artifact kapanis adimi eksik/tekrarli"); continue
            if st[0].get("conclusion") == "skipped": continue  # mesru skip/reuse: artifact uretmez
            if st[0].get("conclusion") != "success": err(errors, "review_steps", "artifact kapanis adimi success degil"); continue
            for attempt in range(1, x.get("run_attempt") if type(x.get("run_attempt")) is int else 1):
                aj = fetch_json("repos/%s/actions/runs/%d/attempts/%d/jobs?per_page=100" % (repo, xid, attempt)).get("jobs", [])
                if any(isinstance(j, dict) and j.get("name") == "review" and j.get("conclusion") == "success" for j in aj):
                    err(errors, "review_rerun_after_success", "onceki basarili review attempt sonrasi artifact yeniden uretilmis olabilir"); break
            al = fetch_json("repos/%s/actions/runs/%d/artifacts?per_page=100&name=%s" % (repo, xid, expected_name))
            ars = al.get("artifacts") or []
            if al.get("total_count", len(ars)) != len(ars): err(errors, "review_artifact_page", "run artifact listesi eksik")
            elif not any(isinstance(a, dict) and a.get("name") == expected_name and a.get("expired") is False for a in ars):
                err(errors, "review_run_artifact_missing", "basarili artifact-ureten review run icin canli artifact yok (silinmis/suresi dolmus)")
        zdata = fetch_bytes("repos/%s/actions/artifacts/%d/zip" % (repo, artifact_id))
        if len(zdata) > MAX_ARTIFACT: err(errors, "zip_size", "indirilen zip sinir ustu"); raise ValueError("zip_size")
        if hashlib.sha256(zdata).hexdigest() != digest.split(":", 1)[1]: err(errors, "zip_digest", "indirilen zip digest ile API digest farkli")
        try: zf = zipfile.ZipFile(io.BytesIO(zdata))
        except zipfile.BadZipFile: err(errors, "zip_format", "artifact zip degil"); raise ValueError("zip")
        names = sorted(zf.namelist())
        if names != ["provenance.json", "review.md"]: err(errors, "zip_entries", "zip entries %r" % names)
        for name in names:
            info = zf.getinfo(name)
            if name.startswith("/") or ".." in name.split("/") or info.file_size > MAX_MEMBER: err(errors, "zip_member", "guvenli/boyutlu uye degil")
        if errors: raise ValueError("zip")  # guvensiz/beklenmeyen uyeleri attestation icin diske yazma
        if repo_private is True: err(errors, "repo_private", "private repoda environment/attestation guvenligi esdeger degil; fail-closed")
        if repo_private is False:  # base/master validator politikasi: public repoda attestation zorunlu, PR/kayit secemez
            with tempfile.TemporaryDirectory() as td:
                for name in names:
                    data = zf.read(name)
                    fp = os.path.join(td, name)
                    with open(fp, "wb") as fh: fh.write(data)
                    try: aerr = verify_attestation(fp, repo)
                    except Exception as e: aerr = "verifier exception " + type(e).__name__
                    if aerr: err(errors, "attestation_" + name.replace(".", "_"), aerr)
        if errors: raise ValueError("zip")
        body = zf.read("review.md")
        if len(body) > MAX_REPORT: err(errors, "report_size", "rapor sinir ustu")
        if body != report: err(errors, "report_bytes", "committed rapor artifact baytlariyla ayni degil")
        if hashlib.sha256(body).hexdigest() != record.get("report_sha256"): err(errors, "report_hash", "report_sha256 artifact raporuyla uyusmuyor")
        vv = verdicts(body)
        if vv is None: err(errors, "artifact_verdict", "artifact raporunda tek verdict satiri yok")
        elif vv != (record.get("yuksek"), record.get("orta"), record.get("dusuk")):
            err(errors, "artifact_verdict_record", "artifact verdict ile review json yuksek/orta/dusuk farkli")
        try: inside = json.loads(zf.read("provenance.json").decode("utf-8"))
        except (ValueError, UnicodeDecodeError): inside = {}
        kanit = inside.get("kanit") if isinstance(inside, dict) else None
        if not isinstance(kanit, list) or len(kanit) < 3 or b"RUNNER_KANIT_DETERMINISTIK" not in body:
            err(errors, "runner_kanit", "deterministik runner kanit bolumu ya da en az 3 kanit yok")
        else:
            for row in kanit:
                cmd = row.get("komut") if isinstance(row, dict) else None
                if not isinstance(cmd, str) or cmd.encode("utf-8") not in body or type(row.get("exit")) is not int:
                    err(errors, "runner_kanit_komut", "kanit komutu raporda aynen yok ya da exit int degil"); break
        want = {"schema": 6, "decision": decision, "reviewed_sha": reviewed_sha, "head_branch": head_branch,
                "run_id": run_id, "source_run_id": source_run_id, "artifact_name": expected_name}
        for key, val in want.items():
            if inside.get(key) != val: err(errors, "provenance_" + key, "%s %r != %r" % (key, inside.get(key), val))
        for key in ("builder", "builder_model", "reviewer_model"):
            val = inside.get(key)
            if not isinstance(val, str) or not 0 < len(val) <= 120 or any(ord(c) < 32 or ord(c) == 127 for c in val):
                err(errors, "provenance_" + key, "kimlik alani yok/gecersiz")
            elif record.get(key) != val:
                err(errors, "provenance_" + key + "_record", "review json ile provenance kimligi farkli")
            else:
                rows = re.findall(r"^\s*" + key + r"\s*:\s*(.+?)\s*$", body.decode("utf-8", "replace"), re.I | re.M) if key.endswith("model") else [val]
                if key.endswith("model") and rows != [val]: err(errors, "provenance_" + key + "_report", "rapordaki deterministic model satiri provenance ile farkli")
        for key in ("base_sha", "base_ref", "pr_number", "substantive_sha256", "context_policy", "merge_base", "parts", "gate_contract_sha256", "cross_manifest_sha256", "verifier_template_facts"):
            if key not in inside: err(errors, "provenance_" + key, "alan yok")
        if not isinstance(inside.get("base_sha"), str) or not SHA_RE.fullmatch(inside.get("base_sha", "")): err(errors, "provenance_base_sha", "base_sha 40 hex degil")
        if not isinstance(inside.get("substantive_sha256"), str) or not re.fullmatch(r"[0-9a-f]{64}", inside.get("substantive_sha256", "")): err(errors, "provenance_substantive", "substantive_sha256 64 hex degil")
        for key in ("gate_contract_sha256", "cross_manifest_sha256"):
            if not isinstance(inside.get(key), str) or not re.fullmatch(r"[0-9a-f]{64}", inside.get(key, "")): err(errors, "provenance_" + key, "64 hex degil")
        vfact = inside.get("verifier_template_facts")
        if not isinstance(vfact, list): err(errors, "provenance_verifier_facts", "liste degil")
        else:
            for row in vfact:
                if not isinstance(row, dict) or not isinstance(row.get("path"), str) or row.get("byte_equal") not in (True, False) or row.get("gate_compatible") not in (True, False):
                    err(errors, "provenance_verifier_facts", "satir gecersiz"); break
                if row.get("gate_compatible") is not True:
                    err(errors, "verifier_gate_incompatible", "verifier ci_gate olcutunde -DryRun/-BaseRef desteklemiyor"); break
        cpol = inside.get("context_policy")
        modes = ("diff_u60_import40_signature160", "diff_u20_import40_signature160", "append_only_diff_u20", "kapanis_yolu")
        covered = []
        if not isinstance(cpol, list): err(errors, "context_policy", "liste degil")
        else:
            for row in cpol:
                if not isinstance(row, dict) or row.get("truncated") is not False or row.get("full_content") is not False or row.get("mode") not in modes:
                    err(errors, "context_policy_row", "baglam politikasi acik/durust degil"); break
        parts = inside.get("parts")
        if not isinstance(parts, list) or not parts: err(errors, "parts", "parca listesi bos/degil")
        else:
            sums = [0, 0, 0]
            for part in parts:
                ps = part.get("paths") if isinstance(part, dict) else None
                if not isinstance(ps, list) or not ps or not all(isinstance(x, str) for x in ps): err(errors, "part_paths", "parca yol listesi gecersiz"); break
                covered += ps
                for i, key in enumerate(("yuksek", "orta", "dusuk")):
                    if type(part.get(key)) is not int or part.get(key) < 0: err(errors, "part_verdict", "parca hukumleri int degil"); break
                    sums[i] += part.get(key)
            if body.count(b"## PARCA ") != len(parts): err(errors, "part_report_count", "rapordaki parca sayisi provenance ile farkli")
            if vv and tuple(sums) != vv: err(errors, "part_verdict_sum", "parca hukum toplamlari tek verdict ile farkli")
        mb = inside.get("merge_base") if isinstance(inside, dict) else None
        if not isinstance(mb, str) or not SHA_RE.fullmatch(mb): err(errors, "provenance_merge_base", "merge_base 40 hex degil")
        elif covered and not errors:
            cmpres = fetch_json("repos/%s/compare/%s...%s" % (repo, mb, reviewed_sha))
            cfs = cmpres.get("files") or []
            if len(cfs) >= 300: err(errors, "compare_files", "compare dosya listesi eksik olabilir")
            expected = []
            wf_block, reg_blocked = False, False
            def harness_yol(p):
                if not isinstance(p, str): return False
                if p.startswith(".github/workflows/"): return True
                return p.casefold() in ("scripts/ci_verify.sh", "scripts/ci_verify.ps1")
            for f in cfs:
                if isinstance(f, dict) and isinstance(f.get("filename"), str):
                    fn = f["filename"]
                    expected.append(fn)
                    prev = f.get("previous_filename")
                    if isinstance(prev, str) and prev != fn: expected.append(prev)
                    status = f.get("status")
                    if harness_yol(fn) or harness_yol(prev): wf_block = True
                    reg_hit = fn.casefold() == "scripts/ci_regression.txt" or (isinstance(prev, str) and prev.casefold() == "scripts/ci_regression.txt")
                    if reg_hit:
                        patch = f.get("patch")
                        if status in ("renamed", "removed") or not isinstance(patch, str): reg_blocked = True
                        else:
                            removed = [l for l in patch.splitlines() if l.startswith("-") and not l.startswith("---")]
                            if removed: reg_blocked = True
            if wf_block: err(errors, "harness_diff", "reviewed_sha'da workflow/ci_verify icerigi base'den farkli; Actions-kokenli kayit gecersiz (claude/deepseek/human yolu)")
            if reg_blocked: err(errors, "regression_diff", "regresyon listesi salt-ekleme degil ya da patch alani yok; Actions-kokenli kayit gecersiz")
            closing = [x.get("path") for x in cpol if isinstance(x, dict) and x.get("mode") == "kapanis_yolu" and isinstance(x.get("path"), str)]
            if sorted(set(expected)) != sorted(set(covered + closing)): err(errors, "part_coverage", "parca/kapanis yollari degisen tum yollari kapsamiyor")
        prn = inside.get("pr_number")
        if type(prn) is not int or prn <= 0: err(errors, "provenance_pr_number", "pozitif int degil")

        src = fetch_json("repos/%s/actions/runs/%d" % (repo, source_run_id))
        if src.get("event") != "pull_request": err(errors, "source_event", "kaynak run pull_request degil")
        if str(src.get("path", "")).split("@")[0] != VERIFY_WORKFLOW: err(errors, "source_path", "kaynak workflow verify degil")
        src_jobs = fetch_json("repos/%s/actions/runs/%d/jobs?per_page=100&filter=latest" % (repo, source_run_id))
        serr = verify_source_result_error(src, src_jobs)
        if serr: err(errors, "source_result", serr)
        if src.get("head_sha") != reviewed_sha: err(errors, "source_head_sha", "kaynak verify run.head_sha reviewed_sha degil")
        prs = src.get("pull_requests") or []
        nums = [x.get("number") for x in prs if isinstance(x, dict)]
        if nums:
            if nums != [prn]: err(errors, "source_pr_mismatch", "kaynak verify run baska PR numarasiyla bagli")
        else:
            pulls = fetch_json("repos/%s/commits/%s/pulls" % (repo, reviewed_sha))
            openxs = []
            for x in pulls:
                xh = x.get("head") or {}
                if isinstance(x, dict) and x.get("state") == "open" and (xh.get("repo") or {}).get("full_name") == repo: openxs.append(x)
            xh = (openxs[0].get("head") or {}) if len(openxs) == 1 else {}
            if len(openxs) != 1 or openxs[0].get("number") != prn or xh.get("ref") != head_branch:
                err(errors, "commit_pr_ambiguous", "commit'ten head_sha+dal+tek acik PR birebir bulunamadi")
        pr = fetch_json("repos/%s/pulls/%s" % (repo, prn))
        head, base = pr.get("head") or {}, pr.get("base") or {}
        if (head.get("repo") or {}).get("full_name") != repo: err(errors, "fork_pr", "fork PR provenance desteklenmiyor")
        if head.get("ref") != head_branch: err(errors, "current_head_branch", "guncel PR branch uyusmuyor")
        if base.get("ref") != inside.get("base_ref"): err(errors, "current_base_ref", "guncel PR base ref uyusmuyor")
    except (OSError, ValueError, TypeError, AttributeError, json.JSONDecodeError, zipfile.BadZipFile, subprocess.SubprocessError) as e:
        if not errors: err(errors, "api_or_schema", type(e).__name__)
    return errors


def self_test():
    failures = []
    repo, decision, sha, branch = "o/r", "D-999", "a" * 40, "d-999-x"
    base, newhead, newbase = "b" * 40, "c" * 40, "d" * 40
    report = ("# review\nincelenen: %s\nbuilder_model: bildirilmedi\nreviewer_model: deepseek-v4.1-flash-free\nYUKSEK: 0 ORTA: 0 DUSUK: 0\n## PARCA 1/1\n--- RUNNER_KANIT_DETERMINISTIK ---\ncmd1 -> exit 0\ncmd2 -> exit 0\ncmd3 -> exit 1\n" % sha).encode()
    inside = {"schema": 6, "decision": decision, "reviewed_sha": sha, "head_branch": branch, "base_sha": base, "base_ref": "master",
              "pr_number": 99, "run_id": 42, "run_attempt": 1, "source_run_id": 7, "artifact_name": decision + "-review-" + sha,
              "substantive_sha256": "e" * 64, "merge_base": base, "context_policy": [{"path":"x","mode":"diff_u20_import40_signature160","full_content":False,"truncated":False}], "parts":[{"index":1,"paths":["x"],"yuksek":0,"orta":0,"dusuk":0}],
              "gate_contract_sha256": "0" * 64, "cross_manifest_sha256": "0" * 64, "verifier_template_facts": [], "builder": "devin", "builder_model": "bildirilmedi", "reviewer_model": "deepseek-v4.1-flash-free", "kanit": [{"komut": "cmd1", "exit": 0}, {"komut": "cmd2", "exit": 0}, {"komut": "cmd3", "exit": 1}]}
    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf, "w") as z:
        z.writestr("review.md", report); z.writestr("provenance.json", json.dumps(inside))
    zdata = zbuf.getvalue(); digest = "sha256:" + hashlib.sha256(zdata).hexdigest()
    rec = {"report_sha256": hashlib.sha256(report).hexdigest(), "yuksek": 0, "orta": 0, "dusuk": 0,
           "builder": "devin", "builder_model": "bildirilmedi", "reviewer_model": "deepseek-v4.1-flash-free",
           "provenance": {"run_url": "https://github.com/o/r/actions/runs/42", "artifact_id": 11, "artifact_digest": digest, "source_run_id": 7}}
    run = {"event": "workflow_run", "path": REVIEW_WORKFLOW, "status": "completed", "conclusion": "success", "run_attempt": 1, "name": "review-" + sha + "-" + branch, "display_title": "review-" + sha + "-" + branch}
    src = {"event": "pull_request", "path": VERIFY_WORKFLOW, "status": "completed", "conclusion": "failure", "head_sha": sha, "pull_requests": []}
    def jobset(ubuntu="success", windows="success", gate="failure", omit=None, cancelled=False):
        rows = []
        for name, conc in (("ubuntu", ubuntu), ("windows", windows), ("gate", gate)):
            if name == omit: continue
            rows.append({"name": name, "status": "completed", "conclusion": "cancelled" if cancelled and name == "gate" else conc})
        return {"total_count": len(rows), "jobs": rows}
    src_jobs = jobset()
    art = {"id": 11, "workflow_run": {"id": 42}, "expired": False, "digest": digest, "size_in_bytes": len(zdata), "name": inside["artifact_name"]}
    prcur = {"state": "open", "number": 99, "head": {"sha": newhead, "ref": branch, "repo": {"full_name": repo}}, "base": {"sha": newbase, "ref": "master"}}
    def xrun(rid, attempt=1): return {"id": rid, "name": "review-" + sha + "-" + branch, "display_title": "review-" + sha + "-" + branch, "event": "workflow_run", "path": REVIEW_WORKFLOW, "status": "completed", "conclusion": "success", "run_attempt": attempt}
    def xjob(step): return {"jobs": [{"name": "review", "conclusion": "success", "steps": [{"name": "artifact kapanis kimliklerini logla", "conclusion": step}]}]}
    def pages101(match):
        def rp(page):
            rows = [dict(xrun(900 + i), name="other", display_title="other") for i in range(100)] if page == 1 else [match]
            return {"total_count": 101, "workflow_runs": rows}
        return rp
    def capruns(page): return {"total_count": 1001, "workflow_runs": [dict(xrun(2000 + page * 100 + i), name="other", display_title="other") for i in range(100)]}

    def fake(runx=run, artx=art, zdatax=zdata, srcx=src, prx=prcur, listingx=None, pullsx=None, failrun=False, trusted_ids=(42,), srcjobsx=src_jobs, cmpx=None,
             runsx=None, xjobsx=None, xartsx=None, ajobsx=None, calls=None, runsfail=None, repox=None):
        listingx = {"total_count": 1, "artifacts": [artx]} if listingx is None else listingx
        pullsx = [prcur] if pullsx is None else pullsx
        runsx = {"total_count": 0, "workflow_runs": []} if runsx is None else runsx
        def fj(path):
            if calls is not None: calls.append(path)
            if path == "repos/" + repo: return {"private": False} if repox is None else repox
            if "/actions/workflows/review.yml/runs?" in path:
                if runsfail is not None: raise runsfail
                m = re.search(r"[?&]page=(\d+)", path)
                return runsx(int(m.group(1)) if m else 1) if callable(runsx) else runsx
            m = re.search(r"/actions/runs/(\d+)/artifacts\?", path)
            if m: return (xartsx or {}).get(int(m.group(1)), {"total_count": 0, "artifacts": []})
            m = re.search(r"/actions/runs/(\d+)/attempts/(\d+)/jobs\?", path)
            if m: return (ajobsx or {}).get((int(m.group(1)), int(m.group(2))), {"jobs": []})
            m = re.search(r"/actions/runs/(\d+)/jobs\?", path)
            if m and xjobsx and int(m.group(1)) in xjobsx: return xjobsx[int(m.group(1))]
            if failrun and path.endswith("/42"): raise OSError("503")
            if path.endswith("/42"): return runx
            if path.endswith("/42/jobs?per_page=100"): return {"jobs": [{"name": "review", "conclusion": "success"}]}
            if path.endswith("/actions/artifacts/11"): return artx
            if "/actions/artifacts?per_page=100&name=" in path: return listingx
            if path.endswith("/7"): return srcx
            if path.endswith("/7/jobs?per_page=100&filter=latest"): return srcjobsx
            if "/actions/runs/" in path:
                try: rid = int(path.rsplit("/", 1)[1])
                except (ValueError, IndexError): rid = -1
                if rid in trusted_ids: return {"event": "workflow_run", "path": REVIEW_WORKFLOW, "status": "completed", "conclusion": "success", "run_attempt": 1}
                return {"event": "pull_request", "path": VERIFY_WORKFLOW, "status": "completed", "conclusion": "success"}
            if path.endswith("/commits/" + sha + "/pulls"): return pullsx
            if path.endswith("/pulls/99"): return prx
            if "/compare/" + base + "..." + sha in path: return cmpx if cmpx is not None else {"files":[{"filename":"x"}]}
            raise AssertionError(path)
        return fj, lambda path: zdatax

    api_counts = {}

    def check(name, mut=None, want=0, wantcode=None):
        r = json.loads(json.dumps(rec)); kw = {}
        def mutprov(fn):
            inn = json.loads(json.dumps(inside)); fn(inn)
            zb = io.BytesIO()
            with zipfile.ZipFile(zb, "w") as z: z.writestr("review.md", report); z.writestr("provenance.json", json.dumps(inn))
            zd = zb.getvalue(); dg = "sha256:" + hashlib.sha256(zd).hexdigest()
            kw["zdatax"] = zd; kw["artx"] = dict(art, digest=dg, size_in_bytes=len(zd)); kw["listingx"] = {"total_count": 1, "artifacts": [kw["artx"]]}
            r["provenance"]["artifact_digest"] = dg
        def mutrep(repbody):
            zb = io.BytesIO()
            with zipfile.ZipFile(zb, "w") as z: z.writestr("review.md", repbody); z.writestr("provenance.json", json.dumps(inside))
            zd = zb.getvalue(); dg = "sha256:" + hashlib.sha256(zd).hexdigest()
            kw["zdatax"] = zd; kw["artx"] = dict(art, digest=dg, size_in_bytes=len(zd)); kw["listingx"] = {"total_count": 1, "artifacts": [kw["artx"]]}
            r["provenance"]["artifact_digest"] = dg; r["report_sha256"] = hashlib.sha256(repbody).hexdigest(); kw["reportx"] = repbody
        if mut == "run_event": kw["runx"] = dict(run, event="workflow_dispatch")
        elif mut == "run_name": kw["runx"] = dict(run, name="review", display_title="review")
        elif mut == "artifact_run":
            kw["artx"] = dict(art, workflow_run={"id": 43}); kw["listingx"] = {"total_count": 1, "artifacts": [kw["artx"]]}; kw["trusted_ids"] = (42, 43)
        elif mut == "tamper_zip": kw["zdatax"] = zdata[:-1] + b"0"
        elif mut == "api503": kw["failrun"] = True
        elif mut == "source_sha": kw["srcx"] = dict(src, head_sha="0" * 40)
        elif mut == "later":
            old = dict(art, id=10, workflow_run={"id": 10})
            kw["listingx"] = {"total_count": 2, "artifacts": [old, art]}
        elif mut == "fake_after":
            fakeart = dict(art, id=12, workflow_run={"id": 12})
            kw["listingx"] = {"total_count": 2, "artifacts": [art, fakeart]}
        elif mut == "fake_solo":
            fakeart = dict(art, id=10, workflow_run={"id": 10})
            kw["listingx"] = {"total_count": 1, "artifacts": [fakeart]}
        elif mut == "trusted_before":
            old = dict(art, id=10, workflow_run={"id": 10})
            kw["listingx"] = {"total_count": 2, "artifacts": [old, art]}; kw["trusted_ids"] = (10, 42)
        elif mut == "verdict": r["yuksek"] = 1
        elif mut == "kanit": mutprov(lambda inn: inn.__setitem__("kanit", []))
        elif mut == "cpol": mutprov(lambda inn: inn.__setitem__("context_policy", [{"path": "x", "mode": "diff_u20_import40_signature160", "full_content": False, "truncated": True}]))
        elif mut in ("quote", "bold"):
            repbody = report + (b"ornek alinti: `YUKSEK: 9 ORTA: 9 DUSUK: 9` metin icinde\n" if mut == "quote" else b"")
            if mut == "bold": repbody = repbody.replace(b"YUKSEK: 0 ORTA: 0 DUSUK: 0", b"**YUKSEK: 0 ORTA: 0 DUSUK: 0**", 1)
            mutrep(repbody)
        elif mut == "model_record": r["reviewer_model"] = "actions/review-workflow"
        elif mut == "model_report": mutrep(report.replace(b"reviewer_model: deepseek-v4.1-flash-free", b"reviewer_model: actions/review-workflow", 1))
        elif mut == "verifier_bad": mutprov(lambda inn: inn.__setitem__("verifier_template_facts", [{"path": "scripts/office_verifier_d999.ps1", "byte_equal": False, "gate_compatible": False, "sha256": "f" * 64}]))
        elif mut == "verifier_custom": mutprov(lambda inn: inn.__setitem__("verifier_template_facts", [{"path": "scripts/office_verifier_d999.ps1", "byte_equal": False, "gate_compatible": True, "sha256": "f" * 64}]))
        elif mut == "source_gate_failure": kw["srcx"] = dict(src, conclusion="failure"); kw["srcjobsx"] = jobset(gate="failure")
        elif mut == "source_ubuntu_fail": kw["srcjobsx"] = jobset(ubuntu="failure")
        elif mut == "source_windows_missing": kw["srcjobsx"] = jobset(omit="windows")
        elif mut == "source_cancelled": kw["srcjobsx"] = jobset(cancelled=True)
        elif mut == "source_inprogress": kw["srcx"] = dict(src, status="in_progress", conclusion=None)
        elif mut == "source_pr_mismatch": kw["srcx"] = dict(src, pull_requests=[{"number": 55}])
        elif mut == "coverage": mutprov(lambda inn: inn["parts"][0].__setitem__("paths", ["y"]))
        elif mut == "partsum": mutprov(lambda inn: inn["parts"][0].__setitem__("yuksek", 1))
        elif mut == "ambiguous": kw["pullsx"] = [prcur, dict(prcur, number=100)]
        elif mut == "fork_pr": kw["prx"] = dict(prcur, head=dict(prcur["head"], repo={"full_name": "baska/r"}))
        elif mut == "paged": kw["listingx"] = {"total_count": 101, "artifacts": [art]}
        elif mut in ("run_missing", "run_skip", "run_has_artifact", "run_expired", "rerun_after_success", "rerun_after_failure"):
            kw["runsx"] = {"total_count": 1, "workflow_runs": [xrun(77, 2 if mut.startswith("rerun") else 1)]}; kw["xjobsx"] = {77: xjob("skipped" if mut == "run_skip" else "success")}
            kw["xartsx"] = {77: {"total_count": 1, "artifacts": [dict(art, expired=(mut == "run_expired"))]} if mut in ("run_has_artifact", "run_expired", "rerun_after_success", "rerun_after_failure") else {"total_count": 0, "artifacts": []}}
            kw["ajobsx"] = {(77, 1): {"jobs": [{"name": "review", "conclusion": "success" if mut == "rerun_after_success" else "failure"}]}}
        elif mut in ("page2_missing", "page2_clean"):
            kw["runsx"] = pages101(xrun(77)); kw["xjobsx"] = {77: xjob("success")}
            kw["xartsx"] = {77: {"total_count": 1, "artifacts": [art]} if mut == "page2_clean" else {"total_count": 0, "artifacts": []}}
        elif mut == "run_cap": kw["runsx"] = capruns
        elif mut == "api403": kw["runsfail"] = OSError("403")
        elif mut == "api429": kw["runsfail"] = OSError("429")
        elif mut == "apitimeout": kw["runsfail"] = subprocess.TimeoutExpired("gh api", 60)
        elif mut in ("attest_missing", "attest_wrong_workflow", "attest_wrong_ref", "attest_wrong_scope"): kw["attfail"] = "attestation yok/yanlis signer/scope"
        elif mut == "private_repo": kw["repox"] = {"private": True}; kw["attfail"] = "cagrilmamali"
        elif mut == "repo_unknown": kw["repox"] = {}
        elif mut == "run_repo": r["provenance"]["run_url"] = "https://github.com/baska/repo/actions/runs/42"
        elif mut == "prov_sha": mutprov(lambda inn: inn.__setitem__("reviewed_sha", "0" * 40))
        elif mut == "prov_branch": mutprov(lambda inn: inn.__setitem__("head_branch", "baska-dal"))
        elif mut == "prov_base": mutprov(lambda inn: inn.__setitem__("base_ref", "baska-base"))
        elif mut == "wf_diff":
            kw["cmpx"] = {"files": [{"filename": "x"}, {"filename": ".github/workflows/review.yml", "patch": "@@ -1 +1 @@\n-name: a\n+name: b"}]}
            mutprov(lambda inn: inn["parts"][0].__setitem__("paths", ["x", ".github/workflows/review.yml"]))
        elif mut == "reg_del":
            kw["cmpx"] = {"files": [{"filename": "x"}, {"filename": "scripts/ci_regression.txt", "patch": "@@ -1,2 +1,1 @@\n-modulA 5\n modulB 3"}]}
            mutprov(lambda inn: inn["parts"][0].__setitem__("paths", ["x", "scripts/ci_regression.txt"]))
        elif mut == "reg_add":
            kw["cmpx"] = {"files": [{"filename": "x"}, {"filename": "scripts/ci_regression.txt", "patch": "@@ -1,1 +1,2 @@\n modulA 5\n+modulB 3"}]}
            mutprov(lambda inn: inn["parts"][0].__setitem__("paths", ["x", "scripts/ci_regression.txt"]))
        elif mut == "reg_nopatch":
            kw["cmpx"] = {"files": [{"filename": "x"}, {"filename": "scripts/ci_regression.txt"}]}
            mutprov(lambda inn: inn["parts"][0].__setitem__("paths", ["x", "scripts/ci_regression.txt"]))
        elif mut == "wf_renamed_away":
            kw["cmpx"] = {"files": [{"filename": "x"}, {"filename": "masum.yml", "status": "renamed", "previous_filename": ".github/workflows/verify.yml", "patch": "@@ -1 +1 @@\n-a\n+b"}]}
            mutprov(lambda inn: inn["parts"][0].__setitem__("paths", ["x", "masum.yml", ".github/workflows/verify.yml"]))
        elif mut == "wf_renamed_into":
            kw["cmpx"] = {"files": [{"filename": "x"}, {"filename": ".github/workflows/verify.yml", "status": "renamed", "previous_filename": "masum.yml", "patch": "@@ -1 +1 @@\n-a\n+b"}]}
            mutprov(lambda inn: inn["parts"][0].__setitem__("paths", ["x", "masum.yml", ".github/workflows/verify.yml"]))
        elif mut == "wf_removed":
            kw["cmpx"] = {"files": [{"filename": "x"}, {"filename": "scripts/ci_verify.sh", "status": "removed", "patch": "@@ -1 +0,0 @@\n-exit 0"}]}
            mutprov(lambda inn: inn["parts"][0].__setitem__("paths", ["x", "scripts/ci_verify.sh"]))
        elif mut == "cv_case":
            kw["cmpx"] = {"files": [{"filename": "x"}, {"filename": "scripts/CI_Verify.sh", "status": "renamed", "previous_filename": "scripts/ci_verify.sh", "patch": "@@ -1 +1 @@\n-a\n+b"}]}
            mutprov(lambda inn: inn["parts"][0].__setitem__("paths", ["x", "scripts/CI_Verify.sh", "scripts/ci_verify.sh"]))
        elif mut == "reg_renamed":
            kw["cmpx"] = {"files": [{"filename": "x"}, {"filename": "scripts/reg_yeni.txt", "status": "renamed", "previous_filename": "scripts/ci_regression.txt", "patch": "@@ -1 +1 @@\n modulA 5"}]}
            mutprov(lambda inn: inn["parts"][0].__setitem__("paths", ["x", "scripts/reg_yeni.txt", "scripts/ci_regression.txt"]))
        elif mut == "reg_removed":
            kw["cmpx"] = {"files": [{"filename": "x"}, {"filename": "scripts/ci_regression.txt", "status": "removed", "patch": "@@ -1 +0,0 @@\n-modulA 5"}]}
            mutprov(lambda inn: inn["parts"][0].__setitem__("paths", ["x", "scripts/ci_regression.txt"]))
        repbodyx = kw.pop("reportx", report)
        attfail = kw.pop("attfail", None)
        calls = []; kw["calls"] = calls
        fj, fb = fake(**kw)
        attcalls = []
        def av(path, rr):
            attcalls.append(os.path.basename(path))
            return attfail
        rp = repbodyx + (b"x" if mut == "report" else b"")
        got = validate(r, rp, repo, decision, sha, branch, fj, fb, av)
        api_counts[name] = sum(1 for x in calls if "/actions/workflows/review.yml/runs?" in x)
        api_counts[name + "|att"] = sorted(attcalls)
        ok = bool(got) if want else not got
        if wantcode is not None: ok = ok and any(kod == wantcode for kod, _ in got)
        print(("[OK]   " if ok else "[FAIL] ") + name + (" -> " + repr(got[:2]) if got else ""))
        if not ok: failures.append(name)

    check("P1 inceleme sonrasi kapanis/master merge: current head/base degisti -> PASS")
    check("N1 workflow_dispatch run -> FAIL", "run_event", 1)
    check("N2 artifact baska run -> FAIL (hata kodu artifact_run)", "artifact_run", 1, "artifact_run")
    check("N3 zip digest degisti -> FAIL", "tamper_zip", 1)
    check("N4 committed rapor artifact baytlarindan farkli -> FAIL", "report", 1)
    check("N5 API 503 -> FAIL closed", "api503", 1)
    check("N6 kaynak run.head_sha reviewed_sha degil -> FAIL", "source_sha", 1)
    check("P4 guvenilmeyen ayni-ad artifact once -> yok sayilip PASS", "later")
    check("N8 artifact verdict ile review json farkli -> FAIL", "verdict", 1)
    check("N12 provenance kanit listesi eksik -> FAIL", "kanit", 1)
    check("N13 context_policy truncated=true -> FAIL", "cpol", 1)
    check("N9 commit'ten tek acik PR bulunamadi -> FAIL", "ambiguous", 1)
    check("N54 fork PR provenance -> FAIL (hata kodu fork_pr)", "fork_pr", 1, "fork_pr")
    check("P5 guvenilmeyen ayni-ad artifact sonra -> yok sayilip PASS", "fake_after")
    check("N7 guvenilmeyen ayni-ad artifact tek basina -> FAIL", "fake_solo", 1)
    check("N16 daha eski guvenilir artifact varken sonraki secilirse -> FAIL", "trusted_before", 1)
    check("N10 artifact ad sorgusu eksik sayfa -> FAIL", "paged", 1)
    check("N14 parca coverage degisen yollarla farkli -> FAIL", "coverage", 1)
    check("N15 parca verdict toplami tek verdict ile farkli -> FAIL", "partsum", 1)
    check("P2 metin icinde alintilanmis verdict yok sayilir -> PASS", "quote")
    check("P3 tek bold verdict satiri bicem olarak PASS", "bold")
    check("N17 verifier ci_gate olcutunu karsilamazsa -> FAIL", "verifier_bad", 1)
    check("P6 sablon-turevi olmayan ama ci_gate uyumlu verifier -> PASS", "verifier_custom")
    check("P7 gate=failure + ubuntu/windows success -> PASS", "source_gate_failure")
    check("N18 kaynak verify in_progress -> FAIL", "source_inprogress", 1)
    check("N20 ubuntu failure -> FAIL", "source_ubuntu_fail", 1)
    check("N21 windows job eksik -> FAIL", "source_windows_missing", 1)
    check("N22 job cancelled -> FAIL", "source_cancelled", 1)
    check("N19 kaynak verify baska PR ile bagli -> FAIL", "source_pr_mismatch", 1)
    check("N23 reviewer_model review json/provenance farkli -> FAIL", "model_record", 1)
    check("N24 reviewer_model rapor/provenance farkli -> FAIL", "model_report", 1)
    check("N25 workflow degisikligi iceren kayit -> FAIL (harness_diff)", "wf_diff", 1)
    check("N26 regresyondan satir silen kayit -> FAIL", "reg_del", 1)
    check("P8 regresyona salt-ekleme degisikligi -> PASS", "reg_add")
    check("N27 regresyon patch alani yoksa fail-closed -> FAIL", "reg_nopatch", 1)
    check("N28 workflow baska ada TASINIRSA (renamed-away) -> FAIL", "wf_renamed_away", 1)
    check("N29 baska ad workflow'a TASINIRSA (renamed-into) -> FAIL", "wf_renamed_into", 1)
    check("N30 ci_verify.sh removed -> FAIL", "wf_removed", 1)
    check("N31 ci_verify harf-farki rename -> FAIL", "cv_case", 1)
    check("N32 regresyon baska ada tasinirsa -> FAIL", "reg_renamed", 1)
    check("N33 regresyon removed -> FAIL", "reg_removed", 1)
    check("N34 basarili review run artifact'i silinmis -> FAIL", "run_missing", 1)
    check("P9 mesru skip/reuse run artifact uretmez -> PASS", "run_skip")
    check("P10 artifact-ureten run'in canli artifact'i var -> PASS", "run_has_artifact")
    check("N35 basarili review run artifact'i expired -> FAIL", "run_expired", 1)
    check("N36 basarili attempt sonrasi rerun artifact'i -> FAIL", "rerun_after_success", 1)
    check("P11 onceki attempt failure idi; rerun artifact'i -> PASS", "rerun_after_failure")
    check("N37 review run adi head SHA tasimiyor -> FAIL", "run_name", 1)
    check("N38 ikinci sayfadaki adayin artifact'i silinmis -> FAIL", "page2_missing", 1)
    check("P12 ikinci sayfadaki adayin artifact'i canli -> PASS", "page2_clean")
    check("N39 1001 success run ust sinirinda eksik tarama -> FAIL", "run_cap", 1)
    ok = api_counts.get("P12 ikinci sayfadaki adayin artifact'i canli -> PASS") == 2
    print(("[OK]   " if ok else "[FAIL] ") + "P13 sayfalama API cagri sayisi 2 (101 run, ikinci sayfa)")
    if not ok: failures.append("P13")
    check("N40 review-run listesi API 403 -> FAIL closed", "api403", 1)
    check("N41 review-run listesi API 429 -> FAIL closed", "api429", 1)
    check("N42 review-run listesi API zaman asimi -> FAIL closed", "apitimeout", 1)
    check("N43 public repo + attestation yok -> FAIL (sessiz dusus yok)", "attest_missing", 1)
    check("N44 attestation yanlis workflow ile imzali -> FAIL", "attest_wrong_workflow", 1)
    check("N45 attestation yanlis source ref ile imzali -> FAIL", "attest_wrong_ref", 1)
    check("N46 imzali ama yanlis kapsamli artifact -> FAIL", "attest_wrong_scope", 1)
    check("N53 private repo: esdeger 0 USD isolation yok; sessiz gevseme yerine FAIL", "private_repo", 1)
    check("N47 repo visibility okunamazsa fail-closed -> FAIL", "repo_unknown", 1)
    check("N48 run_url baska repository -> FAIL", "run_repo", 1)
    check("N49 provenance reviewed_sha yanlis -> FAIL", "prov_sha", 1)
    check("N50 provenance branch yanlis -> FAIL", "prov_branch", 1)
    check("N51 provenance base_ref yanlis -> FAIL", "prov_base", 1)
    ok = api_counts.get("P1 inceleme sonrasi kapanis/master merge: current head/base degisti -> PASS|att") == ["provenance.json", "review.md"]
    print(("[OK]   " if ok else "[FAIL] ") + "P15 public pozitifte iki dosya icin attestation dogrulandi")
    if not ok: failures.append("P15")
    cap = []
    def arun(cmd, **kw):
        cap.append(cmd)
        out = b"gh version 2.102.0\n" if cmd[:2] == ["gh", "--version"] else b"[{}]"
        return subprocess.CompletedProcess(cmd, 0, stdout=out, stderr=b"")
    ok = gh_attestation_verify("x.bin", "o/r", arun) is None
    vcmd = next((c for c in cap if c[:2] != ["gh", "--version"]), [])
    ok = ok and "--signer-workflow" in vcmd and "o/r/.github/workflows/review.yml" in vcmd and "refs/heads/master" in vcmd and "--deny-self-hosted-runners" in vcmd
    print(("[OK]   " if ok else "[FAIL] ") + "P16 enjekte verifier: repo+review.yml+refs/heads/master+digest politikasi")
    if not ok: failures.append("P16")
    bad = lambda cmd, **kw: subprocess.CompletedProcess(cmd, 1, stdout=b"", stderr=b"")
    ok = gh_attestation_verify("x.bin", "o/r", bad) is not None
    print(("[OK]   " if ok else "[FAIL] ") + "N52 enjekte verifier rc!=0 -> FAIL")
    if not ok: failures.append("N52")
    def oldgh(cmd, **kw):
        out = b"gh version 2.101.0\n" if cmd[:2] == ["gh", "--version"] else b"[{}]"
        return subprocess.CompletedProcess(cmd, 0, stdout=out, stderr=b"")
    ok = gh_attestation_verify("x.bin", "o/r", oldgh) is not None
    print(("[OK]   " if ok else "[FAIL] ") + "N55 gh cli <2.102.0 -> FAIL (signer/ref CVE)")
    if not ok: failures.append("N55")
    wfpath = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".github", "workflows", "review.yml")
    vfpath = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".github", "workflows", "verify.yml")
    wfy = open(wfpath, encoding="utf-8").read() if os.path.exists(wfpath) else ""
    vfy = open(vfpath, encoding="utf-8").read() if os.path.exists(vfpath) else ""
    gm = re.search(r"(?ms)^  gate:\n(.*?)(?=^  [A-Za-z_])", vfy)
    gatejob = gm.group(1) if gm else ""
    for label, cond in (("P17 review job environment: review ve deployment secret ayrimi icin hazir", "environment: review" in wfy),
                        ("P18 attestation action tam SHA pinli ve iki dosya icin var", wfy.count("actions/attest@1e69f48acb82d1966a394da916b4c1698aa569d6") == 2),
                        ("P19 attestation izinleri job duzeyinde asgari bicimde var", "id-token: write" in wfy and "attestations: write" in wfy),
                        ("P20 workflow genel permissions bos; yetki job duzeyinde", "permissions: {}" in wfy),
                        ("P21 gate job attestation okuma izni contents/actions/attestations read ile sinirli", all(x in gatejob for x in ("attestations: read", "contents: read", "actions: read")))):
        print(("[OK]   " if cond else "[FAIL] ") + label)
        if not cond: failures.append(label.split()[0])
    total = 74
    print("SELFTEST %s (%d/%d)" % ("PASS" if not failures else "FAIL", total - len(failures), total))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(self_test() if "--self-test" in sys.argv else 2)
