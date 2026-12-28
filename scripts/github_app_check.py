#!/usr/bin/env python3
"""D-281 authoritative gate: GitHub App JWT/installation token ve agentos-gate check-run yazimi (stdlib+openssl; ag taklit edilebilir)."""
import argparse, hashlib, json, os, re, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request

SHA_RE = re.compile(r"^[0-9a-f]{40}$")
REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
APP_RE = re.compile(r"^[0-9]+$")
PATH_RE = re.compile(r"/[A-Za-z0-9/_.?=&-]*")
CHECK_NAME = "agentos-gate"
API_VERSION = "2022-11-28"


def b64url(data):
    return data.decode("utf-8") if isinstance(data, str) else __import__("base64").urlsafe_b64encode(data).decode().rstrip("=")


def jwt_rs256(app_id, key_pem, now=None, runner=subprocess.run):
    """RS256 JWT uretir. Ozel anahtar argv veya kalici dosyaya yazilmaz; openssl /dev/stdin'den okur."""
    if not APP_RE.fullmatch(str(app_id or "")): raise ValueError("app_id gecersiz")
    if not isinstance(key_pem, (str, bytes)) or b"PRIVATE KEY" not in (key_pem.encode() if isinstance(key_pem, str) else key_pem):
        raise ValueError("private key eksik/gecersiz")
    key = key_pem.encode() if isinstance(key_pem, str) else key_pem
    now = int(time.time() if now is None else now)
    enc = lambda obj: b64url(json.dumps(obj, separators=(",", ":")).encode())
    head = enc({"alg": "RS256", "typ": "JWT"})
    body = enc({"iat": now - 60, "exp": now + 540, "iss": str(app_id)})
    signing = (head + "." + body).encode()
    with tempfile.NamedTemporaryFile(prefix="agentos-jwt-data-", delete=True) as df:
        df.write(signing); df.flush()
        p = runner(["openssl", "dgst", "-sha256", "-sign", "/dev/stdin", df.name], input=key, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20)
    if getattr(p, "returncode", 1) != 0 or not getattr(p, "stdout", b""): raise ValueError("openssl RS256 imza uretmedi")
    return head + "." + body + "." + b64url(p.stdout)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Yonlendirme izlenmez: anahtar baska adrese gitmesin, POST sessizce GET'e donmesin (D-909)."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, "yonlendirme reddedildi", headers, fp)


class Api:
    """Kucuk REST istemcisi; testlerde fake ile degistirilir. Sunucu sabittir, ortam vekili kullanilmaz."""
    HOST = "https://api.github.com"

    def __init__(self, token):
        self.token = token
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect)

    def request(self, method, path, payload=None, timeout=30):
        if not PATH_RE.fullmatch(path) or "//" in path or ".." in path: raise ValueError("github api yolu gecersiz")
        url, path = self.HOST + path, path.split("?")[0]
        data = None if payload is None else json.dumps(payload, separators=(",", ":")).encode()
        req = urllib.request.Request(url, data=data, method=method, headers={
            "Accept": "application/vnd.github+json", "Authorization": "Bearer " + self.token,
            "X-GitHub-Api-Version": API_VERSION, "Content-Type": "application/json"})
        try:
            with self.opener.open(req, timeout=timeout) as res:
                raw = res.read(1024 * 1024)
        except urllib.error.HTTPError as e:
            raise OSError("github api %s %s -> HTTP %d" % (method, path, e.code))
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            raise OSError("github api %s %s -> %s" % (method, path, type(e).__name__))
        try: return json.loads(raw.decode("utf-8", "replace") or "{}")
        except ValueError: raise OSError("github api JSON degil")


