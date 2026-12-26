#!/usr/bin/env python3
"""D-282 harness bootstrap: operatorun GitHub PR onayini reviews API'den dogrular (stdlib-only, fail-closed)."""
import datetime, json, os, re, subprocess, sys

REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
LOGIN_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$")
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
ISO_Z_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
RAPOR_RE = re.compile(r"^RAPOR: ([0-9a-f]{16})$", re.M)

def _err(kod, detay):
    return [(kod, detay)]

def iso_z(value):
    if not isinstance(value, str) or not ISO_Z_RE.fullmatch(value): return None
    try: return int(datetime.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc).timestamp())
    except ValueError: return None

def same_login(a, b):
    return isinstance(a, str) and isinstance(b, str) and a.casefold() == b.casefold()

def _event(env):
    p = env.get("GITHUB_EVENT_PATH", "")
    if not p: return None, None, "event_yok"
    try: data = json.loads(open(p, encoding="utf-8").read())
    except (OSError, ValueError): return None, None, "event_okunamadi"
    pr = data.get("pull_request") if isinstance(data, dict) else None
    if not isinstance(pr, dict): return None, None, "pull_request_yok"
    num, user = pr.get("number"), (pr.get("user") or {}).get("login") if isinstance(pr.get("user"), dict) else None
    if not isinstance(num, int) or isinstance(num, bool) or num <= 0: return None, None, "pr_numara_yok"
    if not isinstance(user, str) or not user or len(user) > 80: return None, None, "pr_yazar_yok"
    return num, user, ""

def gh_reviews(repo, prnum):
    """Reviews API ilk 100 kayit; tam 100 ise ust sinir belirsizdir ve cagiran fail-closed olur."""
    p = subprocess.run(["gh", "api", "repos/%s/pulls/%d/reviews?per_page=100" % (repo, prnum)],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    if p.returncode != 0: return None
    try: return json.loads(p.stdout.decode("utf-8", "replace"))
    except ValueError: return None

def report_code_error(body, expected):
    """Onay govdesindeki RAPOR kodunu artifact-rapor hash ilk 16 hex ile esler."""
    if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected): return "rapor_hash_bekleniyor"
    rows = RAPOR_RE.findall(body.replace("\r\n", "\n")) if isinstance(body, str) else []
    if not rows: return "rapor_hash_yok"
    if len(set(rows)) != 1: return "rapor_hash_coklu"
    if rows[0] != expected[:16]: return "rapor_hash_yanlis"
    return None

def errors(operator, head_sha, env=None, fetch=None, expected_report_sha256=None):
    """Operator onayi hatalari; bos liste = harness-diff icin dar bootstrap onayi gecerli."""
    env = os.environ if env is None else env
    if not isinstance(operator, str) or not LOGIN_RE.fullmatch(operator): return _err("operator_yok", "TRUST registry bootstrap_operator eksik/gecersiz")
    if not isinstance(head_sha, str) or not SHA_RE.fullmatch(head_sha): return _err("head_sha", "guncel head SHA gecersiz")
    repo = env.get("GITHUB_REPOSITORY", "")
    if not REPO_RE.fullmatch(repo): return _err("repo_yok", "GITHUB_REPOSITORY")
    prnum, yazar, ehata = _event(env)
    if ehata: return _err(ehata, "GITHUB_EVENT_PATH pull_request payload")
    if same_login(yazar, operator): return _err("operator_pr_yazari", "operator kendi PR'ini onaylayamaz; bootstrap yok")
    rows = (fetch or gh_reviews)(repo, prnum)
    if not isinstance(rows, list): return _err("reviews_api", "reviews API okunamadi ya da JSON liste degil")
    if len(rows) >= 100: return _err("reviews_scan_cap", "100 veya daha fazla review; sonraki dismissal gizlenebilir, fail-closed")
    kayitlar = []
    for x in rows:
        if not isinstance(x, dict): return _err("review_schema", "review kaydi nesne degil")
        u = x.get("user") if isinstance(x.get("user"), dict) else {}
        if not same_login(u.get("login"), operator): continue
        if u.get("type") != "User": return _err("operator_user_type", "operator review kullanicisi User degil")
        state = x.get("state")
        if state in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED"):
            rid, ts = x.get("id"), iso_z(x.get("submitted_at"))
            if not isinstance(rid, int) or isinstance(rid, bool): return _err("review_id", "operator review id int degil")
            if ts is None: return _err("review_submitted_at", "operator review submitted_at ISO8601/Z degil")
            kayitlar.append((ts, rid, state, x.get("commit_id"), x.get("author_association"), x.get("body")))
    if not kayitlar: return _err("operator_onay_yok", "operator review kaydi yok")
    kayitlar.sort(key=lambda z: (z[0], z[1]))
    son = kayitlar[-1][2:]
    if son[0] != "APPROVED": return _err("operator_onay_durumu", "son operator karari APPROVED degil: %s" % son[0])
    if son[1] != head_sha: return _err("operator_onay_eski", "approval commit_id guncel head degil")
    if son[2] != "OWNER": return _err("operator_owner_degil", "operator author_association OWNER degil")
    rh = report_code_error(son[3], expected_report_sha256)
    if rh: return _err(rh, "operator onay govdesindeki RAPOR kodu artifact rapor hash ilk16 ile esit degil")
    return []

