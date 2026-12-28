#!/usr/bin/env python3
"""D-288a: operatorce kabul edilmis ve kaniti tam eslesen ders deposu. stdlib-only; ag/LLM yok; Ofis'e bagli DEGIL.

Metin silinmez ve degistirilmez; curutme yeni durumdur. DB dosyasina dogrudan yazabilen kullaniciya karsi koruma yoktur."""
import contextlib, hashlib, os, re, sqlite3, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from memory_recall import RECALL_MAX, MemoryRecall, _toks, now, redact
SURUM, AZAMI_GUN, AZAMI_METIN, BEKLEME = 1, 90, 1000, 1
ORTAK, HARF = 2, 4  # [ESTIMATED] ilgililik: en az 2 ortak, en az 4 harfli sozcuk; BM25 esigi tek dersli depoda hic gecilmiyor
SHA, PROJE = re.compile(r"[0-9a-f]{40}"), re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")
KANIT = re.compile(r"[^|\s][^|\r\n]*:[1-9]\d* \| \S[^\r\n]*")
EPOSTA, TELEFON = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), re.compile(r"(?<![\w.])\+?\d(?:[ ().-]{0,2}\d){9,14}(?!\w)")
SEMA = ("CREATE TABLE dersler(id TEXT PRIMARY KEY, proje TEXT NOT NULL, kaynak_sha TEXT NOT NULL, gorev TEXT NOT NULL,"
        " metin TEXT NOT NULL, kanit TEXT NOT NULL, eklendi TEXT NOT NULL, gecerli_son TEXT NOT NULL,"
        " durum TEXT NOT NULL DEFAULT 'active' CHECK(durum IN ('active','refuted')), neden TEXT NOT NULL DEFAULT '')")


def temiz(ad, metin, sinir=AZAMI_METIN):
    """Gizli deger ya da kisisel veri varsa maskelemez, RET eder; hata degeri tekrar etmez."""
    if not isinstance(metin, str) or not metin.strip() or len(metin) > sinir: raise ValueError(ad + " bos ya da cok uzun")
    if redact(metin) != metin or EPOSTA.search(metin) or TELEFON.search(metin): raise ValueError(ad + " gizli deger ya da kisisel veri iceriyor")
    return metin


def kabul_kaynagi(kart, denetim):
    """Operator kabulu ve tam eslesen denetim yoksa RET; (gorev, kaynak_sha) doner."""
    if not isinstance(kart, dict) or not isinstance(denetim, dict): raise ValueError("kart/denetim yok")
    if (kart.get("state"), kart.get("verification"), (kart.get("closure") or {}).get("outcome")) != ("DONE", "closed_accepted", "accepted"):
        raise ValueError("kart operatorce kabul edilmemis")
    n = denetim.get("toplam")
    if denetim.get("durum") != "denetlendi" or type(n) is not int or n < 1 or denetim.get("eslesen") != n or denetim.get("hatali") != []:
        raise ValueError("kanit denetimi tam eslesmiyor")
    gorev, sha = kart.get("task_id"), kart.get("source_sha")
    if not isinstance(gorev, str) or not gorev or not SHA.fullmatch(str(sha or "")): raise ValueError("kart kimligi/kaynak SHA gecersiz")
    return gorev, sha