def installation_token(repo, app_id, key_pem, api_cls=Api, runner=subprocess.run):
    if not REPO_RE.fullmatch(repo or ""): raise ValueError("repo gecersiz")
    jwt = jwt_rs256(app_id, key_pem, runner=runner)
    app_api = api_cls(jwt)
    app = app_api.request("GET", "/app")
    got = str((app or {}).get("id") or "")
    if got != str(app_id): raise ValueError("JWT app id ile yapilandirilan app id farkli")
    inst = app_api.request("GET", "/repos/%s/installation" % repo)
    iid = inst.get("id") if isinstance(inst, dict) else None
    if type(iid) is not int or iid <= 0: raise ValueError("installation id yok")
    tok = app_api.request("POST", "/app/installations/%d/access_tokens" % iid, {})
    val = tok.get("token") if isinstance(tok, dict) else None
    if not isinstance(val, str) or not val: raise ValueError("installation token yok")
    return val


def report_code(result):
    hx = result.get("report_sha256")
    return hx[:16] if isinstance(hx, str) and re.fullmatch(r"[0-9a-f]{64}", hx) else ""


def check_payload(result, repo, run_url):
    concl = result.get("conclusion")
    if concl not in ("success", "failure"): raise ValueError("yalniz success/failure yazilabilir")
    head = result.get("head_sha")
    if not SHA_RE.fullmatch(head or ""): raise ValueError("result head_sha gecersiz")
    code = report_code(result)
    rp, rn = result.get("report_path") or "", result.get("report_url") or ""
    lines = ["D-281 authoritative gate olcumu.", "PR: #%s" % result.get("pr_number"), "HEAD: `%s`" % head]
    if code:
        lines += ["", "Operator onayina kopyalanacak satir:", "", "`RAPOR: %s`" % code, "", "Rapor: %s" % rn]
    lines += ["", "Detay: %s" % run_url]
    return {"name": CHECK_NAME, "head_sha": head, "status": "completed", "conclusion": concl,
            "details_url": run_url, "external_id": "agentos-gate-pr-%s" % result.get("pr_number"),
            "output": {"title": "agentos-gate " + concl, "summary": "\n".join(lines)[:65000]}}


def own_checks(api, repo, head, app_id):
    qrepo = urllib.parse.quote(repo, safe="/")
    rows = api.request("GET", "/repos/%s/commits/%s/check-runs?check_name=%s&filter=all&per_page=100" % (qrepo, head, CHECK_NAME))
    runs = rows.get("check_runs") if isinstance(rows, dict) else None
    if not isinstance(runs, list) or rows.get("total_count", len(runs)) != len(runs): raise ValueError("check-run listesi eksik")
    mine = [x for x in runs if isinstance(x, dict) and str((x.get("app") or {}).get("id") or "") == str(app_id) and x.get("name") == CHECK_NAME]
    return sorted((int(x.get("id") or 0) for x in mine), reverse=True)


def written(out, payload):
    """Yazma yaniti istenen kayit degilse FAIL: bos, eksik ya da farkli 200 yaniti basari sayilmaz."""
    cid = out.get("id") if isinstance(out, dict) else None
    if type(cid) is not int or cid <= 0 or any(out.get(k) != payload[k] for k in ("conclusion", "head_sha")):
        raise ValueError("check-run yaziminin yaniti dogrulanamadi")
    return out


def patch_all(api, repo, ids, payload):
    """Biri hata verse de kalanlari dener; hata varsa sonunda FAIL."""
    out, errs = {}, []
    for cid in ids:
        try: out = written(api.request("PATCH", "/repos/%s/check-runs/%d" % (repo, cid), payload), payload)
        except (OSError, ValueError) as e: errs.append(str(e)[:80])
    if errs: raise ValueError("check-run guncellenemedi (%d/%d): %s" % (len(errs), len(ids), errs[0]))
    return out


