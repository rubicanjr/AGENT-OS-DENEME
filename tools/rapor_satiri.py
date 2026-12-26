#!/usr/bin/env python3
"""stdin'deki rapor baytlarindan `RAPOR: <sha256 ilk 16>` satirini yazar (stdlib-only; dosya, ag, surec yok)."""
import hashlib, sys


def satir(body):
    if not isinstance(body, bytes): raise TypeError("bytes gerekli")
    if not body: raise ValueError("bos rapor")
    return "RAPOR: " + hashlib.sha256(body).hexdigest()[:16]


def red(body, hata):
    try: satir(body)
    except hata: return True
    return False


def self_test():
    testler = [
        ("bilinen vektor sha256('abc')", satir(b"abc") == "RAPOR: ba7816bf8f01cfea"),
        ("tek bayt degisince kod degisir", satir(b"abc") != satir(b"abd")),
        ("CRLF ile LF ayni sayilmaz", satir(b"a\r\n") != satir(b"a\n")),
        ("bos girdi reddedilir", red(b"", ValueError)),
        ("metin girdi reddedilir", red("abc", TypeError)),
    ]
    for ad, ok in testler: print(("[OK] " if ok else "[FAIL] ") + ad)
    return 0 if all(ok for _, ok in testler) else 1


def main(argv):
    if argv == ["--self-test"]: return self_test()
    if argv:
        print("kullanim: rapor_satiri.py < rapor.md | --self-test", file=sys.stderr)
        return 2
    try: print(satir(sys.stdin.buffer.read()))
    except ValueError as e:
        print("HATA: " + str(e), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
