"""D-284 testleri: verify.yml icindeki GERCEK `gate` ve `promote` betikleri; `gh` sahte, jq ve git gercek. Ag yok."""
import json, os, re, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WF = ".github/workflows/verify.yml"
SHA, H, X, P, T = "a" * 40, "b" * 40, "c" * 40, "d" * 40, "e" * 40
UC = ("gate", "ubuntu", "windows")
# Fonksiyon PATH'teki gh'den once gelir: test hicbir kosulda gercek gh'yi cagirmaz.
GH = r'''
gh() {
  shift; local u="" q="." m=GET a
  while [ $# -gt 0 ]; do case "$1" in
    --jq) q="$2"; shift 2 ;; -X) m="$2"; shift 2 ;; -f|-F) a="${a:-} $2"; shift 2 ;; *) u="$1"; shift ;; esac; done
  if [ "$m" != GET ]; then printf '%s %s%s\n' "$m" "$u" "${a:-}" >> yazma.txt; [ ! -e yazma_hatasi ]; return; fi
  printf '%s\n' "$u" >> okuma.txt
  local f; case "$u" in
    */commits/$SHA/pulls*) f=sha_pr ;; */commits/*/pulls*) f=head_pr ;; */workflows/verify.yml/runs*) f=kosu ;;
    */actions/runs/*/jobs*) f="is_$(printf '%s' "$u" | sed 's|.*/runs/\([0-9]*\)/.*|\1|')" ;;
    */commits/$SHA) f=commit ;; */git/trees/$SHA:.github) f=agac_yeni ;; */git/trees/*:.github) f=agac_eski ;;
    */git/ref/heads/stable) [ -e stable ]; return ;; *) return 9 ;; esac
  [ -e "$f" ] || return 1
  (set -o pipefail; jq -r "$q" < "$f" | tr -d '\r')
}
'''


def betik(is_adi):
    """Isin tek `run: |` blogu, verify.yml'den birebir."""
    m = re.search(r"(?ms)^  %s:\n(.*?)(?=^  [a-z]+:\n|\Z)" % is_adi, (ROOT / WF).read_text(encoding="utf-8"))
    govde = m[1].split("        run: |\n")
    assert len(govde) == 2, is_adi
    return "".join(s[10:] if s.strip() else "\n" for s in govde[1].splitlines(True))


IZIN = {"ubuntu": None, "windows": None, "gate": None,
        "promote": ["contents: write", "pull-requests: read", "actions: read"]}
UST = "on:\n  pull_request:\n  push:\n    branches: [master]\npermissions:\n  contents: read\n  actions: read\nconcurrency:\n"


def sozlesme(metin):
    """verify.yml'in betik disindaki yetki yuzeyi; [] = beklenen. Kacamak yazim da ihlaldir (tam satir karsilastirma)."""
    kotu = [] if metin.count(UST) == 1 and len(re.findall(r"(?m)^\s*permissions\s*:", metin)) == 2 else ["tetik ya da izin"]
    ust, _, alt = metin.partition("\njobs:\n")
    parca = re.split(r"(?m)^  (\S.*):[ \t]*$", alt)
    isler_ = dict(zip(parca[1::2], parca[2::2]))
    if list(isler_) != ["ubuntu", "windows", "gate", "promote"] or len(parca) != 9 or parca[0].strip(): return kotu + ["is listesi"]
    if re.search(r"GH_TOKEN|github\.token|secrets", "\n".join(x for x in ust.splitlines() if x[:1] != "#")): kotu.append("ust duzey token")
    for ad, g in isler_.items():
        m = re.search(r"(?m)^    permissions:\n((?:      .*\n)+)", g)
        if (m and [x.strip() for x in m[1].splitlines()]) != IZIN[ad]: kotu.append(ad + ": izin")
        if re.search(r"secrets|continue-on-error|^    (?:env|uses|environment|container|services|defaults):", g, re.M): kotu.append(ad + ": yasak alan")
        if len(re.findall(r"github\.token|GH_TOKEN: ", g)) != (2 if ad in ("gate", "promote") else 0): kotu.append(ad + ": token")
        if any(not re.fullmatch(r"actions/checkout@[0-9a-f]{40} # v\S+", u) for u in re.findall(r"uses: *(.*)", g)): kotu.append(ad + ": sabit olmayan action")
        if g.count("uses:") != (0 if ad == "promote" else 1) or g.count("persist-credentials: false") != g.count("uses:"): kotu.append(ad + ": checkout")
        if len(re.findall(r"(?m)^\s*(?:- )?run:", g)) != (2 if ad in ("ubuntu", "windows") else 1): kotu.append(ad + ": adim sayisi")
    for ad, satir in (("ubuntu", "        run: bash scripts/ci_verify.sh\n"), ("gate", "    if: github.event_name == 'pull_request'\n"),
                      ("windows", "-File scripts\\ci_verify.ps1; exit $LASTEXITCODE\n"),
                      ("promote", "    if: github.event_name == 'push' && github.ref == 'refs/heads/master'\n    needs: [ubuntu, windows]\n")):
        if isler_[ad].count(satir) != 1: kotu.append(ad + ": kosul ya da olcum satiri")
    return kotu