def write_check(result, token, repo, app_id, run_url="", api_cls=Api):
    """Ayni head'deki kendi check-run'i gunceller; yoksa yaratir. Head/taban uyusmazsa eski kendi sonucunu failure yapar."""
    payload = check_payload(result, repo, run_url)
    api = api_cls(token)
    prno = result.get("pr_number")
    if type(prno) is not int or prno <= 0: raise ValueError("pr_number gecersiz")
    pr = api.request("GET", "/repos/%s/pulls/%d" % (repo, prno))
    if not isinstance(pr, dict): raise ValueError("PR okunamadi")
    if pr.get("merged") is True: return {"written": False, "reason": "pr_merge_edildi", "invalidated": 0}
    reason = ""
    if pr.get("state") != "open" or (pr.get("head") or {}).get("sha") != payload["head_sha"]: reason = "head_degisti_veya_pr_kapali"
    elif (pr.get("base") or {}).get("ref") != "master": reason = "base_ref_master_degil"
    ids = own_checks(api, repo, payload["head_sha"], app_id)
    if reason:
        bad = check_payload(dict(result, conclusion="failure", report_sha256=""), repo, run_url)
        bad["output"]["summary"] += "\n\nEski sonuc gecersiz: %s. Yeniden olcum gerekir." % reason
        patch_all(api, repo, ids, bad)
        return {"written": False, "reason": reason, "invalidated": len(ids)}
    if ids:
        out = patch_all(api, repo, ids, payload)
        return {"written": True, "action": "updated", "id": out.get("id"), "updated": len(ids), "conclusion": payload["conclusion"]}
    out = written(api.request("POST", "/repos/%s/check-runs" % repo, payload), payload)
    return {"written": True, "action": "created", "id": out.get("id"), "conclusion": payload["conclusion"]}


def load_result(path):
    try: data = json.loads(open(path, encoding="utf-8").read())
    except (OSError, ValueError): raise ValueError("gate result okunamadi")
    if not isinstance(data, dict) or data.get("version") != 1: raise ValueError("gate result schema degil")
    if not REPO_RE.fullmatch(data.get("repo") or ""): raise ValueError("gate result repo gecersiz")
    return data


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--result", default="")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test: return self_test()
    try:
        if not a.result: raise ValueError("--result eksik")
        result = load_result(a.result)
        repo, app_id = result["repo"], os.environ.get("AGENTOS_GATE_APP_ID", "")
        key = os.environ.get("AGENTOS_GATE_PRIVATE_KEY", "")
        if not app_id or not key: raise ValueError("AGENTOS_GATE_APP_ID/AGENTOS_GATE_PRIVATE_KEY eksik")
        token = installation_token(repo, app_id, key)
        run_url = "%s/%s/actions/runs/%s" % (os.environ.get("GITHUB_SERVER_URL", "https://github.com"), repo, os.environ.get("GITHUB_RUN_ID", ""))
        out = write_check(result, token, repo, app_id, run_url=run_url)
        print(json.dumps(out, sort_keys=True))
        return 0 if out.get("written") else 2
    except (ValueError, OSError) as e:
        print("APP_CHECK_FAIL " + str(e)[:200])
        return 1


