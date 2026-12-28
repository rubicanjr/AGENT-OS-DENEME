# D-909 BRIEF: `agentos-gate` yazan betik GitHub anahtarini yonlendirmeyle baska adrese gondermesin (yalniz DENEME deposu)

## AMAC
`scripts/github_app_check.py` App JWT'sini ve kurulum anahtarini duz `urlopen` ile gonderiyor. Yonlendirmede Python `Authorization` basligini baska sunucuya tasir, 301/302/303 alan POST'u sessizce GET'e cevirir. Gercek sizinti gorulmedi. Kaynak: D-908 incelemesi D-5.

## ROL
ARCHITECT + BUILDER: Devin. Bagimsiz inceleme: master'daki `review` workflow'u. Merge: operator.

## KAPSAM
- `NoRedirect`: hicbir yonlendirme izlenmez, istek hata verir.
- `Api`: sunucu sabit `https://api.github.com` (`host` parametresi kalkti), ortam vekili kapali, yol beyaz listeyle denetlenir, hata metninde sorgu ve hedef yok.
- `written`: check yazma yanitinda gecerli `id` yoksa ya da `conclusion`/`head_sha` eksik veya farkliysa FAIL.
- Self-test A20-A27; `scripts/office_verifier_d909.ps1` D-139 sablonunun kopyasi.

## KAPSAM DISI
Kapi kurallari, workflow'lar, anahtar duzeni, `review_runner.py` (D-908, PR #15).

## KABUL
`github_app_check.py --self-test` exit 0 (30 `[OK]`); ubuntu ve windows yesil. Merge sonrasi ilk `authoritative-gate` kosusu gercek App ile `agentos-gate` yazar; o zamana kadar NOT VERIFIED.

## RISKLER
- Depo adi degisirse GitHub 301 doner ve check yazilamaz: zorunlu kontrol eksik kalir, birlesme kapali olur. Kabul edilen, kapali tarafa dusen sonuc.
- PR'i olcen `agentos-gate` master'daki ESKI betikle yazilir.

## GERI ALMA
PR'in butun dosyalarini kapsayan revert PR'i. Kalici veri ve ayar degismez. Sizinti suphesinde App anahtarini operator yeniler.

## FULL_SECURE
Koddan ONCE bagimsiz on inceleme YAPILDI (28.12.2026, taban `96d9fd2`; dis model, iki bolum, kod yokken tasarim uzerinde). GitHub'da imzali bir artifact DEGIL: kaynagi BUILDER beyanidir [CAPABILITY_GAP: review_provenance].
- A1 (guvenlik) sha256 `cdd0969ed50a4a97d0b4527782d22052412905cc07bd5309000c4693eb92df9c`
- A2 (dogruluk, isletim) sha256 `d6d5c046df798ce317b0a6c46d3d3da5dfd28895ec90f0145c17dc5511d00067`

| Tehdit | Karar | Test |
|---|---|---|
| A1 T1 ortam vekili | KABUL | A26 |
| A1 T2, T3 (yuksek), A2 T4 sunucu adi hilesi, http istisnasi | KABUL, sunucu sabit | A24 |
| A1 T4, A2 T5 yol kacislari | KABUL, beyaz liste. `?` serbest: liste sorgusu kullanir | A23 |
| A1 T5 bos 200 yaniti | KISMEN: `id`, `conclusion`, `head_sha` zorunlu ve eslesmeli; `name` ve `app.id` denetlenmez | A27c |
| A1 T6 hata metni | KABUL | A20, A22, A27b |
| A1 T7, A2 T1, T6 (yuksek) uctan uca kosum | KABUL, gercek `Api` ve `main()` | A20-A27 |
| A2 T2 PATCH sessiz GET olur | RET: urllib PATCH'i izlemez; yine olculdu | A20, A22 |
| A2 T3 depo adi degisimi | KABUL edilen risk (RISKLER) | A27b |
| A2 T7 geri alma kapsami | KABUL (GERI ALMA) | yok |
