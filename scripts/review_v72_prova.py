#!/usr/bin/env python3
"""D-281 v7.2 tam dongu provasi: runner.main -> artifact -> closing -> validate (ci_gate'in cagirdigi zincir).
Saglayici: yerel sahte SSE sunucu (birincil + yedek). GitHub API: sahte. Gercek ag/paket/secret yok."""
import hashlib, io, json, os, shutil, subprocess, sys, tempfile, threading, zipfile
from http.server import BaseHTTPRequestHandler, HTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import review_runner as rr
import review_provenance as rp
import review_closing as rc

def sse_text(t):
    return ('data: {"choices":[{"delta":{"content":%s}}]}\n\ndata: {"choices":[{"delta":{},"finish_reason":"stop"}]}\n\ndata: [DONE]\n\n' % json.dumps(t)).encode()

def gg(cwd, *a, ok=True):
    p = subprocess.run(["git", "-C", cwd, "-c", "user.name=t", "-c", "user.email=t@x.invalid"] + list(a), capture_output=True)
    if ok and p.returncode != 0: raise RuntimeError("git %s rc=%d %s" % (a[0], p.returncode, p.stderr.decode()[:200]))
    return p.stdout.decode().strip()

def main():
    tmp = tempfile.mkdtemp(prefix="v72prova_")
    log = []
    def step(ad, ok, detay=""):
        log.append((ad, ok, detay))
        print("[%s] %s%s" % ("OK" if ok else "FAIL", ad, (" — " + detay) if detay and not ok else ""))
    try:
        # --- fixture repo: master base + PR dali ---
        repo_dir, bare = os.path.join(tmp, "repo"), os.path.join(tmp, "origin.git")
        os.makedirs(repo_dir)
        gg(repo_dir, "init", "-q"); gg(repo_dir, "symbolic-ref", "HEAD", "refs/heads/master")
        for hedef, kaynak in (("scripts/ci_gate.py", "scripts/ci_gate.py"),
                              ("scripts/ci_protected_paths.txt", "scripts/ci_protected_paths.txt"),
                              ("superagent/00_charter/REVIEW_BRIEF_TEMPLATE.md", "superagent/00_charter/REVIEW_BRIEF_TEMPLATE.md")):
            os.makedirs(os.path.dirname(os.path.join(repo_dir, hedef)), exist_ok=True)
            shutil.copy(os.path.join(ROOT, kaynak), os.path.join(repo_dir, hedef))
        os.makedirs(os.path.join(repo_dir, "tools"), exist_ok=True)
        open(os.path.join(repo_dir, "tools/office_control.py"), "w").write("# kontrol v1\nX = 1\n")
        os.makedirs(os.path.join(repo_dir, "superagent/00_charter"), exist_ok=True)
        open(os.path.join(repo_dir, "superagent/00_charter/DECISION_LOG.md"), "w").write("# kararlar\n")
        gg(repo_dir, "add", "-A"); gg(repo_dir, "commit", "-q", "-m", "base")
        gg(repo_dir, "init", "-q", "--bare", bare)
        gg(repo_dir, "remote", "add", "origin", bare)
        gg(repo_dir, "push", "-q", "origin", "master:master")
        bsha = gg(repo_dir, "rev-parse", "HEAD")
        # PR dali: korunan yol degisikligi + builder kimligi
        gg(repo_dir, "checkout", "-q", "-b", "d-999-prova")
        open(os.path.join(repo_dir, "tools/office_control.py"), "w").write("# kontrol v2\nX = 2\n")
        os.makedirs(os.path.join(repo_dir, "superagent/04_docs_memory_context/qa_reports"), exist_ok=True)
        open(os.path.join(repo_dir, "superagent/04_docs_memory_context/qa_reports/D-999.json"), "w").write(json.dumps({"decision": "D-999", "builder": "devin", "builder_model": "devin/prova"}) + "\n")
        gg(repo_dir, "add", "-A"); gg(repo_dir, "commit", "-q", "-m", "pr degisikligi")
        sha = gg(repo_dir, "rev-parse", "HEAD")
        gg(repo_dir, "push", "-q", "origin", "HEAD:refs/pull/99/head")
        gg(repo_dir, "checkout", "-q", "master")
        # --- sahte reviewer SSE sunucusu (birincil 503, yedek saglam) ---
        hits = {"a": 0, "b": 0}
        class H(BaseHTTPRequestHandler):
            def log_message(self, *x): pass
            def do_POST(self):
                n = int(self.headers.get("Content-Length", "0")); self.rfile.read(n)
                if self.server.server_port == srvA.server_port:
                    hits["a"] += 1; self.send_response(503); self.end_headers(); return
                hits["b"] += 1
                self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers()
                self.wfile.write(sse_text("parca incelemesi: bulgu yok\nYUKSEK: 0 ORTA: 0 DUSUK: 0\n"))
        srvA = HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srvA.serve_forever, daemon=True).start()
        srvB = HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srvB.serve_forever, daemon=True).start()
        rootA, rootB = "http://127.0.0.1:%d" % srvA.server_port, "http://127.0.0.1:%d" % srvB.server_port
        # --- sahte GitHub API ---
        repo = "o/r"
        prpayload = {"state": "open", "number": 99, "head": {"sha": sha, "ref": "d-999-prova", "repo": {"full_name": repo}}, "base": {"sha": bsha, "ref": "master", "repo": {"full_name": repo}}}
        def fake_api(token, path, **kw):
            if path.endswith("/actions/runs/7"): return {"event": "pull_request", "path": ".github/workflows/verify.yml", "status": "completed", "conclusion": "failure", "head_sha": sha}
            if "/actions/runs/7/jobs" in path: return {"total_count": 3, "jobs": [{"name": "ubuntu", "status": "completed", "conclusion": "success"}, {"name": "windows", "status": "completed", "conclusion": "success"}, {"name": "gate", "status": "completed", "conclusion": "failure"}]}
            if path.endswith("/pulls/99"): return prpayload
            if "/actions/artifacts?" in path: return {"total_count": 0, "artifacts": []}
            raise AssertionError("beklenmeyen api: " + path)
        rr.globals = None
        old_api = rr.api_json if hasattr(rr, "api_json") else None
        # --- env + main ---
        evfile = os.path.join(tmp, "event.json")
        json.dump({"workflow_run": {"id": 7, "event": "pull_request", "head_sha": sha, "head_branch": "d-999-prova", "pull_requests": [{"number": 99, "head": {"sha": sha}}]}}, open(evfile, "w"))
        outfile = os.path.join(tmp, "out.txt")
        env = dict(os.environ)
        env.update({"GITHUB_EVENT_PATH": evfile, "GITHUB_REPOSITORY": repo, "GH_TOKEN": "t", "REVIEWER_API_KEY": "k1",
                    "REVIEWER_API_URL": rootA + "/v1/chat/completions", "REVIEWER_MODEL": "model-a",
                    "REVIEWER_FALLBACK_API_URL": rootB + "/v1/chat/completions", "REVIEWER_FALLBACK_API_KEY": "k2", "REVIEWER_FALLBACK_MODEL": "model-b",
                    "GITHUB_OUTPUT": outfile, "GITHUB_RUN_ID": "42", "GITHUB_RUN_ATTEMPT": "1"})
        oldcwd = os.getcwd()
        rc_main = -1
        # api_json patch: review_runner modul duzeyinde
        import types
        if hasattr(rr, "api_json"):
            rr.api_json = fake_api
        # validate_api_url 127.0.0.1 reddedebilir: ALLOWED_HOSTS'i gecici genisletme yerine test_http yolu: allowed != ALLOWED_HOSTS kontrolu
        # runner icinde call_reviewer allowed_hosts=ALLOWED_HOSTS kullanir; bu yuzden gecici olarak 127.0.0.1 ekliyoruz
        old_hosts = set(rr.ALLOWED_HOSTS)
        rr.ALLOWED_HOSTS = set(rr.ALLOWED_HOSTS) | {"127.0.0.1"}
        old_vau = rr.validate_api_url
        rr.validate_api_url = lambda url, allowed=None: None  # prova: yerel http sunucu; host kontrolu self-testte olculuyor
        try:
            os.chdir(repo_dir)
            oldenv = os.environ
            os.environ.clear(); os.environ.update(env)
            try:
                rc_main = rr.main()
            finally:
                os.environ.clear(); os.environ.update(oldenv)
        finally:
            os.chdir(oldcwd)
            rr.ALLOWED_HOSTS = old_hosts
            rr.validate_api_url = old_vau
            if old_api is not None: rr.api_json = old_api
        step("1 runner.main tam dongu rc=0", rc_main == 0, "rc=%s" % rc_main)
        adir = os.path.join(repo_dir, "review-artifact")
        ok = os.path.exists(os.path.join(adir, "review.md")) and os.path.exists(os.path.join(adir, "provenance.json"))
        step("2 artifact dosyalari yazildi", ok)
        if not ok:
            print("PROVA FAIL (artifact yok)"); return 1
        prov = json.load(open(os.path.join(adir, "provenance.json")))
        report = open(os.path.join(adir, "review.md"), "rb").read()
        step("3 yedek saglayici kullanildi (birincil 503)", hits["a"] >= 1 and hits["b"] >= 1 and prov.get("reviewer_model") == "model-b",
             "hits=%s model=%s" % (hits, prov.get("reviewer_model")))
        # --- artifact zip simulasyonu + closing ---
        zb = io.BytesIO()
        with zipfile.ZipFile(zb, "w") as z:
            z.writestr("review.md", report); z.writestr("provenance.json", json.dumps(prov))
        zdata = zb.getvalue(); digest = "sha256:" + hashlib.sha256(zdata).hexdigest()
        try:
            record = rc.build_record(prov, report, repo, 11, digest)
            step("4 closing build_record gecerli", True)
        except Exception as x:
            step("4 closing build_record gecerli", False, str(x)[:120]); print("PROVA FAIL"); return 1
        # --- validate: ci_gate'in cagirdigi zincir (sahte API) ---
        art = {"id": 11, "workflow_run": {"id": int(prov["run_id"])}, "expired": False, "digest": digest, "size_in_bytes": len(zdata), "name": prov["artifact_name"]}
        def vapi(path):
            if path.endswith("/actions/runs/%d" % prov["run_id"]): return {"event": "workflow_run", "path": ".github/workflows/review.yml", "status": "completed", "conclusion": "success", "run_attempt": 1}
            if "/jobs?per_page=100" in path and "runs/%d" % prov["run_id"] in path: return {"jobs": [{"name": "review", "conclusion": "success"}]}
            if path.endswith("/actions/artifacts/11"): return art
            if "/actions/artifacts?" in path: return {"total_count": 1, "artifacts": [art]}
            if path.endswith("/actions/runs/7"): return {"event": "pull_request", "path": ".github/workflows/verify.yml", "status": "completed", "conclusion": "failure", "head_sha": sha, "pull_requests": [{"number": 99}]}
            if "/actions/runs/7/jobs" in path: return {"total_count": 3, "jobs": [{"name": "ubuntu", "status": "completed", "conclusion": "success"}, {"name": "windows", "status": "completed", "conclusion": "success"}, {"name": "gate", "status": "completed", "conclusion": "failure"}]}
            if "/compare/" in path: return {"files": [{"filename": "tools/office_control.py"}, {"filename": "superagent/04_docs_memory_context/qa_reports/D-999.json"}]}
            if path.endswith("/pulls/99"): return prpayload
            if "/commits/" in path and path.endswith("/pulls"): return [prpayload]
            raise AssertionError("beklenmeyen vapi: " + path)
        errs = rp.validate(record, report, repo, "D-999", sha, "d-999-prova", fetch_json=lambda *a, **k: vapi(a[0] if a else k.get("path")), fetch_bytes=lambda *a, **k: zdata)
        step("5 validate (ci_gate zinciri) hatasiz", errs == [], str(errs)[:160])
        # --- harness negatif prova: workflow degistiren PR runner'i API oncesi durdurur ---
        gg(repo_dir, "checkout", "-q", "-b", "d-998-wf")
        os.makedirs(os.path.join(repo_dir, ".github/workflows"), exist_ok=True)
        open(os.path.join(repo_dir, ".github/workflows/verify.yml"), "w").write("name: degisti\n")
        gg(repo_dir, "add", "-A"); gg(repo_dir, "commit", "-q", "-m", "workflow degisikligi")
        filesx = rr.changed_files(repo_dir, bsha, gg(repo_dir, "rev-parse", "HEAD"))
        herr = rr.harness_error(repo_dir, bsha, gg(repo_dir, "rev-parse", "HEAD"), filesx)
        step("6 workflow-degistiren PR harness_error ile API oncesi durur", herr is not None)
        srvA.shutdown(); srvB.shutdown()
        kacak = [x for x in log if not x[1]]
        print("PROVA %s (%d/%d)" % ("PASS" if not kacak else "FAIL", len(log) - len(kacak), len(log)))
        return 1 if kacak else 0
    except Exception as x:
        import traceback; traceback.print_exc()
        print("PROVA FAIL (fixture hatasi): " + str(x)[:200])
        return 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

if __name__ == "__main__":
    sys.exit(main())