def redirect_tests(t, result, key):
    """A20-A27 (D-909): gercek Api ve main(), iki yerel HTTP sunucusu; istek sayilari olculur."""
    import contextlib, inspect, io, threading
    from http.server import BaseHTTPRequestHandler, HTTPServer
    head, repo = result["head_sha"], "/repos/o/r"
    def serve():
        class H(BaseHTTPRequestHandler):
            def handle_any(self):
                body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
                self.server.log.append((self.command, self.path, self.headers.get("Authorization") or "", body))
                code, loc, out = self.server.routes.get((self.command, self.path.split("?")[0]), (200, "", {}))
                raw = json.dumps(out).encode()
                self.send_response(code)
                if loc: self.send_header("Location", loc)
                self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)
            do_GET = do_POST = do_PATCH = handle_any
            def log_message(self, *a): pass
        srv = HTTPServer(("127.0.0.1", 0), H); srv.log, srv.routes = [], {}
        srv.url = "http://127.0.0.1:%d" % srv.server_port
        srv.th = threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.05}); srv.th.start()
        return srv
    a, b = serve(), serve()
    def fails(method, path, payload=None):
        a.log.clear(); b.log.clear()
        try: Api("GIZLITOK").request(method, path, payload)
        except (OSError, ValueError) as e: return str(e)
        return ""
    def once(): return (len(a.log), len(b.log)) == (1, 0)
    flow = {("GET", "/app"): (200, "", {"id": 123}), ("GET", repo + "/installation"): (200, "", {"id": 55}),
            ("POST", "/app/installations/55/access_tokens"): (200, "", {"token": "KURULUMTOK"}),
            ("GET", repo + "/pulls/7"): (200, "", {"state": "open", "head": {"sha": head}, "base": {"ref": "master"}}),
            ("GET", repo + "/commits/%s/check-runs" % head): (200, "", {"total_count": 0, "check_runs": []}),
            ("POST", repo + "/check-runs"): (201, "", {"id": 9, "conclusion": "success", "head_sha": head})}
    def run_main(routes=None):
        a.log.clear(); b.log.clear(); a.routes = {**flow, **(routes or {})}
        fd, rf = tempfile.mkstemp(prefix="agentos-gate-", suffix=".json"); buf = io.StringIO()
        with os.fdopen(fd, "w", encoding="utf-8") as f: json.dump(result, f)
        os.environ.update(AGENTOS_GATE_APP_ID="123", AGENTOS_GATE_PRIVATE_KEY=key.decode())
        try:
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf): rc = main(["--result", rf])
        finally: os.unlink(rf)
        return rc, buf.getvalue(), [x[2].split(" ")[-1] for x in a.log]
    old_env, old_host = dict(os.environ), Api.HOST
    try:
        for k in [k for k in os.environ if k.lower().endswith("_proxy")]: del os.environ[k]
        t("A24 sunucu sabit https://api.github.com, disaridan verilemez", old_host == "https://api.github.com"
          and list(inspect.signature(Api.__init__).parameters) == ["self", "token"])
        Api.HOST = a.url
        for name, base in (("A20 baska sunucuya", b), ("A22 ayni sunucuya", a)):
            res = []
            for method in ("GET", "POST", "PATCH"):
                for code in (301, 302, 303, 307, 308):
                    a.routes = {(method, "/x"): (code, base.url + "/hedef?leak=MARKER", {})}
                    msg = fails(method, "/x?q=SORGU", None if method == "GET" else {"k": 1})
                    res.append(once() and msg == "github api %s /x -> HTTP %d" % (method, code))
            t(name + " yonlendirme (3 yontem x 5 kod): hata, ikinci istek 0, metinde hedef/sorgu/anahtar yok", len(res) == 15 and all(res))
        a.routes = {("POST", "/x"): (302, "", {})}
        t("A20b Location'siz 302 hata verir", fails("POST", "/x", {}) == "github api POST /x -> HTTP 302" and once())
        bad = ("https://x/y", "HTTPS://x/y", "//x/y", "repos/x", "", "/a/../b", "/a%2f..%2fb", "/%2e%2e/b", "/\\x", "/a b", "/a\r\nX: y", "/a\n", "@x/y", "/a@b", "/a#b", "/a//b")
        t("A23 gecersiz yol istek gonderilmeden reddedilir", all(fails("GET", p) == "github api yolu gecersiz" and not a.log and not b.log for p in bad))
        a.routes, ok = {(m, "/y"): (200, "", {"m": m}) for m in ("GET", "POST", "PATCH")}, []
        for m, pl in (("GET", None), ("POST", {"k": 1}), ("PATCH", {"k": 2})):
            a.log.clear(); got = Api("GIZLITOK").request(m, "/y?a=b&c=1", pl)
            ok.append(got == {"m": m} and a.log == [(m, "/y?a=b&c=1", "Bearer GIZLITOK", b"" if pl is None else json.dumps(pl, separators=(",", ":")).encode())])
        t("A25 200 yanitli GET/POST/PATCH yontem, yol, baslik ve govdeyi aynen tasir", all(ok))
        os.environ["http_proxy"] = b.url; a.log.clear(); b.log.clear()
        got = Api("GIZLITOK").request("GET", "/y"); del os.environ["http_proxy"]
        t("A26 ortamdaki vekil kullanilmaz", got == {"m": "GET"} and once())
        rc, text, toks = run_main()
        t("A27a main() yonlendirme yokken check yaratir (rc 0)", rc == 0 and '"action": "created"' in text and toks[-1] == "KURULUMTOK" and not b.log)
        res = []
        for step in flow:
            rc, text, toks = run_main(routes={step: (302, b.url + "/hedef?leak=MARKER", {})})
            res.append(rc == 1 and text.startswith("APP_CHECK_FAIL github api") and "written" not in text and not b.log
                       and a.log[-1][0] == step[0] and a.log[-1][1].split("?")[0] == step[1]
                       and not any(x in text for x in ["MARKER", b.url, "KURULUMTOK"] + toks))
        t("A27b main() alti adimin her birinde 302 -> rc 1, akis orada durur, anahtar/hedef yazilmaz", len(res) == 6 and all(res))
        res, good = [], {"id": 9, "conclusion": "success", "head_sha": head}
        for out in ({}, [], {"id": 9}, dict(good, id=0), dict(good, id=True), dict(good, conclusion="failure"), dict(good, head_sha="b" * 40), {"id": 9, "head_sha": head}, {"id": 9, "conclusion": "success"}):
            res.append(run_main(routes={("POST", repo + "/check-runs"): (200, "", out)})[:2])
            row = {"total_count": 1, "check_runs": [{"id": 9, "name": CHECK_NAME, "app": {"id": 123}}]}
            res.append(run_main(routes={("GET", repo + "/commits/%s/check-runs" % head): (200, "", row), ("PATCH", repo + "/check-runs/9"): (200, "", out)})[:2])
        t("A27c bos, eksik ya da farkli yazma yaniti basari sayilmaz (POST ve PATCH)", len(res) == 18 and all(rc == 1 and "dogrulanamadi" in x and "written" not in x for rc, x in res))
    finally:
        Api.HOST = old_host; os.environ.clear(); os.environ.update(old_env)
        for srv in (a, b): srv.shutdown(); srv.th.join(); srv.server_close()


