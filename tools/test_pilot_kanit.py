"""D-285 kaynak denetimi testleri (K1-K36). Cevrimdisi: gecici git deposu, saglayici sahte."""
import os, re, shutil, subprocess, sys, tempfile, time, unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import office_pilot as pilot
import office_pilot_kanit as kanit
import test_pilot_genel as genel

ROOT = Path(__file__).resolve().parents[1]
KOD = "def topla(a, b):\n    return a + b  # iki sayi | toplam\n\nSON_SATIR_DEGERI = 42"
DOGRU = "KANIT: tools/x.py:2 | return a + b  # iki sayi | toplam"
GIT = ("git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "core.autocrlf=false", "-c", "commit.gpgsign=false")


def g(kok, *args, girdi=None):
    r = subprocess.run([*GIT, *args], cwd=str(kok), input=girdi, capture_output=True, env=dict(kanit.ortam(), GIT_ALLOW_PROTOCOL="file"))
    if r.returncode:
        raise RuntimeError(args[0] + r.stderr.decode("utf8", "replace")[-300:])
    return r.stdout.decode().strip()


class KanitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="_kanit_tmp_", dir=ROOT))
        cls.addClassCleanup(cls.sil)
        cls.kok = cls.tmp / "depo"
        cls.kok.mkdir()
        g(cls.kok, "init", "-q")
        dosyalar = {"tools/x.py": KOD, "docs/crlf.md": "birinci uzun satir\r\nikinci uzun satir\r\n", "docs/bosluk ad.md": "bosluklu adin satiri\n",
                    "docs/büyük.md": "Türkçe karakterli satır\n", "sinir.txt": "x" * (kanit.AZAMI_BAYT - 1) + "\n",
                    "buyuk.txt": "x" * kanit.AZAMI_BAYT + "\n", "docs/ham.bin": b"\xff\xfe gecersiz utf8 satiri\n"}
        satirlar = []
        for yol, metin in dosyalar.items():
            oid = g(cls.kok, "hash-object", "-w", "--stdin", girdi=metin if isinstance(metin, bytes) else metin.encode("utf8"))
            satirlar.append("100644 %s\t%s" % (oid, yol))
        hedef = g(cls.kok, "hash-object", "-w", "--stdin", girdi=b"tools/x.py")
        satirlar += ["120000 %s\tbag.py" % hedef, "160000 %s\taltmodul" % ("1" * 40)]
        g(cls.kok, "update-index", "--add", "--index-info", girdi=("\n".join(satirlar) + "\n").encode("utf8"))
        cls.sha = g(cls.kok, "commit-tree", g(cls.kok, "write-tree"), "-m", "ilk")
        g(cls.kok, "update-ref", "refs/heads/kaynak", cls.sha)

    @classmethod
    def sil(cls):
        def ac(f, yol, _):
            os.chmod(yol, 0o700); f(yol)
        shutil.rmtree(str(cls.tmp), onerror=ac)

    def d(self, *satirlar, sha=None, kok=None):
        return kanit.denetle("\n".join(satirlar), sha or self.sha, kok or self.kok)

    def neden(self, satir):
        r = self.d(satir)
        self.assertEqual((r["durum"], r["toplam"]), ("denetlendi", 1))
        self.assertEqual(r["eslesen"], 1 - len(r["hatali"]))
        return r["hatali"][0]["neden"] if r["hatali"] else None

    def bos(self, r, durum):
        self.assertEqual(r, {"durum": durum, "toplam": 0, "eslesen": 0, "hatali": []})

    def test_k1_dogru_alinti(self):
        self.assertEqual(self.d("Bulgu.", DOGRU), {"durum": "denetlendi", "toplam": 1, "eslesen": 1, "hatali": []})
        self.assertIsNone(self.neden("KANIT: docs/bosluk ad.md:1 | bosluklu adin satiri"))
        self.assertIsNone(self.neden("KANIT: docs/büyük.md:1 | Türkçe karakterli satır"))
        self.assertIsNone(self.neden("KANIT: docs/ham.bin:1 | gecersiz utf8 satiri"))

    def test_k2_farkli_alinti(self):
        self.assertEqual(self.neden(DOGRU.replace("a + b", "a - b")), "alinti_farkli")
        self.assertEqual(self.neden(DOGRU.replace("return", "Return")), "alinti_farkli")

    def test_k3_satir_no(self):
        self.assertEqual(self.neden(DOGRU.replace(":2 |", ":1 |")), "alinti_farkli")
        for no in ("0", "5", "9999999"):
            self.assertEqual(self.neden(DOGRU.replace(":2 |", ":%s |" % no)), "satir_yok")
        self.assertIsNone(self.neden("KANIT: tools/x.py:4 | SON_SATIR_DEGERI = 42"))
        self.assertEqual(self.neden("KANIT: docs/crlf.md:3 | ikinci uzun satir"), "satir_yok")

    def test_k4_k5_calisma_agaci_okunmaz(self):
        (self.kok / "tools").mkdir(exist_ok=True)
        self.addCleanup(shutil.rmtree, str(self.kok / "tools"))
        (self.kok / "tools/x.py").write_text("baska icerik bu satirda\n" * 5, encoding="utf8")
        (self.kok / "tools/yeni.py").write_text("yalniz calisma agacinda\n", encoding="utf8")
        self.assertIsNone(self.neden(DOGRU))
        self.assertEqual(self.neden("KANIT: tools/x.py:2 | baska icerik bu satirda"), "alinti_farkli")
        self.assertEqual(self.neden("KANIT: tools/yeni.py:1 | yalniz calisma agacinda"), "dosya_yok")

    def test_k6_yol(self):
        for yol in ("../x.py", "/etc/passwd", "tools//x.py", "./tools/x.py", "tools/../tools/x.py", "-x", "tools\\x.py", ".git/config",
                    "a/.GIT/config", "tools/", "tools/x\0.py", "tools/\u202ex.py", " tools/x.py", "tools/\ud800.py"):
            self.assertEqual(self.neden("KANIT: %s:1 | yeterince uzun alinti" % yol), "yol", repr(yol))
        for yol in ("bag.py", "altmodul", "tools", "tools/*.py", "TOOLS/x.py", "yok.py"):
            self.assertEqual(self.neden("KANIT: %s:1 | yeterince uzun alinti" % yol), "dosya_yok", yol)
        self.assertEqual(self.neden("KANIT: C:\\x.py:1 | yeterince uzun alinti"), "bicim")
        self.assertEqual(self.neden("KANIT: :(glob)**:1 | yeterince uzun alinti"), "bicim")

    def test_k7_kanit_yok(self):
        with patch.object(kanit, "git", side_effect=AssertionError):
            self.bos(self.d("Yalniz metin; KANIT: satir basinda degil"), "kanit_yok")
            self.bos(kanit.denetle("", self.sha, self.kok), "kanit_yok")

    def test_k8_bicim(self):
        for satir in ("KANIT:", "KANIT: tools/x.py | return a + b", "KANIT: tools/x.py:2 return a + b", "- " + DOGRU, "  * " + DOGRU,
                      " " + DOGRU, "KANIT:tools/x.py:2 | return a + b", "KANIT: tools/x.py:-2 | return a + b", "KANIT : tools/x.py:2 | return",
                      "KANIT: tools/x.py:\u0662 | return a + b  # iki", "KANIT: tools/x.py:2 | " + "x" * 1001):
            self.assertEqual(self.neden(satir), "bicim", satir[:50])

    def test_k27_onekli_satir_dusmez(self):
        for onek in ("+ ", "1. ", "12) ", "a) ", "> ", "**", "`", "- [ ] ", "\u2022 ", "## ", "| ", "\t1. "):
            r = self.d(DOGRU, onek + "KANIT: yok.md:1 | uydurma bir alinti")
            self.assertEqual((r["toplam"], r["eslesen"], r["hatali"]), (2, 1, [{"sira": 2, "neden": "bicim"}]), onek)
        self.assertEqual(self.neden("**KANIT**: tools/x.py:2 | return a + b"), "bicim")

    def test_k36_isaretli_liste_ayiricisiz_dusmez(self):
        for onek in ("- [x] ", "* [X] ", "1. [x] ", "[x] ", "> - [x] "):
            for govde in ("KANIT: yok.md:1 uydurma bir alinti", "KANIT: yok.md", "Kan\u0131t: yok.md:1 | uydurma bir alinti"):
                r = self.d(DOGRU, onek + govde)
                self.assertEqual((r["toplam"], r["eslesen"], r["hatali"]), (2, 1, [{"sira": 2, "neden": "bicim"}]), onek + govde)
        for duz in ("- [x] Kan\u0131tlar yeterli: evet", "- [x] Bu kan\u0131t: degil"):
            self.assertEqual(self.d(DOGRU, duz)["toplam"], 1, duz)
        for parca in ("[x] ", "- ", "  ", "1. ", "KANIT "):
            baslangic = time.monotonic()
            kanit.aday_mi(parca * 16000)
            self.assertLess(time.monotonic() - baslangic, 1, parca)

    def test_k28_harf_ve_numara_varyanti_dusmez(self):
        for etiket in ("Kan\u0131t:", "kan\u0131t:", "Kanit:", "kanit:", "KAN\u0130T:", "- Kan\u0131t:", "**Kan\u0131t:**", "KANIT 2:", "Kan\u0131t (2):", "KANIT #2:"):
            r = self.d(DOGRU, etiket + " yok.md:1 | uydurma bir alinti")
            self.assertEqual((r["toplam"], r["eslesen"], r["hatali"]), (2, 1, [{"sira": 2, "neden": "bicim"}]), etiket)
        for duz in ("Kan\u0131tlar yeterli: evet", "Bu kan\u0131t: degil", "kan\u0131ta dayali: hayir"):
            self.assertEqual(self.d(DOGRU, duz)["toplam"], 1, duz)

    def test_k31_satir_ortasi_ve_tam_genislik(self):
        for satir in ("Not: KANIT: yok.md:1 | uydurma bir alinti", "ab) Kan\u0131t: yok.md:1 | uydurma bir alinti", "Bulgu 3 - KANIT: yok.md : 7 | uydurma",
                      "\uff2b\uff21\uff2e\uff29\uff34\uff1a yok.md:1 | uydurma bir alinti", "KANIT: tools/x.py:2 | return a + b \ufffd"):
            r = self.d(DOGRU, satir)
            self.assertEqual((r["toplam"], r["eslesen"], r["hatali"]), (2, 1, [{"sira": 2, "neden": "bicim"}]), satir)

    def test_k34_tablo_hucresi_alinti_sayilmaz(self):
        r = self.d(DOGRU, "| Durum | Kan\u0131t: evet | tools/x.py:2 | tamam |", "a Kan\u0131t: evet | tools/x.py:2 | tamam")
        self.assertEqual((r["toplam"], r["eslesen"]), (1, 1))
        r = self.d(DOGRU, "Durum Kan\u0131t: evet | KANIT: yok.md:1 | uydurma bir alinti")
        self.assertEqual((r["toplam"], r["hatali"]), (2, [{"sira": 2, "neden": "bicim"}]))
        for satir in (r"| not | KANIT: a \| b yok.md:1 | uydurma bir alinti |", r"| not | KANIT: yok.md:1 \| uydurma bir alinti |",
                      r"not KANIT: yok.md:1 \| uydurma bir alinti"):
            self.assertEqual(self.d(DOGRU, satir)["hatali"], [{"sira": 2, "neden": "bicim"}], satir)
        for satir in (r"| x | KANIT: evet \| hayir | tools/x.py:2 | tamam |", r"| x | KANIT: C:\\| tools/x.py:2 | tamam |"):
            self.assertEqual(self.d(DOGRU, satir)["toplam"], 1, satir)
        bas = time.monotonic()
        for satir in ("KANIT:" * 60000 + "|", "KANIT:" + "\\" * 200001, "KANIT: \\|" * 40000):
            self.assertFalse(kanit.aday_mi("x a" + satir))
        self.assertLess(time.monotonic() - bas, 5)  # karesel taramada onlarca saniye

    def test_k32_toplam_boyut_siniri(self):
        oidler = [g(self.kok, "hash-object", "-w", "--stdin", girdi=(b"%07d\n" % n) * 115000) for n in range(10)]
        agac = g(self.kok, "mktree", girdi="".join("100644 blob %s\tb%d.txt\n" % (o, n) for n, o in enumerate(oidler)).encode())
        sha = g(self.kok, "commit-tree", agac, "-m", "buyuk")
        asil, komut = kanit.git, []
        with patch.object(kanit, "git", side_effect=lambda *a, **k: (komut.append(a[2:]), asil(*a, **k))[1]):
            self.bos(self.d(*["KANIT: b%d.txt:1 | uydurma bir alinti" % n for n in range(10)], sha=sha), "sinir_asildi")
        self.assertNotIn("--batch", str(komut))
        self.assertEqual(self.d(*["KANIT: b%d.txt:1 | uydurma bir alinti" % n for n in range(9)], sha=sha)["durum"], "denetlendi")

    def test_k9_k17_satir_siniri(self):
        coklu = ["KANIT: tools/x.py:%d | return a + b  # iki" % n for n in range(1, 41)]
        r = self.d(*coklu)
        self.assertEqual((r["durum"], r["toplam"], r["eslesen"]), ("denetlendi", 40, 1))
        with patch.object(kanit.subprocess, "run", side_effect=AssertionError):
            self.bos(self.d(*coklu, "KANIT: bozuk"), "sinir_asildi")

    def test_k10_kaynak_yok(self):
        self.bos(self.d(DOGRU, sha="a" * 40), "kaynak_yok")
        self.bos(self.d(DOGRU, sha=g(self.kok, "rev-parse", self.sha + "^{tree}")), "kaynak_yok")

    def test_k11_git_hatasi(self):
        for hata in (OSError("SENTINEL"), subprocess.TimeoutExpired("git", 1), MemoryError()):
            with patch.object(kanit.subprocess, "run", side_effect=hata):
                self.bos(self.d(DOGRU), "okunamadi")
        self.bos(self.d(DOGRU, kok=self.tmp / "yok"), "okunamadi")
        bozuk_depo = self.tmp / "bozuk"
        bozuk_depo.mkdir()
        (bozuk_depo / ".git").write_text("gitdir: yok\n", encoding="utf8")
        self.bos(self.d(DOGRU, kok=bozuk_depo), "okunamadi")
        gercek = kanit.git
        for komut in ("ls-tree", "--batch"):
            def bozuk(kok, bitis, *args, **kw):
                r = gercek(kok, bitis, *args, **kw)
                r.returncode = r.returncode or int(komut in args)
                return r
            with patch.object(kanit, "git", side_effect=bozuk):
                self.bos(self.d(DOGRU), "okunamadi")

    def test_k12_boyut_okumadan_once(self):
        cagri = []
        gercek = kanit.git
        def izle(kok, bitis, *args, girdi=b""):
            cagri.append((args, girdi))
            return gercek(kok, bitis, *args, girdi=girdi)
        with patch.object(kanit, "git", side_effect=izle):
            self.assertEqual(self.neden("KANIT: buyuk.txt:1 | xxxxxxxxxxxxxxxx"), "dosya_buyuk")
        self.assertFalse([a for a, _ in cagri if "--batch" in a])
        self.assertIsNone(self.neden("KANIT: sinir.txt:1 | xxxxxxxxxxxxxxxx"))

    def test_k13_k18_alinti_siniri(self):
        self.assertEqual(self.neden("KANIT: tools/x.py:1 | def topla(a"), "alinti_kisa")
        self.assertEqual(self.neden("KANIT: tools/x.py:1 | def topla(a,"), "alinti_kisa")
        self.assertIsNone(self.neden("KANIT: tools/x.py:1 | def topla(a, b"))
        self.assertIsNone(self.neden("KANIT: docs/crlf.md:2 | ikinci uzun satir\r"))
        self.assertIsNone(self.neden("KANIT: docs/crlf.md:1 |   birinci uzun satir  "))

    def test_k14_k20_sizinti_yok(self):
        r = self.d(DOGRU, DOGRU.replace("a + b", "SENTINEL"), "KANIT: gizli/SENTINEL.py:1 | yeterince uzun alinti", "KANIT: SENTINEL")
        self.assertEqual(r["hatali"], [{"sira": 1, "neden": "celiski"}, {"sira": 2, "neden": "celiski"}, {"sira": 3, "neden": "dosya_yok"}, {"sira": 4, "neden": "bicim"}])
        self.assertEqual(set(r), {"durum", "toplam", "eslesen", "hatali"})
        for r in (r, self.d(DOGRU, sha="b" * 40)):
            for parca in ("SENTINEL", "x.py", "return", "fatal"):
                self.assertNotIn(parca, str(r))

    def test_k19_tekrar(self):
        r = self.d(DOGRU, "KANIT: tools/x.py:1 | def topla(a, b)", DOGRU, "KANIT: tools/x.py:02 | return a + b  # iki")
        self.assertEqual((r["eslesen"], r["hatali"]), (2, [{"sira": 3, "neden": "tekrar"}, {"sira": 4, "neden": "tekrar"}]))

    def test_k30_celiski_siradan_bagimsiz(self):
        yanlis = DOGRU.replace("a + b", "a - b")
        for satirlar in ([DOGRU, yanlis], [yanlis, DOGRU], [DOGRU, yanlis, DOGRU], [yanlis, DOGRU.replace(":2 |", ":02 |")]):
            r = self.d(*satirlar)
            self.assertEqual((r["toplam"], r["eslesen"], [h["neden"] for h in r["hatali"]]), (len(satirlar), 0, ["celiski"] * len(satirlar)))
        r = self.d(yanlis, "KANIT: tools/x.py:1 | def topla(a, b)", DOGRU)
        self.assertEqual((r["eslesen"], r["hatali"]), (1, [{"sira": 1, "neden": "celiski"}, {"sira": 3, "neden": "celiski"}]))

    def test_k35_kisa_alinti_celiskisi(self):
        kisa = "KANIT: tools/x.py:2 | "
        for satirlar in ([DOGRU, kisa + "a - b"], [kisa + "a - b", DOGRU]):
            r = self.d(*satirlar)
            self.assertEqual((r["eslesen"], [h["neden"] for h in r["hatali"]]), (0, ["celiski"] * 2))
        for sira, satirlar in ((2, [DOGRU, kisa + "a + b"]), (1, [kisa + "a + b", DOGRU])):
            r = self.d(*satirlar)
            self.assertEqual((r["eslesen"], r["hatali"]), (1, [{"sira": sira, "neden": "alinti_kisa"}]))

    def test_k17_gecersiz_sha(self):
        with patch.object(kanit.subprocess, "run", side_effect=AssertionError):
            for sha in ("--help", "HEAD", "HEAD:tools/x.py", "a" * 39, "a" * 41, "A" * 40, "a" * 40 + "\n", None, 5):
                self.bos(kanit.denetle(DOGRU, sha, self.kok), "kaynak_yok")

    def test_k21_ortam_ve_degistirme(self):
        kotu = self.tmp / "kotu"
        kotu.mkdir()
        g(kotu, "init", "-q")
        with patch.dict(os.environ, {"GIT_DIR": str(kotu / ".git"), "GIT_OBJECT_DIRECTORY": str(kotu), "Git_Trace": "1", "GIT_CONFIG_COUNT": "x"}):
            self.assertIsNone(self.neden(DOGRU))
        sahte = g(self.kok, "hash-object", "-w", "--stdin", girdi=b"a\nsahte icerik bu satirda\n")
        asil = g(self.kok, "rev-parse", self.sha + ":tools/x.py")
        g(self.kok, "update-ref", "refs/replace/" + asil, sahte)
        self.addCleanup(g, self.kok, "update-ref", "-d", "refs/replace/" + asil)
        self.assertIsNone(self.neden(DOGRU))
        self.assertEqual(self.neden("KANIT: tools/x.py:2 | sahte icerik bu satirda"), "alinti_farkli")

    def test_k22_eksik_nesne_ag_yok(self):
        g(self.kok, "config", "uploadpack.allowFilter", "true")
        g(self.kok, "config", "uploadpack.allowAnySHA1InWant", "true")
        kismi = self.tmp / "kismi"
        g(self.tmp, "clone", "-q", "--bare", "--filter=blob:none", self.kok.as_uri(), str(kismi))
        eksik = lambda: g(kismi, "rev-list", "--objects", "--missing=print", self.sha).count("?")
        once = eksik()
        self.assertGreater(once, 0)
        self.bos(self.d(DOGRU, kok=kismi), "okunamadi")
        with patch.object(kanit, "ortam", lambda: {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}):
            self.bos(self.d(DOGRU, kok=kismi), "okunamadi")  # eski git GIT_NO_LAZY_FETCH bilmez; protokol yasagi yeter
        self.assertEqual(eksik(), once)

    def test_k23_beklenmeyen(self):
        with patch.object(kanit, "ayikla", side_effect=RuntimeError("SENTINEL")):
            self.bos(self.d(DOGRU), "okunamadi")
        self.bos(kanit.denetle(None, self.sha, self.kok), "okunamadi")

    def test_k24_ortak_sure(self):
        gercek, sureler = subprocess.run, []
        def yavas(*args, **kw):
            sureler.append(kw["timeout"])
            time.sleep(0.05)
            return gercek(*args, **kw)
        with patch.object(kanit.subprocess, "run", side_effect=yavas):
            self.d(DOGRU)
        self.assertEqual(len(sureler), 3)
        self.assertTrue(sureler[0] <= kanit.AZAMI_SURE and sureler[1] <= sureler[0] - 0.05 and sureler[2] <= sureler[1] - 0.05)
        with patch.object(kanit, "AZAMI_SURE", 0), patch.object(kanit.subprocess, "run") as kosu:
            self.bos(self.d(DOGRU), "okunamadi")
            kosu.assert_not_called()


