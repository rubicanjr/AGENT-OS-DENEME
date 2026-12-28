# D-909 REPORT

- builder: devin
- Degisen kod: `scripts/github_app_check.py` (304 -> 412 satir). Verifier D-139 sablonundan uretildi.
- Self-test: `python3 scripts/github_app_check.py --self-test` exit 0, 30 `[OK]` (once 20). Onceki 20 testin kosulu degismedi; sahte API yazma yaniti gercegi gibi gonderilen alanlari da dondurur (eksik alan artik FAIL).
- Bozma denemeleri (yerel): eski istek davranisi, duz `urlopen`, `NoRedirect` yok, vekil acik, yol denetimi yok, sorgu metinde, yanit denetimi yok, `id` denetimi yok. Sekizinde de self-test kirmizi; ikisi ("eski istek davranisi", "`id` denetimi yok") ayrica istisnayla durdu.
- Koddan once bagimsiz on inceleme YAPILDI; sonuclar ve kararlar brief'te. Imzali artifact degil.
- Gercek GitHub App ile kosum NOT VERIFIED (merge sonrasi). Self-test yalniz ubuntu job'unda kosar; Windows job'u bu betigi calistirmaz.
- Imzali inceleme: `e3cdcbb`, kosu 52299593282, yuksek 0 orta 3 dusuk 5; rapor bayt bayt `D-909_INDEPENDENT_REVIEW.md`. Sonrasinda yalniz kapanis yollari degisti.
- TRAP raporu: kapi kurallari, korunan yol ve regresyon listeleri degismedi.

## Imzali inceleme bulgulari
Rapor O-1, O-2, O-3 icin kanit ya da duzeltme olmadan merge etmeyin diyor; kanitlar asagida, merge karari operatorun.

| Bulgu | Hukum ve kanit | Kalan risk / takip |
|---|---|---|
| O-1 verifier self-test'i olcmuyor | REDDEDILDI. `scripts/ci_verify.sh:44` kosar; ubuntu is 161732818562 gunlugu: `github_app_check --self-test (SELFTEST PASS (30/30))` | Verifier tek basina kanit sayilmaz. Windows'ta kosmaz (`/dev/stdin`) |
| O-2 `limits`/`tests` eksikse bos gecer | KISMEN DOGRU (koddan). Bos ya da yalniz ozel `tests`'i `ci_gate.py` reddeder (G89, G91). `limits` yoklugunu ne verifier ne kapi yakalar | Bu PR'da `limits` dolu. ACIK, D-139 sablonu, D-908 O-1 ile ayni karar |
| O-3 DECISION_LOG kapsami | REDDEDILDI. `ci_gate.py:241-242` yalniz eklemeyi kapanis sayar; G18 ve G35 eski satirin yeniden yazilmasini reddeder | Yok |
| D-1 `-TestDir` harf duyarsiz | DOGRU (koddan), yalniz test modu | ACIK, sablon |
| D-2 `name`/`app.id` denetlenmez | DOGRU, brief'te beyanli. Sunucu sabit, yonlendirme ve vekil kapali | ACIK, dusuk |
| D-3 `Api.HOST` atanabilir | DOGRU. Surec ici kod gerektirir; o kod anahtari zaten okur | ACIK, dusuk |
| D-4 DryRun yorumu | DOGRU, yalniz yorum | ACIK, sablon |
| D-5 `verify.jsonl` unfrozen'da yok | REDDEDILDI. `ci_gate.py:185-186` kapanis yolu sayar | Yok |