def self_test():
    ok, total = 0, 0
    def t(name, cond):
        nonlocal ok, total; total += 1; ok += bool(cond); print(("[OK]   " if cond else "[FAIL] ") + name)
    head, sha = "a" * 40, "b" * 40
    result = {"version": 1, "repo": "o/r", "pr_number": 7, "head_sha": head, "conclusion": "success", "report_sha256": "c" * 64,
              "report_path": "superagent/03_briefs/D-281_INDEPENDENT_REVIEW.md", "report_url": "https://x/report"}
    t("A01 check payload yalniz success/failure ve rapor kodu icerir", check_payload(result, "o/r", "u")["output"]["summary"].find("`RAPOR: cccccccccccccccc`") >= 0)
    for bad in ("neutral", "skipped"):
        try: check_payload(dict(result, conclusion=bad), "o/r", "u"); badok = False
        except ValueError: badok = True
        t("A02 %s conclusion reddedilir" % bad, badok)
    key = subprocess.run(["openssl", "genpkey", "-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:2048"], stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout
    seen = []
    def runrec(cmd, **kw):
        seen.append((cmd, kw.get("input", b"")))
        return subprocess.run(cmd, **kw)
    jwt = jwt_rs256("123", key, now=1700000000, runner=runrec)
    t("A03 JWT uc parca ve openssl anahtari argv yerine stdin'den okur", len(jwt.split(".")) == 3 and seen and seen[0][0][4] == "/dev/stdin" and key not in b" ".join(x.encode() for x in seen[0][0]))
    class FakeApi:
        posts = []
        def __init__(self, token): self.token = token
        def request(self, method, path, payload=None):
            FakeApi.posts.append((method, path, payload))
            if path == "/app": return {"id": 123}
            if path == "/repos/o/r/installation": return {"id": 55}
            if "access_tokens" in path: return {"token": "tok"}
            if path.startswith("/repos/o/r/pulls/"): return {"state": "open", "head": {"sha": head}, "base": {"ref": "master"}}
            if "check-runs?check_name=" in path: return {"total_count": 1, "check_runs": [{"id": 88, "name": CHECK_NAME, "app": {"id": 123}}]}
            return dict(payload or {}, id=88)
    tok = installation_token("o/r", "123", key, api_cls=FakeApi)
    out = write_check(result, tok, "o/r", "123", api_cls=FakeApi)
    methods = [x[0] for x in FakeApi.posts]
    t("A04 mevcut app-owned check update edilir, duplicate create yok", out.get("action") == "updated" and "PATCH" in methods and "POST" not in methods[-2:])
    class Closed(FakeApi):
        def request(self, method, path, payload=None):
            if path.startswith("/repos/o/r/pulls/"): return {"state": "open", "head": {"sha": sha}, "base": {"ref": "master"}}
            return super().request(method, path, payload)
    out2 = write_check(result, tok, "o/r", "123", api_cls=Closed)
    t("A05 head degistiyse check yazilmaz", out2.get("written") is False)
    try: load_result("/yok/gecersiz"); lbad = False
    except ValueError: lbad = True
    t("A06 bozuk gate result fail-closed", lbad)
    class WrongApp(FakeApi):
        def request(self, method, path, payload=None):
            if path == "/app": return {"id": 999}
            return super().request(method, path, payload)
    try: installation_token("o/r", "123", key, api_cls=WrongApp); wa = False
    except ValueError: wa = True
    t("A07 JWT'nin cozdugu app id yapilandirilandan farkli -> FAIL", wa)
    class NoTok(FakeApi):
        def request(self, method, path, payload=None):
            if "access_tokens" in path: return {}
            return super().request(method, path, payload)
    try: installation_token("o/r", "123", key, api_cls=NoTok); nt = False
    except ValueError: nt = True
    t("A08 installation token yok -> FAIL", nt)
    class BadList(FakeApi):
        def request(self, method, path, payload=None):
            if "check-runs?check_name=" in path: return {"total_count": 2, "check_runs": [{"id": 88, "name": CHECK_NAME, "app": {"id": 123}}]}
            return super().request(method, path, payload)
    try: write_check(result, tok, "o/r", "123", api_cls=BadList); bl = False
    except ValueError: bl = True
    t("A09 check-run listesi sayfali/eksik -> FAIL", bl)
    class Create(FakeApi):
        def request(self, method, path, payload=None):
            if "check-runs?check_name=" in path: return {"total_count": 0, "check_runs": []}
            return super().request(method, path, payload)
    out3 = write_check(result, tok, "o/r", "123", api_cls=Create)
    t("A10 kendi check'i yoksa create edilir", out3.get("action") == "created")
    rfile = os.path.abspath("_gate_result_selftest.json")
    open(rfile, "w", encoding="utf-8").write(json.dumps(result))
    env = dict(os.environ); env.pop("AGENTOS_GATE_APP_ID", None); env.pop("AGENTOS_GATE_PRIVATE_KEY", None)
    cp = subprocess.run([sys.executable, os.path.abspath(sys.argv[0]), "--result", rfile], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, timeout=20)
    try: os.unlink(rfile)
    except OSError: pass
    t("A11 App ID/private key eksikse success yazilmadan rc!=0", cp.returncode != 0 and b"AGENTOS_GATE_APP_ID/AGENTOS_GATE_PRIVATE_KEY eksik" in cp.stdout and b"written" not in cp.stdout)
    class Down(FakeApi):
        def request(self, method, path, payload=None): raise OSError("timeout/429")
    try: write_check(result, tok, "o/r", "123", api_cls=Down); down = False
    except OSError: down = True
    t("A12 API/timeout/429 hatasinda success yazilmaz", down)
    class Cap(FakeApi):
        def __init__(self, token): super().__init__(token); self.paths = []
        def request(self, method, path, payload=None):
            self.paths.append(path)
            return super().request(method, path, payload)
    cap_instance = []
    def cap_cls(token):
        x = Cap(token); cap_instance.append(x); return x
    write_check(result, tok, "o/r", "123", api_cls=cap_cls)
    t("A13 mevcut check aramasi filter=all ile tum eski run'lari gorur", any("filter=all" in x for x in cap_instance[0].paths))
    patches = []
    class Multi(FakeApi):
        def request(self, method, path, payload=None):
            if "check-runs?check_name=" in path: return {"total_count": 2, "check_runs": [{"id": 88, "name": CHECK_NAME, "app": {"id": 123}}, {"id": 89, "name": CHECK_NAME, "app": {"id": 123}}]}
            if method == "PATCH": patches.append(path)
            return super().request(method, path, payload)
    out4 = write_check(result, tok, "o/r", "123", api_cls=Multi)
    t("A14 duplicate app-owned run varsa hepsi ayni sonuca guncellenir", out4.get("updated") == 2 and len(patches) == 2)
    class NonMaster(FakeApi):
        def request(self, method, path, payload=None):
            if path.startswith("/repos/o/r/pulls/"): return {"state": "open", "head": {"sha": head}, "base": {"ref": "taban"}}
            return super().request(method, path, payload)
    before = len(FakeApi.posts)
    out5 = write_check(result, tok, "o/r", "123", api_cls=NonMaster)
    last = [x[2] for x in FakeApi.posts[before:] if x[0] in ("PATCH", "POST")]
    t("A15 taban master degilse success yazilmaz, eski kendi sonucu failure olur", out5.get("written") is False and out5.get("reason") == "base_ref_master_degil"
      and out5.get("invalidated") == 1 and [x["conclusion"] for x in last] == ["failure"] and "RAPOR:" not in last[0]["output"]["summary"])
    before = len(FakeApi.posts); out6 = write_check(result, tok, "o/r", "123", api_cls=Closed)
    last = [x for x in FakeApi.posts[before:] if x[0] in ("PATCH", "POST")]
    t("A17 head degistiyse eski head'deki kendi success'i failure olur", out6.get("invalidated") == 1 and [(x[0], x[2]["conclusion"], x[2]["head_sha"]) for x in last] == [("PATCH", "failure", head)])
    class Merged(FakeApi):
        def request(self, method, path, payload=None):
            if path.startswith("/repos/o/r/pulls/"): return {"state": "closed", "merged": True, "head": {"sha": head}, "base": {"ref": "master"}}
            return super().request(method, path, payload)
    before = len(FakeApi.posts); out7 = write_check(result, tok, "o/r", "123", api_cls=Merged)
    t("A18 merge edilmis PR'in sonucu degistirilmez", out7.get("reason") == "pr_merge_edildi" and len(FakeApi.posts) == before)
    tried = []
    class Half(Multi):
        def request(self, method, path, payload=None):
            if method == "PATCH":
                tried.append(path)
                if path.endswith("/89"): raise OSError("429")
            return super().request(method, path, payload)
    try: write_check(dict(result, conclusion="failure"), tok, "o/r", "123", api_cls=Half); half = False
    except ValueError: half = True
    t("A19 bir PATCH hata verse de kalan kayitlar denenir ve sonuc FAIL olur", half and len(tried) == 2)
    import base64
    jwtv = jwt_rs256("123", key, now=2000000000)
    payload = json.loads(base64.urlsafe_b64decode(jwtv.split(".")[1] + "==").decode())
    t("A16 JWT exp saat kaymasi payiyla now+540", payload.get("exp") == 2000000540)
    redirect_tests(t, result, key)
    print("SELFTEST %s (%d/%d)" % ("PASS" if ok == total else "FAIL", ok, total))
    return 0 if ok == total else 1


if __name__ == "__main__":
    sys.exit(main())