def _selftest():
    head, op = "a" * 40, "rubicanjr"
    baseenv = {"GITHUB_REPOSITORY": "rubicanjr/AGENT-OS", "GITHUB_EVENT_PATH": ""}
    rexphash = "f" * 64
    def review(login=op, typ="User", state="APPROVED", commit=head, assoc="OWNER", rid=None, submitted=None, body=None):
        review.n = getattr(review, "n", 0) + 1; n = rid if rid is not None else review.n
        return {"id": n, "submitted_at": submitted if submitted is not None else "2024-01-01T00:%02d:00Z" % review.n,
                "user": {"login": login, "type": typ}, "state": state, "commit_id": commit, "author_association": assoc,
                "body": "ok\nRAPOR: " + rexphash[:16] + "\n" if body is None else body}
    goodrows = [review()]
    def run(rows, env=None, mutop=op, muthead=head):
        ev = dict(baseenv); ev.update(env or {})
        if ev.get("GITHUB_EVENT_PATH") == "":
            import tempfile
            fd, ep = tempfile.mkstemp(); os.close(fd)
            with open(ep, "w", encoding="utf-8") as f: json.dump({"pull_request": {"number": 7, "user": {"login": "devin-ai-integration[bot]"}}}, f)
            ev["GITHUB_EVENT_PATH"] = ep
        try: return errors(mutop, muthead, env=ev, fetch=lambda r, n: rows, expected_report_sha256=rexphash)
        finally:
            if ev.get("GITHUB_EVENT_PATH", "").startswith("/tmp/"): os.unlink(ev["GITHUB_EVENT_PATH"])
    ok = 0
    def t(ad, cond):
        nonlocal ok
        ok += bool(cond); print(("[OK]   " if cond else "[FAIL] ") + ad)
    kod = lambda rows, **kw: (run(rows, **kw) or [("PASS", "")])[0][0]
    t("B01 gecerli OWNER + APPROVED + current head -> PASS", run(goodrows) == [])
    t("B02 API hatasi -> FAIL", kod(None) == "reviews_api")
    t("B03 JSON nesne/liste degil -> FAIL", kod({}) == "reviews_api")
    t("B04 100 review ust siniri -> FAIL", kod([{"x": 1}] * 100) == "reviews_scan_cap")
    t("B05 operator review yok -> FAIL", kod([review(login="baska")]) == "operator_onay_yok")
    t("B06 bot tipi operator review -> FAIL", kod([review(typ="Bot")]) == "operator_user_type")
    t("B07 CHANGES_REQUESTED -> FAIL", kod([review(state="CHANGES_REQUESTED")]) == "operator_onay_durumu")
    t("B08 eski commit_id -> FAIL", kod([review(commit="b" * 40)]) == "operator_onay_eski")
    t("B09 sonradan CHANGES_REQUESTED eski approval'i gecersiz kilar -> FAIL", kod([review(), review(state="CHANGES_REQUESTED")]) == "operator_onay_durumu")
    t("B10 change request sonrasi current-head reapproval -> PASS", run([review(state="CHANGES_REQUESTED"), review()]) == [])
    t("B11 DISMISSED -> FAIL", kod([review(state="DISMISSED")]) == "operator_onay_durumu")
    t("B12 COLLABORATOR OWNER degil -> FAIL", kod([review(assoc="COLLABORATOR")]) == "operator_owner_degil")
    t("B13 operator login registry'de yok/gecersiz -> FAIL", errors("", head, env=baseenv, expected_report_sha256=rexphash)[0][0] == "operator_yok")
    t("B14 event payload yok -> FAIL", errors(op, head, env=baseenv, fetch=lambda r, n: goodrows, expected_report_sha256=rexphash)[0][0] == "event_yok")
    ev = dict(baseenv)
    import tempfile
    fd, ep = tempfile.mkstemp(); os.close(fd)
    with open(ep, "w", encoding="utf-8") as f: json.dump({"pull_request": {"number": 7, "user": {"login": op}}}, f)
    ev["GITHUB_EVENT_PATH"] = ep
    t("B15 operator PR yazari ise bootstrap yok -> FAIL", errors(op, head, env=ev, fetch=lambda r, n: goodrows, expected_report_sha256=rexphash)[0][0] == "operator_pr_yazari")
    os.unlink(ep)
    t("B16 login esitligi harf duyarsiz -> PASS", run([review(login="RubiCanJr")], mutop="rubicanjr") == [])
    fd, ep2 = tempfile.mkstemp(); os.close(fd)
    with open(ep2, "w", encoding="utf-8") as f: json.dump({"pull_request": {"number": 7, "user": {"login": "RubiCanJr"}}}, f)
    ev["GITHUB_EVENT_PATH"] = ep2
    t("B17 PR yazari harf farkiyla operator ise bootstrap yok -> FAIL", errors(op, head, env=ev, fetch=lambda r, n: goodrows, expected_report_sha256=rexphash)[0][0] == "operator_pr_yazari")
    os.unlink(ep2)
    oldok = review(rid=1, submitted="2024-01-01T00:01:00Z")
    newcr = review(state="CHANGES_REQUESTED", rid=2, submitted="2024-01-01T00:02:00Z")
    t("B18 API ters sirali olsa bile yeni CHANGES_REQUESTED kazanir -> FAIL", kod([newcr, oldok]) == "operator_onay_durumu")
    oldcr = review(state="CHANGES_REQUESTED", rid=3, submitted="2024-01-01T00:03:00Z")
    newok = review(rid=4, submitted="2024-01-01T00:04:00Z")
    t("B19 karisik sirada yeni APPROVED kazanir -> PASS", run([newok, oldcr]) == [])
    t("B20 submitted_at ISO8601/Z degil -> FAIL", kod([review(submitted="2024-01-01 00:05:00")]) == "review_submitted_at")
    t("B21 review id int degil -> FAIL", kod([review(rid="5")]) == "review_id")
    t("B22 RAPOR satiri yok -> FAIL", kod([review(body="onay")]) == "rapor_hash_yok")
    t("B23 RAPOR kodu yanlis/eski rapor -> FAIL", kod([review(body="RAPOR: " + "0" * 16)]) == "rapor_hash_yanlis")
    t("B24 birden cok farkli RAPOR kodu -> FAIL", kod([review(body="RAPOR: " + rexphash[:16] + "\nRAPOR: " + "0" * 16)]) == "rapor_hash_coklu")
    t("B25 ayni RAPOR kodu tekrarli -> PASS", run([review(body="RAPOR: " + rexphash[:16] + "\nRAPOR: " + rexphash[:16])]) == [])
    t("B26 buyuk hex RAPOR satiri exact-match degil -> FAIL", kod([review(body="RAPOR: " + rexphash[:16].upper())]) == "rapor_hash_yok")
    ok27 = ok28 = False
    import tempfile as _tf
    fd, ep3 = _tf.mkstemp(); os.close(fd)
    with open(ep3, "w", encoding="utf-8") as f: json.dump({"pull_request": {"number": 7, "user": {"login": "devin"}}}, f)
    ev3 = dict(baseenv); ev3["GITHUB_EVENT_PATH"] = ep3
    try:
        ok27 = errors(op, head, env=ev3, fetch=lambda r, n: goodrows, expected_report_sha256=None)[0][0] == "rapor_hash_bekleniyor"
        ok28 = errors(op, head, env=ev3, fetch=lambda r, n: [review(body="RAPOR: " + "0" * 16)], expected_report_sha256=rexphash)[0][0] == "rapor_hash_yanlis"
    finally: os.unlink(ep3)
    t("B27 beklenen rapor hash semasi yoksa FAIL", ok27)
    t("B28 son approval'in govdesi yanlis hash ise eski dogru satir kurtarmaz -> FAIL", ok28)
    t("B29 RAPOR satiri sonda boslukla tam-esit degil -> FAIL", kod([review(body="RAPOR: " + rexphash[:16] + " ")]) == "rapor_hash_yok")
    t("B30 GitHub CRLF govdesinde ayni mantiksatir PASS", run([review(body="not\r\nRAPOR: " + rexphash[:16] + "\r\n")]) == [])
    print("SELFTEST %s (%d/30)" % ("PASS" if ok == 30 else "FAIL", ok))
    return 0 if ok == 30 else 1

if __name__ == "__main__":
    sys.exit(_selftest() if "--self-test" in sys.argv else 2)
