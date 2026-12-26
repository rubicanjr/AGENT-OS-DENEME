# D-904 BRIEF: rapor onay satirini hesaplayan yardimci (yalniz DENEME deposu)

## AMAC
Operator onayinda kullanilan `RAPOR: <sha256 ilk 16>` satirini rapor baytlarindan hesaplayan kucuk bir betik.
PR'in asil amaci: guvenilir master workflow'unun urettigi gecerli inceleme raporunun kabulunu gercek GitHub'da olcmek.

## ROL
ARCHITECT + BUILDER: Devin. Bagimsiz inceleme: `review` workflow'u. Merge edilmeyecek.

## KAPSAM
- `tools/rapor_satiri.py` (yeni): stdin -> tek satir. Dosya acmaz, aga cikmaz, surec baslatmaz.
- `scripts/ci_regression.txt`: yalniz `rapor_satiri 5` satiri eklenir.
- `scripts/office_verifier_d904.ps1`: D-139 sablonunun bayt-esit kopyasi (yalniz karar numarasi farkli).

## KAPSAM DISI
Kapinin kendisi (`ci_gate.py`, `review_*.py`, workflow'lar) degismez. Betigi hicbir kapi cagirmaz; onay dogrulamasi master'daki kodda kalir.

## KABUL
- Self-test 5/5, bos ve metin girdi reddedilir.
- ubuntu ve windows yesil.

## RISKLER
Betik yalniz kolayliktir: ciktisi onay yerine gecmez. Kapi, kodu artifact raporundan kendisi hesaplar.

## FULL_SECURE
Uygulamadan once bagimsiz review YAPILMADI (deneme deposu, merge edilmeyecek).
