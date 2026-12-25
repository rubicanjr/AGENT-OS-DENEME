#!/usr/bin/env python3
"""D-281 v7.2 mutasyon + once-FAIL olcumleri. Kullanim: python3 scripts/review_v72_mutasyon.py
Mutasyonlar: urun kodunun bozulmus kopyalari self-test'e sokulur; beklenen FAIL'ler yakalanmali."""
import os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def run_selftest(path, cwd):
    p = subprocess.run([sys.executable, path, "--self-test"], cwd=cwd, capture_output=True, timeout=600)
    out = p.stdout.decode("utf-8", "replace")
    return out

def mutate(src, eski, yeni):
    assert eski in src, "mutasyon hedefi yok: " + eski[:60]
    return src.replace(eski, yeni, 1)

def main():
    tmp = tempfile.mkdtemp(prefix="v72mut_")
    sonuclar = []
    runner_src = open(os.path.join(ROOT, "scripts/review_runner.py"), encoding="utf-8").read()
    prov_src = open(os.path.join(ROOT, "scripts/review_provenance.py"), encoding="utf-8").read()

    mutasyonlar = [
        ("M1 harness_error hep None donerse W1/W2/W4 yakalamali", "runner",
         ("    for f in files:\n        if f.startswith(WORKFLOW_PREFIX) or f in HARNESS_EXACT:",
          "    for f in []:\n        if f.startswith(WORKFLOW_PREFIX) or f in HARNESS_EXACT:"),
         ["W1", "W2"]),
        ("M2 failover tek saglayiciya indirgenirse F1 yakalamali", "runner",
         ("    if len(providers) == 1:",
          "    if True or len(providers) == 1:"),
         ["F1"]),
        ("M3 anahtar karistirma (birincil anahtar her yere) F2 yakalamali", "runner",
         ("                got = call_reviewer(url, keyx, payload_for(model),",
          "                got = call_reviewer(url, providers[0][1], payload_for(model),"),
         ["F2"]),
        ("M4 validator workflow kontrolu kaldirilirsa N25 yakalamali", "prov",
         ('            if wf_block: err(errors, "harness_diff"',
          '            if False and wf_block: err(errors, "harness_diff"'),
         ["N25"]),
        ("M5 validator regresyon kontrolu kaldirilirsa N26/N27 yakalamali", "prov",
         ('            if reg_blocked: err(errors, "regression_diff"',
          '            if False and reg_blocked: err(errors, "regression_diff"'),
         ["N26", "N27"]),
        ("M6 401/402/403 kapatma kaldirilirsa F3 yakalamali", "runner",
         ('                if str(x) in ("quota_exhausted", "http_401", "http_402", "http_403"):',
          '                if False and str(x) in ("quota_exhausted", "http_401", "http_402", "http_403"):'),
         ["F3"]),
    ]
    for ad, hedef, (eski, yeni), beklenen in mutasyonlar:
        src = runner_src if hedef == "runner" else prov_src
        modul = "review_runner.py" if hedef == "runner" else "review_provenance.py"
        try:
            bozuk = mutate(src, eski, yeni)
        except AssertionError as x:
            sonuclar.append((ad, "MUTASYON-UYGULANAMADI", [])); continue
        kopya = os.path.join(tmp, modul)
        open(kopya, "w", encoding="utf-8").write(bozuk)
        out = run_selftest(kopya, ROOT)
        fail_satirlar = [l for l in out.splitlines() if l.startswith("[FAIL]")]
        yakalanan = [b for b in beklenen if any(b in l for l in fail_satirlar)]
        durum = "YAKALANDI" if len(yakalanan) == len(beklenen) else "KACIRILDI(beklenen=%s fail=%d)" % (beklenen, len(fail_satirlar))
        sonuclar.append((ad, durum, yakalanan))
        os.remove(kopya)
    for ad, durum, yak in sonuclar:
        print("[%s] %s -> %s" % ("OK" if durum == "YAKALANDI" else "FAIL", ad, durum))
    kacak = sum(1 for _, d, _ in sonuclar if d != "YAKALANDI")
    print("MUTASYON %s (%d/%d yakalandi)" % ("PASS" if kacak == 0 else "FAIL", len(sonuclar) - kacak, len(sonuclar)))
    shutil.rmtree(tmp, ignore_errors=True)
    return 1 if kacak else 0

if __name__ == "__main__":
    sys.exit(main())
