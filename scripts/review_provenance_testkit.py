#!/usr/bin/env python3
"""ci_gate self-test icin sahte GitHub API uzerinden gercek review_provenance.validate cagrisi."""
import hashlib, io, json, zipfile
import review_provenance as vp
REPO = "o/r"
STORE = {}
def build_artifact(record, report, decision_num, reviewed_sha, branch, harness_path="scripts/ci_verify.sh", harness_reason="test harness yolu"):
    decision = "D-%03d" % int(decision_num); base = mb = "b" * 40
    inside = {"schema": 6, "decision": decision, "reviewed_sha": reviewed_sha, "head_branch": branch, "base_sha": base, "base_ref": "master",
              "pr_number": 99, "run_id": 42, "run_attempt": 1, "source_run_id": 7, "artifact_name": decision + "-review-" + reviewed_sha,
              "substantive_sha256": "e" * 64, "merge_base": mb, "context_policy": [{"path": "tools/office_control.py", "mode": "diff_u20_import40_signature160", "full_content": False, "truncated": False}] + ([{"path": harness_path, "mode": "diff_u20_import40_signature160", "full_content": False, "truncated": False}] if harness_path else []),
              "parts": [{"index": 1, "paths": ["tools/office_control.py"] + ([harness_path] if harness_path else []), "yuksek": int(record.get("yuksek") or 0), "orta": int(record.get("orta") or 0), "dusuk": int(record.get("dusuk") or 0)}],
              "gate_contract_sha256": "0" * 64, "cross_manifest_sha256": "0" * 64, "verifier_template_facts": [], "builder": record.get("builder"),
              "builder_model": record.get("builder_model"), "reviewer_model": record.get("reviewer_model"), "kanit": record.get("kanit"), "harness": bool(harness_reason), "harness_reason": harness_reason}
    zb = io.BytesIO()
    with zipfile.ZipFile(zb, "w") as z:
        z.writestr("review.md", report); z.writestr("provenance.json", json.dumps(inside))
    zdata = zb.getvalue(); return zdata, "sha256:" + hashlib.sha256(zdata).hexdigest(), inside
def artifact_provenance(record, report, decision_num, reviewed_sha, branch, harness_reason="test harness yolu"):
    zdata, digest, inside = build_artifact(record, report, decision_num, reviewed_sha, branch, harness_path="scripts/ci_verify.sh" if harness_reason else "", harness_reason=harness_reason)
    STORE[digest] = zdata
    return {"run_url": "https://github.com/o/r/actions/runs/42", "artifact_id": 11, "artifact_digest": digest, "source_run_id": 7}


def harness_validate_errors(record, report, decision_num, reviewed_sha, branch, harness_path="scripts/ci_verify.sh"):
    """Gercek validate() cagrisi; yalniz test fixture'i. Donen hata listesi production validatorindan gelir."""
    decision = "D-%03d" % int(decision_num)
    digest = ((record.get("provenance") or {}).get("artifact_digest") or "")
    zdata = STORE.get(digest)
    if zdata is None: zdata, _dg, inside = build_artifact(record, report, decision_num, reviewed_sha, branch, harness_path)
    else: inside = json.loads(zipfile.ZipFile(io.BytesIO(zdata)).read("provenance.json").decode("utf-8"))
    art = {"id": 11, "workflow_run": {"id": 42}, "expired": False, "digest": digest, "size_in_bytes": len(zdata), "name": inside["artifact_name"]}
    run = {"event": "workflow_run", "path": vp.REVIEW_WORKFLOW, "status": "completed", "conclusion": "success", "run_attempt": 1,
           "name": "review-" + reviewed_sha + "-" + branch, "display_title": "review-" + reviewed_sha + "-" + branch}
    src = {"event": "pull_request", "path": vp.VERIFY_WORKFLOW, "status": "completed", "conclusion": "failure", "head_sha": reviewed_sha, "pull_requests": [{"number": 99}]}
    jobs = {"total_count": 3, "jobs": [{"name": n, "status": "completed", "conclusion": c} for n, c in (("ubuntu", "success"), ("windows", "success"), ("gate", "failure"))]}
    pr = {"state": "open", "number": 99, "created_at": "2026-01-02T03:04:05Z", "head": {"sha": "c" * 40, "ref": branch, "repo": {"full_name": REPO}}, "base": {"sha": "d" * 40, "ref": "master"}}

    def fj(path):
        if path == "repos/" + REPO: return {"private": False}
        if path.endswith("/actions/runs/42"): return run
        if path.endswith("/actions/runs/42/jobs?per_page=100"): return {"jobs": [{"name": "review", "conclusion": "success"}]}
        if path.endswith("/actions/artifacts/11"): return art
        if "/actions/artifacts?per_page=100&name=" in path: return {"total_count": 1, "artifacts": [art]}
        if path.endswith("/actions/runs/7"): return src
        if path.endswith("/actions/runs/7/jobs?per_page=100&filter=latest"): return jobs
        if path.endswith("/pulls/99"): return pr
        if "/actions/workflows/review.yml/runs?" in path: return {"total_count": 0, "workflow_runs": []}
        if "/compare/" + inside["merge_base"] + "..." + reviewed_sha in path:
            return {"files": [{"filename": "tools/office_control.py"}] + ([{"filename": harness_path, "patch": "@@ -1 +1,2 @@\n x\n+bir satir"}] if inside.get("harness") else [])}
        raise AssertionError(path)

    def fb(path):
        assert path.endswith("/actions/artifacts/11/zip")
        return zdata
    return vp.validate(record, report, REPO, decision, reviewed_sha, branch, fj, fb, lambda path, repo: None)
