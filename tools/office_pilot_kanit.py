"""D-285: genel gorev ozetindeki KANIT satirlarini kaynak commit'teki dosyayla karsilastirir. Salt okunur; ag ve yazma yok."""
import os
import re
import subprocess
import time
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHA = re.compile(r"[0-9a-f]{40}")
ADAY = re.compile(r"(?:[^\W\d_][.)]|[^\w\[]*(?:\d+[.)])?[^\w\[]*\[x\])?[\W\d_]*KAN[I\u0130\u0131]T[\W\d_]*?:", re.IGNORECASE)  # her onek, harf ve numara varyanti; dusen satir eksik denetimi tam gosterirdi
BELIRTEC = re.compile(r"KAN[I\u0130\u0131]T[\W\d_]*?:", re.IGNORECASE)
KONUM = re.compile(r":\s*[0-9]{1,7}\s*\\?\|")
HUCRE = re.compile(r"(?:\\.|[^|\\])*\|?")  # Markdown'da \| hucreyi bitirmez
SATIR = re.compile(r"KANIT: ([^:|]{1,240}):([0-9]{1,7}) \| (.{1,1000})")
AZAMI_SATIR, AZAMI_BAYT, AZAMI_TOPLAM, AZAMI_SURE, ASGARI_ALINTI = 40, 1 << 20, 8 << 20, 5.0, 12
SABIT = ("--no-pager", "--literal-pathspecs", "-c", "protocol.allow=never", "-c", "core.fsmonitor=false")


class Okunamadi(Exception):
    pass


def ortam():
    temiz = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    return dict(temiz, GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="none", GIT_TERMINAL_PROMPT="0", GIT_NO_REPLACE_OBJECTS="1", GIT_OPTIONAL_LOCKS="0")


def git(kok, bitis, *args, girdi=b""):
    kalan = bitis - time.monotonic()
    if kalan <= 0:
        raise Okunamadi
    return subprocess.run(["git", *SABIT, *args], cwd=str(kok), env=ortam(), input=girdi, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, timeout=kalan)


def yol_uygun(yol):
    parca = yol.split("/")
    return (yol.isprintable() and "\\" not in yol and yol[0] != "-" and yol == yol.strip()
            and not any(p in ("", ".", "..") or p.casefold() == ".git" for p in parca))


def girdiler(kok, bitis, sha, yollar):
    """yol -> (nesne kimligi, boyut); yalniz duz dosyalar."""
    r = git(kok, bitis, "ls-tree", "-l", "-z", "--full-tree", sha, "--", *yollar)
    if r.returncode:
        raise Okunamadi
    sonuc = {}
    for kayit in r.stdout.split(b"\0")[:-1]:
        bas, yol = kayit.split(b"\t", 1)
        kip, tur, oid, boyut = bas.split()
        if kip in (b"100644", b"100755") and tur == b"blob":
            sonuc[yol.decode("utf8", "replace")] = (oid, int(boyut))
    return sonuc


def icerik(kok, bitis, kimlikler):
    """nesne kimligi -> satirlar. Yol yeniden cozulmez."""
    if not kimlikler:
        return {}
    r = git(kok, bitis, "cat-file", "--batch", girdi=b"".join(k + b"\n" for k in kimlikler))
    if r.returncode:
        raise Okunamadi
    veri, sonuc = r.stdout, {}
    for kimlik in kimlikler:
        bas, _, veri = veri.partition(b"\n")
        alan = bas.split()
        if len(alan) != 3 or alan[:2] != [kimlik, b"blob"]:
            raise Okunamadi
        boy = int(alan[2])
        satirlar = veri[:boy].split(b"\n")
        sonuc[kimlik] = satirlar[:-1] if satirlar[-1] == b"" else satirlar
        veri = veri[boy + 1:]
    return sonuc


