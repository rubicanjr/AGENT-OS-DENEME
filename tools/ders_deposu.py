#!/usr/bin/env python3
"""D-288a: operatorce kabul edilmis ve kaniti tam eslesen ders deposu. stdlib-only; ag/LLM yok; Ofis'e bagli DEGIL.

Metin silinmez ve degistirilmez; curutme yeni durumdur. DB dosyasina dogrudan yazabilen kullaniciya karsi koruma yoktur."""
import contextlib, hashlib, os, re, sqlite3, sys, tempfile, time, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from memory_recall import RECALL_MAX, MemoryRecall, _toks, now, redact
SURUM, AZAMI_GUN, AZAMI_METIN, BEKLEME = 1, 90, 1000, 1
ORTAK, HARF = 2, 4  # [ESTIMATED] ilgililik: en az 2 ortak, en az 4 harfli sozcuk; BM25 esigi tek dersli depoda hic gecilmiyor
SHA, PROJE = re.compile(r"[0-9a-f]{40}"), re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")
KANIT = re.compile(r"[^|\s][^|\r\n]*:[1-9]\d* \| \S[^\r\n]*")
EPOSTA, TELEFON = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), re.compile(r"(?<![\w.])\+?\d(?:[ ().-]{0,2}\d){9,14}(?!\w)")
ZAMAN = re.compile(r"\b\d{4}-\d\d-\d\d[T ]\d\d:\d\d(?::\d\d)?(?:\.\d+)?Z?(?![\w:])")  # telefon sayilmaz
AN = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
GIZLI = re.compile(r"(?i)gh[a-z]_\w{8,}|github_pat_\w{8,}|sk-[\w-]{8,}|-----BEGIN [A-Z ]*PRIVATE KEY|"
                   r"(?:password|passwd|secret|token|api[_-]?key|access[_-]?key|private[_-]?key)[\"']?\s*[:=]\s*\S")  # redact'a EK
YAYGIN = set("icin daha sonra once olarak zaman gibi kadar cunku ancak eger olan".split())
SEMA = ("CREATE TABLE dersler(id TEXT PRIMARY KEY, proje TEXT NOT NULL, kaynak_sha TEXT NOT NULL, gorev TEXT NOT NULL,"
        " metin TEXT NOT NULL, kanit TEXT NOT NULL, eklendi TEXT NOT NULL, gecerli_son TEXT NOT NULL,"
        " durum TEXT NOT NULL DEFAULT 'active' CHECK(durum IN ('active','refuted')), neden TEXT NOT NULL DEFAULT '')")


def kat(metin):
    """Yalniz karsilastirma icin: harf boyu, Unicode bicimi, isaret, gorunmez karakter, bosluk ve sondaki noktalama farkini yok sayar."""
    def ac(c):  # us/alt simge acilirsa 2\u00b9\u2070 ile 210, kesir bosluksuz acilirsa 1\u00bd ile 11\u20442 ayni olurdu
        tur = unicodedata.decomposition(c)
        return c if tur.startswith(("<super>", "<sub>")) else " " * tur.startswith("<fraction>") + unicodedata.normalize("NFKD", c)
    duz = "".join(map(ac, metin))
    duz = unicodedata.normalize("NFD", duz.casefold()).replace("\u0131", "i")
    return " ".join("".join(c for c in duz if unicodedata.category(c) not in ("Mn", "Cf")).split()).rstrip(" .,;:!?")


