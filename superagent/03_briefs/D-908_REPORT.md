# D-908 REPORT

- builder: devin
- Degisen kod: `scripts/review_runner.py` (`DropAuthRedirect`, `api_bytes`, `api_json`, V13c). Duzeltme yerel D-281 `6093f3f`'ten tasindi. Verifier D-139 sablonundan uretildi.
- Self-test: `python3 scripts/review_runner.py --self-test` exit 0, 87 `[OK]`. Eski yonlendirme davranisina donulunce V13c kirmizi.
- Gercek indirme: #11'in onceki artifact'i (18031845671) duzeltilmis `api_bytes` ile 16469 bayt indi, digest eslesti; ayni depolama adresi sahte `Authorization` ile 401 dondu. Actions token ile indirme NOT VERIFIED.
- Uygulama oncesi bagimsiz review YAPILMADI; FULL_SECURE TAMAMLANMADI. Operator sinirli kabulu: 2026-12-28, yalniz PR #15 / `fd8f4a1`, tek sefer, ana depo haric, emsal degil.
- Windows yalniz CI job'unda olculur.
- TRAP raporu: kapi kurallari, korunan yol ve regresyon listeleri degismedi.
- Imzali inceleme `fd8f4a1`: yuksek 0, orta 1, dusuk 5. Kapsam: 4 yol, tek parca; runner dosyasinin yalniz diff'i, importlari ve imzalari okundu, kod calistirilmadi. Kapanis yollari incelenmedi.

## Bulgu degerlendirmesi

| Bulgu | Hukum ve kanit | Kalan risk / takip |
|---|---|---|
| O-1 bos `tests` | KISMEN DOGRU. PS verifier `tests: []` ile PASS verir (E2 testi E1, Windows kosusu 52280884933). `ci_gate.py` bos (G89) ve yalniz ozel (G91) listeyi reddeder, 122/122 iki isletim sistemi. PS'de yalniz ozel liste koddan cikarim, olculmedi | Yerel verifier tek basina kanit sayilmaz. ACIK: D-139 sablonu, ayri karar |
| D-1 `-TestDir` harf duyarsiz | DOGRU (koddan). Yalniz test modu; Windows'ta E9 repo disini reddeder | Harf duyarli diskte kardes dizin. ACIK, sablon karari |
| D-2 TestDir limit yollari | DOGRU (koddan). Limitler repo kokunden olculur | Olcum dogrulugu, guvenlik degil. ACIK, sablon karari |
| D-3 `total = 87` | REDDEDILDI. Gercek `[OK]` sayisi 87. Master'da 86 satir varken 87 yaziyordu; V13c farki kapatti | Sayac elle; hukum `failures`'a bagli |
| D-4 `root` parametresi | DOGRU, bugun istismar yok: V13c disinda cagiran `root` vermez | Gelecekteki cagiran. ACIK, D-281 host kisiti |
| D-5 `github_app_check.py:46` | DOGRU, olculdu: duz `urlopen`; App JWT ve kurulum token'i tasir | ACIK, D-281 ONCELIKLI |
| #12 Y-1 | KAPANDI: `api_json`, V13c | Yok |
| #12 O-1 | KISMEN: `tests` listesinde `review_runner` yok; Ubuntu CI kosar, Windows CI kosmaz | ACIK, sablon karari |
| #12 O-2 | DOGRU: `unfreeze_scope` mekanik olculmez | Insan incelemesi. ACIK, D-281 |
| #12 D-1 / D-3 | D-4 ve D-3 ile ayni | Ustteki gibi |
| #12 D-2 | DOGRU: `ReviewError` nedeni loglanmaz, akis yine durur | Teshis zayif. ACIK, D-281 |