def aday_mi(satir):
    satir = unicodedata.normalize("NFKC", satir).lstrip()
    # satir ortasinda yalniz alinti bicimli olan; duz cumle ve baska tablo hucresindeki konum sayilmaz
    if ADAY.match(satir):
        return True
    son = 0
    for b in BELIRTEC.finditer(satir):
        if b.end() >= son:  # ayni hucre bir kez taranir: sure dogrusal kalir
            son = HUCRE.match(satir, b.end()).end()
            if KONUM.search(satir, b.end(), son):
                return True
    return False


def ayikla(satir):
    """(yol, no, alinti) ya da kapali listeden neden."""
    m = SATIR.fullmatch(satir)
    if not m or "\ufffd" in satir:
        return "bicim"
    yol, no, alinti = m[1], int(m[2]), m[3].strip()
    if not yol_uygun(yol):
        return "yol"
    return yol, no, alinti


def karsilastir(oge, dosya, metin):
    yol, no, alinti = oge
    if yol not in dosya:
        return "dosya_yok"
    kimlik, boyut = dosya[yol]
    if boyut > AZAMI_BAYT:
        return "dosya_buyuk"
    if not 1 <= no <= len(metin[kimlik]):
        return "satir_yok"
    if alinti not in metin[kimlik][no - 1].decode("utf8", "replace"):
        return "alinti_farkli"
    return "alinti_kisa" if len("".join(alinti.split())) < ASGARI_ALINTI else None


def olc(ozet, sha, kok):
    adaylar = [s for s in ozet.split("\n") if aday_mi(s)]
    if not adaylar:
        return "kanit_yok", 0, []
    if len(adaylar) > AZAMI_SATIR:
        return "sinir_asildi", 0, []
    if not isinstance(sha, str) or not SHA.fullmatch(sha):
        return "kaynak_yok", 0, []
    bitis = time.monotonic() + AZAMI_SURE
    tur = git(kok, bitis, "cat-file", "-t", sha)
    if tur.returncode or tur.stdout.strip() != b"commit":
        depo = git(kok, bitis, "rev-parse", "--git-dir")
        return "okunamadi" if depo.returncode else "kaynak_yok", 0, []
    ogeler = [ayikla(s) for s in adaylar]
    yollar = sorted({o[0] for o in ogeler if isinstance(o, tuple)})
    dosya = girdiler(kok, bitis, sha, yollar) if yollar else {}
    okunacak = {k: boyut for k, boyut in dosya.values() if boyut <= AZAMI_BAYT}
    if sum(okunacak.values()) > AZAMI_TOPLAM:
        return "sinir_asildi", 0, []
    metin = icerik(kok, bitis, sorted(okunacak))
    nedenler = [karsilastir(o, dosya, metin) if isinstance(o, tuple) else o for o in ogeler]
    yerler = {}
    for oge, neden in zip(ogeler, nedenler):
        if isinstance(oge, tuple):
            yerler.setdefault(oge[:2], set()).add(neden in (None, "alinti_kisa"))
    hatali, gorulen = [], set()
    for sira, (oge, neden) in enumerate(zip(ogeler, nedenler), 1):
        if isinstance(oge, tuple):
            if len(yerler[oge[:2]]) == 2:  # ayni satira biri dogru biri yanlis alinti: sonuc siraya bagli olmasin, hicbiri sayilmaz
                neden = "celiski"
            elif neden != "alinti_kisa":
                neden = "tekrar" if oge[:2] in gorulen else neden
                gorulen.add(oge[:2])
        if neden:
            hatali.append({"sira": sira, "neden": neden})
    return "denetlendi", len(adaylar), hatali


def denetle(ozet, sha, kok=ROOT):
    try:
        durum, toplam, hatali = olc(ozet, sha, kok)
    except Exception:  # denetim, dogrulanmis ozetin gosterilmesini asla engellemez; neden disari yazilmaz
        durum, toplam, hatali = "okunamadi", 0, []
    return {"durum": durum, "toplam": toplam, "eslesen": toplam - len(hatali), "hatali": hatali}