class DetayTests(genel.GenelSeritTests):
    def kart_ozetli(self, ozet):
        card, target = self.review_kart()
        return card, target, lambda session: dict(structured_output={"summary": ozet})

    def test_k15_k16_detay(self):
        ci = lambda sha: {"ubuntu": "success", "windows": "success"}
        card, target, getir = self.kart_ozetli("42 kontrol")
        with patch.object(pilot, "lookup", return_value=(dict(card, source_sha="c" * 40), target, None)), patch.object(kanit, "denetle") as cagri:
            pilot.detail("GEN-01", fetch=getir, ci=ci)
            cagri.assert_called_once_with("42 kontrol", "c" * 40)
        with patch.object(kanit, "denetle", return_value={"durum": "kanit_yok"}) as cagri:
            det = pilot.detail("GEN-01", fetch=getir, ci=ci)
            cagri.assert_called_once_with("42 kontrol", card["source_sha"])
            self.assertEqual(det["kanit"], {"durum": "kanit_yok"})
            self.assertEqual(pilot.detail("GEN-01", fetch=lambda session: dict(structured_output={"summary": "baska"}), ci=ci),
                             {"error": "summary_mismatch"})
            self.assertEqual(cagri.call_count, 1)
        with patch.object(kanit, "olc", side_effect=RuntimeError("SENTINEL")):
            det = pilot.detail("GEN-01", fetch=getir, ci=ci)
        self.assertEqual((det["summary"], det["kanit"]["durum"]), ("42 kontrol", "okunamadi"))
        self.assertTrue(det["detail_nonce"])

    def test_k26_detay_gercek_depo(self):
        """Sahte olan yalniz saglayici ve CI: detail bu deponun HEAD'ini gercek git ile okur."""
        sha = g(ROOT, "rev-parse", "HEAD")
        satir = g(ROOT, "show", "HEAD:AGENTS.md").splitlines()[0]
        ozet = "Sonuc\nKANIT: AGENTS.md:1 | %s\nKANIT: AGENTS.md:2 | %s" % (satir, satir)
        card, target, getir = self.kart_ozetli(ozet)
        card = dict(card, source_sha=sha, summary_sha256=sha256(ozet.encode("utf8")).hexdigest())
        def al(**alan):
            with patch.object(pilot, "lookup", return_value=(dict(card, **alan), target, None)):
                return pilot.detail("GEN-01", fetch=getir, ci=lambda sha: {})
        det = al()
        self.assertEqual(set(det), {"summary", "summary_sha256", "ci", "kanit", "detail_nonce"})
        self.assertEqual((det["kanit"]["durum"], det["kanit"]["toplam"], det["kanit"]["eslesen"], [h["sira"] for h in det["kanit"]["hatali"]]),
                         ("denetlendi", 2, 1, [2]))
        self.assertEqual(al(source_sha="d" * 40)["kanit"]["durum"], "kaynak_yok")

    def test_k29_ekran_testi_dogrulayici_kapsaminda(self):
        node = shutil.which("node")
        self.assertTrue(node, "node gerekli")
        r = subprocess.run([node, str(ROOT / "scripts" / "office3d_d285_test.mjs")], cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60)
        cikti = r.stdout.decode("utf8", "replace")
        sayim = re.search(r"^d285 PASS (\d+)/(\d+)\s*$", cikti, re.M)
        self.assertTrue(r.returncode == 0 and sayim and sayim[1] == sayim[2] and int(sayim[1]) >= 47, cikti[-500:])

    def test_k33_ekran_testi_bozuk_kodu_yakalar(self):
        kopya = Path(tempfile.mkdtemp(prefix="_kanit_ekran_", dir=ROOT))
        self.addCleanup(shutil.rmtree, str(kopya))
        shutil.copytree(str(ROOT / "office3d"), str(kopya / "office3d"))
        (kopya / "scripts").mkdir()
        shutil.copy(str(ROOT / "scripts" / "office3d_d285_test.mjs"), str(kopya / "scripts"))
        hedef = kopya / "office3d" / "office3d_console.js"
        kod = hedef.read_text(encoding="utf8")
        kos = lambda: subprocess.run([shutil.which("node"), str(kopya / "scripts" / "office3d_d285_test.mjs")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60).returncode
        self.assertEqual(kos(), 0)
        for parca in ("Array.isArray(k.hatali) && ", " && k.toplam <= 40"):
            self.assertEqual(kod.count(parca), 1)
            hedef.write_text(kod.replace(parca, ""), encoding="utf8")
            self.assertNotEqual(kos(), 0, parca)

    def test_k25_istem(self):
        istem = pilot.request_body_genel("GEN-1", "soru", 1, sha="a" * 40)["prompt"]
        self.assertGreater(istem.index("KANIT: <repo-relative path>:<line number> | "), istem.index("--->8---"))
        self.assertIn("at most %d characters" % 1000, istem)


for ad in dir(genel.GenelSeritTests):  # yalniz yardimcilar; genel testleri kendi modulunde kosar
    if ad.startswith("test_"):
        setattr(DetayTests, ad, None)

if __name__ == "__main__":
    yukle = unittest.defaultTestLoader.loadTestsFromTestCase
    result = unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(unittest.TestSuite([yukle(KanitTests), yukle(DetayTests)]))
    if result.wasSuccessful() and not result.skipped and not result.expectedFailures and not result.unexpectedSuccesses:
        for _ in range(result.testsRun):
            print("[OK] test_pilot_kanit")
    raise SystemExit(0 if result.wasSuccessful() else 1)