class DersDeposu:
    def __init__(self, yol, proje):
        """`yol` acikca verilir: ortam degiskeni ve gecici dizin varsayilani yoktur."""
        if not isinstance(yol, str) or not os.path.isabs(yol): raise ValueError("mutlak DB yolu zorunlu")
        if os.path.realpath(yol) != os.path.normpath(yol): raise ValueError("DB yolu link iceremez")
        if not PROJE.fullmatch(proje or ""): raise ValueError("proje kimligi gecersiz")
        self.yol, self.proje = yol, proje
        with self._ac() as con:
            con.execute("BEGIN IMMEDIATE")
            surum = con.execute("PRAGMA user_version").fetchone()[0]
            bos = not con.execute("SELECT 1 FROM sqlite_master").fetchone()
            if bos and surum == 0:
                con.execute(SEMA); con.execute("PRAGMA user_version=%d" % SURUM)
            elif surum != SURUM: raise ValueError("DB sema surumu farkli; otomatik tasinmaz")
            con.execute("COMMIT")

    @contextlib.contextmanager
    def _ac(self):
        with contextlib.closing(sqlite3.connect(self.yol, isolation_level=None, timeout=BEKLEME)) as con:
            con.row_factory = sqlite3.Row
            yield con

    def ders_ekle(self, kart, denetim, metin, kanit, gun=AZAMI_GUN):
        gorev, sha = kabul_kaynagi(kart, denetim)
        temiz("ders", metin); temiz("kanit", kanit); temiz("gorev", gorev, 200)
        if not KANIT.fullmatch(kanit): raise ValueError("kanit bicimi: yol:satir | alinti")
        if type(gun) is not int or not 1 <= gun <= AZAMI_GUN: raise ValueError("gecerlilik 1-%d gun" % AZAMI_GUN)
        kimlik = hashlib.sha256("\0".join((self.proje, sha, metin)).encode()).hexdigest()
        son = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() + gun * 86400))
        with self._ac() as con:
            con.execute("BEGIN IMMEDIATE")
            eski = con.execute("SELECT gorev,kanit,durum FROM dersler WHERE id=?", (kimlik,)).fetchone()
            if eski and tuple(eski) != (gorev, kanit, "active"): raise ValueError("ayni ders farkli ustveriyle ya da curutulmus olarak kayitli")
            if not eski:
                con.execute("INSERT INTO dersler(id,proje,kaynak_sha,gorev,metin,kanit,eklendi,gecerli_son) VALUES(?,?,?,?,?,?,?,?)",
                            (kimlik, self.proje, sha, gorev, metin, kanit, now(), son))
            con.execute("COMMIT")
        return kimlik

    def curut(self, kimlik, neden):
        temiz("neden", neden)
        with self._ac() as con:
            n = con.execute("UPDATE dersler SET durum='refuted', neden=? WHERE id=? AND proje=? AND durum='active'", (neden, kimlik, self.proje)).rowcount
        if n != 1: raise ValueError("curutulecek etkin ders yok")

    def getir(self, sorgu, sinir=3, an=None):
        """Yalniz bu projenin etkin, suresi dolmamis ve HER BIRI esigi gecen dersleri; yoksa bos liste."""
        with self._ac() as con:
            satir = {r["id"]: dict(r) for r in con.execute("SELECT * FROM dersler WHERE proje=? AND durum='active' AND gecerli_son>? ORDER BY id", (self.proje, an or now()))}
        aranan = {t for t in _toks(sorgu) if len(t) >= HARF}
        satir = {k: v for k, v in satir.items() if len(aranan & set(_toks(v["metin"]))) >= ORTAK}
        if not satir: return []
        puan = MemoryRecall._bm25(None, [{"id": k, "text": v["metin"]} for k, v in satir.items()], sorgu)
        return [dict(satir[p["id"]], puan=p["score"]) for p in puan][:max(0, min(int(sinir), RECALL_MAX))]