def temiz(ad, metin, sinir=AZAMI_METIN):
    """Gizli deger ya da kisisel veri varsa maskelemez, RET eder; hata degeri tekrar etmez."""
    if not isinstance(metin, str) or not metin.strip() or len(metin) > sinir: raise ValueError(ad + " bos ya da cok uzun")
    if redact(metin) != metin or GIZLI.search(metin) or EPOSTA.search(metin) or TELEFON.search(ZAMAN.sub(" # ", metin)): raise ValueError(ad + " gizli deger ya da kisisel veri iceriyor")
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
            elif surum != SURUM or not con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND sql=?", (SEMA,)).fetchone():
                raise ValueError("DB sema surumu farkli; otomatik tasinmaz")
            con.execute("COMMIT")

    @contextlib.contextmanager
    def _ac(self):
        with contextlib.closing(sqlite3.connect(self.yol, isolation_level=None, timeout=BEKLEME)) as con:
            con.row_factory = sqlite3.Row
            con.create_function("kat", 1, kat)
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
            eski = con.execute("SELECT gorev,kanit,gecerli_son,round(julianday(gecerli_son)-julianday(eklendi)) AS gun FROM dersler WHERE id=?", (kimlik,)).fetchone()
            if con.execute("SELECT 1 FROM dersler WHERE proje=? AND durum='refuted' AND kat(metin)=?", (self.proje, kat(metin))).fetchone():
                raise ValueError("ayni ders bu projede curutulmus")
            if eski and tuple(eski)[:2] != (gorev, kanit): raise ValueError("ayni ders farkli ustveriyle kayitli")
            if eski and eski["gecerli_son"] <= now(): raise ValueError("dersin suresi dolmus; otomatik yenilenmez")
            if eski and eski["gun"] != gun: raise ValueError("ayni ders farkli sureyle kayitli")
            if not eski:
                con.execute("INSERT INTO dersler(id,proje,kaynak_sha,gorev,metin,kanit,eklendi,gecerli_son) VALUES(?,?,?,?,?,?,?,?)",
                            (kimlik, self.proje, sha, gorev, metin, kanit, now(), son))
            con.execute("COMMIT")
        return kimlik

    def curut(self, kimlik, neden):
        """Ayni metnin bu projedeki tum etkin kopyalarini curutur; kaynak SHA'si farkli olsa da yanlis ders donmez."""
        temiz("neden", neden)
        with self._ac() as con:
            n = con.execute("UPDATE dersler SET durum='refuted', neden=? WHERE proje=? AND durum='active' AND kat(metin)="
                            "(SELECT kat(metin) FROM dersler WHERE id=? AND proje=? AND durum='active')", (neden, self.proje, kimlik, self.proje)).rowcount
        if n < 1: raise ValueError("curutulecek etkin ders yok")

    def getir(self, sorgu, sinir=3, an=None):
        """Yalniz bu projenin etkin, suresi dolmamis ve HER BIRI esigi gecen dersleri; yoksa bos liste."""
        if an is not None and not (isinstance(an, str) and AN.fullmatch(an)): raise ValueError("an bicimi gecersiz")
        with self._ac() as con:
            satir = {r["id"]: dict(r) for r in con.execute("SELECT * FROM dersler WHERE proje=? AND durum='active' AND gecerli_son>? ORDER BY id", (self.proje, an or now()))}
        aranan = {t for t in _toks(kat(sorgu)) if len(t) >= HARF and not t.isdigit()} - YAYGIN
        satir = {k: v for k, v in satir.items() if len(aranan & set(_toks(kat(v["metin"])))) >= ORTAK}
        if not satir: return []
        puan = MemoryRecall._bm25(None, [{"id": k, "text": kat(v["metin"])} for k, v in satir.items()], kat(sorgu))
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
        k0 = d.ders_ekle(kart(), den(), "2026 yilinda 48213 kaydi kapandi", KN)
        t("R3 yalniz sayilar ortaksa 0, sozcukler ortaksa bulunur", d.getir("2026 butcesi 48213") == [] and [x["id"] for x in d.getir("48213 kaydi yilinda")] == [k0])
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
        t("R2 farkli sure RET, ayni sure ayni kimlik", "sure" in ret(d.ders_ekle, kart(), den(), M, KN, gun=1) and d.ders_ekle(kart(), den(), "kisa omurlu kural", KN, gun=7) == d.ders_ekle(kart(), den(), "kisa omurlu kural", KN, gun=7))
        t("K3 baska proje/SHA ayri kimlik", len({k1, DersDeposu(y, "o/b").ders_ekle(kart(), den(), M, KN), d.ders_ekle(kart(source_sha="b" * 40), den(), M, KN)}) == 3)
        once = ham("SELECT metin FROM dersler WHERE id=?", (k1,))
        t("H2e baska proje curutemez", ret(DersDeposu(y, "o/b").curut, k1, "yanlis") and k1 in [x["id"] for x in d.getir(Q)])
        d.curut(k1, "yedek adimi yanlis")
        t("H2f curutulmus -> donmez; neden kayitli", k1 not in [x["id"] for x in d.getir(Q)] and ham("SELECT neden FROM dersler WHERE id=?", (k1,)) == "yedek adimi yanlis")
        t("H2g curutulmus ders geri eklenemez, ikinci curutme RET", ret(d.ders_ekle, kart(), den(), M, KN) and ret(d.curut, k1, "yine"))
        kod = open(os.path.abspath(__file__), encoding="utf-8").read()
        t("H6 metin bayt ayni; kaynakta silme/metin guncelleme yok", ham("SELECT metin FROM dersler WHERE id=?", (k1,)) == once
          and not re.search("DEL" + r"ETE\s+FROM|SET[^\"]*\b" + "metin=", kod))
        k2 = [x["id"] for x in d.getir(Q)]
        t("B01 curutme ayni metnin baska SHA'li kopyasini da kapsar, yeni SHA ile geri gelmez", k2 == [] and ret(d.ders_ekle, kart(source_sha="c" * 40), den(), M, KN))
        t("B03 gorunmez farkla geri gelmez", all(ret(d.ders_ekle, kart(), den(), m, KN) for m in (M + " ", M.replace(" ", "  "), M.upper(), "\u200b" + M, M.replace("o", "o\u0301"))))
        t("R1 sondaki noktalama farkiyla geri gelmez; ic noktalama ayri kalir", all("curutulmus" in ret(d.ders_ekle, kart(), den(), M + e, KN) for e in (".", "!", " ...", "\u2026")) and kat("surum 3.1") != kat("surum 31"))
        t("B03 us/alt simge ve kesir sayiyla karismaz; \u00df = SS, tam genislik = dar", kat("2\u00b9\u2070 MiB") != kat("210 MiB") and kat("1\u00bd") != kat("11/2") != kat("11\u20442")
          and kat("\u00bd") == kat("1\u20442") and kat("1\u00bd") == kat("1 1\u20442") and kat("x\u2081") != kat("x1") and kat("Stra\u00dfe") == kat("STRASSE") and kat("\uff21\uff11") == kat("a1"))
        t("B01 baska projenin ayni dersi etkilenmez", len(DersDeposu(y, "o/b").getir(Q)) == 1
          and DersDeposu(y, "o/b").ders_ekle(kart(source_sha="c" * 40), den(), M, KN))
        gizli = ["GITHUB_" + "TOKEN=Zz9kedi123", "DB_" + "PASSWORD: Zz9kedi123", '{"pass' + 'word": "Zz9kedi123"}', "sk-" + "proj-Zz9kedi123", "github_" + "pat_Zz9kedi123",
                 "gho_" + "Zz9kedi123", "-----BEGIN RSA " + "PRIVATE KEY-----", "aws_secret_" + "access_key = Zz9kedi123"]
        h = [ret(d.ders_ekle, kart(), den(), "not " + v, KN) for v in gizli]
        t("B02 yaygin gizli deger yazimlari RET", all("gizli" in x and "Zz9kedi" not in x for x in h))
        t("B04 tarih-saat telefon sayilmaz, yanindaki telefon sayilir", d.ders_ekle(kart(), den(), "2026-12-28 10:15:30 kosusu dustu", "a.log:1 | 2026-12-28T10:15:30Z hata")
          and ret(d.ders_ekle, kart(), den(), "2026-12-28 10:15 05320001122 arandi", KN))
        i = [d.ders_ekle(kart(), den(), m, KN) for m in ("\u0130STEMC\u0130 BA\u011eLANTISI kapanir", "SINIR DE\u011eERLER\u0130 olculur", "k\u00e2\u011f\u0131t mek\u00e2n\u0131 secilir")]
        t("B06 Turkce buyuk harf, sapka ve NFD bulunur", [[x["id"] for x in d.getir(q)] for q in ("istemci ba\u011flant\u0131s\u0131", "s\u0131n\u0131r de\u011ferleri", unicodedata.normalize("NFD", "k\u00e2\u011f\u0131t mek\u00e2n\u0131"))] == [[x] for x in i])
        d.ders_ekle(kart(), den(), "kilit icin daha uzun sure bekle", KN)
        t("B07 yalniz yaygin sozcuk ortaksa 0", d.getir("dugun i\u00e7in daha guzel mekan") == [])
        k3 = d.ders_ekle(kart(), den(), "eski kural sonra yenilenir", KN); ham("UPDATE dersler SET gecerli_son='2000-01-01T00:00:00Z' WHERE id=?", (k3,))
        t("B09 suresi dolmus ders sessizce basarili sayilmaz", "suresi" in ret(d.ders_ekle, kart(), den(), "eski kural sonra yenilenir", KN))
        t("B11 bozuk an RET", all(ret(d.getir, Q, an=a) for a in (1798450000, "1798450000", "01.01.2027", "", 0)))
        e = os.path.join(g, "yabanci.sqlite3"); _ham(e, "CREATE TABLE x(a)"); _ham(e, "PRAGMA user_version=1")
        t("B12 sema surumu 1 olan yabanci DB acilmaz", "sema" in ret(DersDeposu, e, "o/a"))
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