def bash_yolu():
    if os.name != "nt": return shutil.which("bash")
    git = Path(shutil.which("git")).resolve()  # System32\bash.exe WSL'dir; Git'in kendi bash'i kullanilir
    return next((str(k / "bin" / "bash.exe") for k in git.parents if (k / "bin" / "bash.exe").is_file()), None)


def pr(head=H, merged="2026-01-01T00:00:00Z", base="master", birlesen=SHA):
    return {"merged_at": merged, "base": {"ref": base}, "head": {"sha": head}, "merge_commit_sha": birlesen}


def kosu(no, durum="completed", **ek):
    return dict({"id": no, "status": durum, "path": WF, "event": "pull_request", "head_sha": H}, **ek)


def isler(head=H, **sonuc):
    return {"jobs": [{"name": a, "conclusion": sonuc.get(a, "success"), "head_sha": head} for a in UC if sonuc.get(a) != "yok"]}


def birlesim(*ebeveyn):
    return {"parents": [{"sha": s} for s in ebeveyn or (P, H)]}


class PromoteTests(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp(prefix="_promote_tmp_", dir=str(ROOT)))
        self.addCleanup(shutil.rmtree, str(self.d), True)
        self.bash = bash_yolu()
        self.assertTrue(self.bash and shutil.which("jq"), "bash ve jq gerekli")

    def kos(self, kod, **env):
        (self.d / "b.sh").write_bytes(kod.encode("utf-8"))
        return subprocess.run([self.bash, "-e", "b.sh"], cwd=str(self.d), env=dict(os.environ, **env), stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, timeout=60)

    def terfi(self, stable=True, **veri):
        """Yazma satirlarini dondurur; [] = `stable` yazilmadi (o zaman cikis kodu da != 0 olmali)."""
        for f in self.d.iterdir(): f.unlink()
        v = dict({"sha_pr": [pr()], "head_pr": [pr()], "kosu": {"workflow_runs": [kosu(7)]}, "is_7": isler(),
                  "commit": birlesim(), "agac_eski": {"sha": T}, "agac_yeni": {"sha": T}}, **veri)
        for ad, icerik in v.items():
            if icerik is not None:
                (self.d / ad).write_text(icerik if isinstance(icerik, str) else json.dumps(icerik), encoding="utf-8")
        if stable: (self.d / "stable").write_text("")
        p = self.kos(GH + betik("promote"), GH_TOKEN="", REPO="o/r", SHA=SHA)
        yol = self.d / "yazma.txt"
        yazma = yol.read_text(encoding="utf-8").splitlines() if yol.exists() else []
        self.assertEqual(p.returncode == 0, bool(yazma) and "yazma_hatasi" not in v, p.stdout.decode("utf-8", "replace"))
        return yazma

    def red(self, **veri):
        self.assertEqual(self.terfi(**veri), [], str(veri)[:300])

    def test_p1_uc_is_yesil(self):
        self.assertEqual(self.terfi(), ["PATCH repos/o/r/git/refs/heads/stable sha=%s force=false" % SHA])
        self.assertIn("filter=latest", (self.d / "okuma.txt").read_text(encoding="utf-8"))  # yeniden denemede son deneme
        self.assertEqual(self.terfi(stable=False), ["POST repos/o/r/git/refs ref=refs/heads/stable sha=%s" % SHA])

    def test_p2_bitmis_kosu_yok(self):
        self.red(kosu={"workflow_runs": []})
        self.red(kosu={"workflow_runs": [kosu(6), kosu(7, "in_progress")]}, is_6=isler())

    def test_p3_is_kirmizi_ya_da_eksik(self):
        for ad in UC:
            for s in ("failure", "cancelled", "skipped", None, "yok"):
                self.red(is_7=isler(**{ad: s}))
        ikiz = isler(windows="yok"); ikiz["jobs"].append(dict(ikiz["jobs"][0]))
        self.red(is_7=ikiz)
        dort = isler(); dort["jobs"].append(dict(dort["jobs"][0]))
        self.red(is_7=dort)

    def test_p4_baska_workflow_olay_ya_da_sha(self):
        for ek in ({"path": ".github/workflows/sahte.yml"}, {"event": "push"}, {"head_sha": X}):
            self.red(kosu={"workflow_runs": [kosu(7, **ek)]})
        self.red(is_7=isler(head=X))

    def test_p5_en_yeni_kosu_belirler(self):
        for sira in (1, -1):
            r = {"workflow_runs": [kosu(7), kosu(10)][::sira]}
            self.red(kosu=r, is_10=isler(gate="failure"))
            self.assertEqual(len(self.terfi(kosu=r, is_7=isler(gate="failure"), is_10=isler())), 1)

    def test_p6_api_hatasi_ya_da_bozuk_yanit(self):
        for ad in ("sha_pr", "head_pr", "kosu", "is_7", "commit", "agac_eski", "agac_yeni"):
            for bozuk in (None, "", "{", "null", "[]", "{}"):
                self.red(**{ad: bozuk})

    def test_p7_pr_belirsiz(self):
        for prs in ([], [pr(merged=None)], [pr(base="baska")], [pr(), pr(X)], [pr("kisa")]):
            self.red(sha_pr=prs)
        self.red(head_pr=[pr(), pr(merged=None, base="baska")])
        self.assertEqual(len(self.terfi(head_pr=[pr(), pr(X, merged=None)])), 1)  # ustune kurulan PR belirsizlik degil
        self.red(sha_pr=[pr("kisa")], head_pr=[pr("kisa")], kosu={"workflow_runs": [kosu(7, head_sha="kisa")]}, is_7=isler(head="kisa"))

    def test_p8_yazma_hatasi_kirmizi(self):
        self.assertEqual(len(self.terfi(yazma_hatasi="")), 1)

    def test_p9_is_akisi_degisen_pr(self):
        self.red(agac_yeni={"sha": X})
        self.red(agac_eski={"sha": "null"}, agac_yeni={"sha": "null"})
        self.terfi()
        self.assertIn("git/trees/%s:.github" % P, (self.d / "okuma.txt").read_text(encoding="utf-8"))  # merge oncesi master

    def test_p10_merge_commit_degil(self):
        for e in ((P,), (H, P), (P, X), (P, H, X), ("kisa", H)):
            self.red(commit=birlesim(*e))

    def test_p11_sayfa_dolu(self):
        self.red(sha_pr=[pr()] + [pr(X, merged=None)] * 99)
        self.red(head_pr=[pr()] + [pr(X, merged=None)] * 99)
        self.red(kosu={"workflow_runs": [kosu(7)] + [kosu(1)] * 99})
        cok = isler(); cok["jobs"] += [{"name": "baska", "conclusion": "success", "head_sha": H}] * 97
        self.red(is_7=cok)

    def test_p12_pr_baska_commit_ile_birlesmis(self):
        for b in (X, None, "", SHA[:-1]):
            self.red(sha_pr=[pr(birlesen=b)])

    def test_k2_yetki_yuzeyi(self):
        asil = (ROOT / WF).read_text(encoding="utf-8")
        self.assertEqual(sozlesme(asil), [])
        for eski, yeni in (
                ("  contents: read\n", "  contents: write\n"), ("  pull_request:\n", "  pull_request_target:\n"),
                ("  pull_request:\n", "  pull_request:\n  workflow_dispatch:\n"), ("    branches: [master]\n", ""),
                ("  ubuntu:\n", "  ubuntu:\n    permissions:\n      contents: write\n"), ("  ubuntu:\n", "  ubuntu:\n    permissions: write-all\n"),
                ("      actions: read\n    steps", "      actions: write\n    steps"), ("  gate:\n", "  gate:\n    continue-on-error: true\n"),
                ("  gate:\n    if: github.event_name == 'pull_request'\n", "  gate:\n    if: always()\n"),
                ("    needs: [ubuntu, windows]\n", ""), ("&& github.ref == 'refs/heads/master'", ""),
                ("        run: bash scripts/ci_verify.sh\n", "        run: bash scripts/ci_verify.sh || true\n"),
                ("        run: bash scripts/ci_verify.sh\n", "        run: bash scripts/ci_verify.sh\n      - run: echo ek\n"),
                ("        run: bash scripts/ci_verify.sh\n", "        env:\n          GH_TOKEN: ${{ github.token }}\n        run: bash scripts/ci_verify.sh\n"),
                ("ci_verify.ps1; exit $LASTEXITCODE", "ci_verify.ps1; exit 0"), ("persist-credentials: false", "persist-credentials: true"),
                ("actions/checkout@08c6903cd8c0fde910a37f88322edcfb5dd907a8", "actions/checkout@v5"),
                ("jobs:\n", "jobs:\n  ek:\n    runs-on: ubuntu-24.04\n"), ("  CI_EVENT:", "  GH_TOKEN: ${{ github.token }}\n  CI_EVENT:"),
                ("          REPO: ", "          K: ${{ secrets.K }}\n          REPO: ")):
            self.assertIn(eski, asil)
            self.assertNotEqual(sozlesme(asil.replace(eski, yeni, 1)), [], yeni)

    def test_k1_kapi_kodu_yalniz_master(self):
        def git(*a):
            subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", *a],
                           cwd=str(self.d), check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        def commit(isaret):
            (self.d / "scripts").mkdir(exist_ok=True)
            (self.d / "scripts" / "ci_gate.py").write_text("print('KOSTU-%s')\n" % isaret, encoding="utf-8")
            git("add", "scripts"); git("commit", "-qm", isaret)

        def kapi():
            head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=str(self.d)).decode().strip()
            p = self.kos("python3() { \"$PYEXE\" \"$@\"; }\n" + betik("gate"), RUNNER_TEMP=".", GITHUB_WORKSPACE=".", GH_TOKEN="",
                         CI_BASE_REF="taban", CI_HEAD_SHA=head, PYTHONIOENCODING="utf-8", PYEXE=Path(sys.executable).as_posix())
            return p.returncode, re.findall(r"KOSTU-\w+", p.stdout.decode("utf-8", "replace"))
        git("init", "-q"); git("commit", "-q", "--allow-empty", "-m", "bos"); git("update-ref", "refs/remotes/origin/master", "HEAD")
        commit("taban"); git("update-ref", "refs/remotes/origin/taban", "HEAD"); commit("head")
        self.assertEqual(kapi(), (1, []))  # master'da dosya yok
        git("update-ref", "-d", "refs/remotes/origin/master")
        self.assertEqual(kapi(), (1, []))  # master ref'i yok
        commit("master"); git("update-ref", "refs/remotes/origin/master", "HEAD"); commit("head")
        self.assertEqual(kapi(), (0, ["KOSTU-master"]))


if __name__ == "__main__":
    if sys.argv[1:] != ["--self-test"]:
        raise SystemExit(2)
    result = unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(PromoteTests))
    if result.wasSuccessful() and not result.skipped:
        for _ in range(result.testsRun):
            print("[OK] test_promote")
    raise SystemExit(0 if result.wasSuccessful() else 1)