def self_test():
    ok = []
    t = lambda ad, sart: ok.append((ad, bool(sart)))
    def ret(f, *a, **k):
        try: f(*a, **k)
        except (ValueError, sqlite3.Error) as e: return type(e).__name__ + ": " + str(e)
        return ""
    S, Q, KN = "a" * 40, "deploy rollback adimlari", "tools/a.py:3 | once yedek al"
    M = "deploy rollback oncesi yedek alinir"
    kart = lambda **k: dict({"task_id": "T1", "state": "DONE", "verification": "closed_accepted", "closure": {"outcome": "accepted"}, "source_sha": S}, **k)
    den = lambda **k: dict({"durum": "denetlendi", "toplam": 1, "eslesen": 1, "hatali": []}, **k)
    with tempfile.TemporaryDirectory(prefix="d288_") as g:
        g = os.path.realpath(g); y = os.path.join(g, "d.sqlite3"); d = DersDeposu(y, "o/a")
        ham = lambda sql, a=(): _ham(y, sql, a)
        k1 = d.ders_ekle(kart(), den(), M, KN); r = DersDeposu(y, "o/a").getir(Q)
        t("H1 tek ders yeniden acilan depodan kaynagiyla doner", [(x["id"], x["metin"], x["kaynak_sha"], x["gorev"], x["kanit"]) for x in r] == [(k1, M, S, "T1", KN)])
        t("H2a ilgisiz sorgu ve tek ortak sozcuk -> 0", d.getir("kuantum kafes hesabi") == [] and d.getir("deploy takvimi hazirla") == [])
        t("H2b suresi dolmus -> 0", d.getir(Q, an="2999-01-01T00:00:00Z") == [])
        t("H2c baska proje -> 0", DersDeposu(y, "o/b").getir(Q) == [])
        t("H2d her satir esigi gecer (yalniz ilki degil)", d.ders_ekle(kart(), den(), "deploy takvimi cuma gunu", KN) and [x["id"] for x in d.getir(Q)] == [k1])
        n = ham("SELECT count(*) FROM dersler")
        kotu = [kart(state="ON_HOLD"), kart(verification="operator_review"), kart(closure={"outcome": "rejected"}), kart(closure=None), kart(source_sha="x"), kart(task_id=""), None]
        t("H3a kabulsuz/kimliksiz kart RET", all(ret(d.ders_ekle, k, den(), "x yeni", KN) for k in kotu))
        kotu = [den(durum="kanit_yok"), den(toplam=0, eslesen=0), den(toplam=2), den(hatali=[1]), den(toplam=True, eslesen=True), {}, None]
        t("H3b tam eslesmeyen denetim RET", all(ret(d.ders_ekle, kart(), k, "x yeni", KN) for k in kotu))
        t("H3c kanit bicimi RET", all(ret(d.ders_ekle, kart(), den(), "x yeni", k) for k in ("", "a.py", "a.py:0 | x", "a.py:1 |  ", "a.py:1 | x\ny")))
        t("H3d sure 1-90 disi RET", all(ret(d.ders_ekle, kart(), den(), "x yeni", KN, gun=k) for k in (0, 91, True, 1.5, None)))
        gizli = ["ghp_" + "Zz9" * 6, "password: Kedi12345", "ali.veli@ornek.com", "+90 532 000 11 22", "05320001122"]
        h = [ret(d.ders_ekle, kart(), den(), "not " + v, KN) + "|" + ret(d.ders_ekle, kart(), den(), "x yeni", "a.py:1 | " + v) for v in gizli]
        t("H4 gizli deger/e-posta/telefon RET, hata degeri tekrar etmez", all(x.count("ValueError") == 2 and v not in x for x, v in zip(h, gizli)))
        t("H3/H4 reddedilen hicbir sey yazilmadi", ham("SELECT count(*) FROM dersler") == n)
        t("H5 tarih, SHA ve surum telefon sayilmaz", d.ders_ekle(kart(), den(), "2026-12-28 tarihli 4a65659f66c7 surumu 3.12.4", KN))
        t("K1 ayni ders tekrar -> ayni kimlik", d.ders_ekle(kart(), den(), M, KN) == k1)
        t("K2 ayni ders farkli ustveri RET", ret(d.ders_ekle, kart(task_id="T2"), den(), M, KN) and ret(d.ders_ekle, kart(), den(), M, "b.py:1 | y"))
        t("K3 baska proje/SHA ayri kimlik", len({k1, DersDeposu(y, "o/b").ders_ekle(kart(), den(), M, KN), d.ders_ekle(kart(source_sha="b" * 40), den(), M, KN)}) == 3)
        once = ham("SELECT metin FROM dersler WHERE id=?", (k1,))
        t("H2e baska proje curutemez", ret(DersDeposu(y, "o/b").curut, k1, "yanlis") and k1 in [x["id"] for x in d.getir(Q)])
        d.curut(k1, "yedek adimi yanlis")
        t("H2f curutulmus -> donmez; neden kayitli", k1 not in [x["id"] for x in d.getir(Q)] and ham("SELECT neden FROM dersler WHERE id=?", (k1,)) == "yedek adimi yanlis")
        t("H2g curutulmus ders geri eklenemez, ikinci curutme RET", ret(d.ders_ekle, kart(), den(), M, KN) and ret(d.curut, k1, "yine"))
        kod = open(os.path.abspath(__file__), encoding="utf-8").read()
        t("H6 metin bayt ayni; kaynakta silme/metin guncelleme yok", ham("SELECT metin FROM dersler WHERE id=?", (k1,)) == once
          and not re.search("DEL" + r"ETE\s+FROM|SET[^\"]*\b" + "metin=", kod))
        e = os.path.join(g, "eski.sqlite3"); MemoryRecall(e); f = os.path.join(g, "yeni.sqlite3"); DersDeposu(f, "o/a"); _ham(f, "PRAGMA user_version=2")
        t("H7 eski ya da farkli sema acilmaz", "surumu" in ret(DersDeposu, e, "o/a") and "surumu" in ret(DersDeposu, f, "o/a"))
        b = os.path.join(g, "bozuk.sqlite3")
        with open(b, "wb") as fh: fh.write(b"bozuk" * 500)
        t("H8a bozuk DB hata", ret(DersDeposu, b, "o/a"))
        with contextlib.closing(sqlite3.connect(y, isolation_level=None)) as con:
            con.execute("BEGIN EXCLUSIVE"); bas = time.monotonic(); hata = ret(d.getir, Q); sure = time.monotonic() - bas
        t("H8b kilitli DB en cok ~1 sn bekler, hata (%.1f sn)" % sure, "locked" in hata and sure < 5)
        t("Y1 goreli/bos yol ve gecersiz proje RET", all(ret(DersDeposu, *a) for a in (("d.db", "o/a"), ("", "o/a"), (None, "o/a"), (y, ""), (y, "a b/c"))))
        try: os.symlink(y, os.path.join(g, "link.db"))
        except OSError: print("[NOT_RUN] Y2 link RET: bu sistemde sembolik link acilamadi")
        else: t("Y2 link RET", "link" in ret(DersDeposu, os.path.join(g, "link.db"), "o/a"))
    for ad, gecti in ok: print(("[OK]   " if gecti else "[FAIL] ") + ad)
    print("SELFTEST %s (%d/%d)" % ("PASS" if all(g for _, g in ok) else "FAIL", sum(g for _, g in ok), len(ok)))
    return 0 if all(g for _, g in ok) else 1


def _ham(yol, sql, a=()):
    with contextlib.closing(sqlite3.connect(yol, isolation_level=None)) as con: r = con.execute(sql, a).fetchone()
    return r[0] if r else None


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]: sys.exit(self_test())
    print("kullanim: python tools/ders_deposu.py --self-test"); sys.exit(2)
