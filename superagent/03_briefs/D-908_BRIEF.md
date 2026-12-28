# D-908 BRIEF: onceki inceleme raporunu indirirken GitHub token'i baska sunucuya gitmesin (yalniz DENEME deposu)

## AMAC
Ayni PR ikinci kez incelenirken `review` isi onceki artifact'i indiremeyip duruyor (kosu 52263913481, `HTTPError`). GitHub artifact zip'ini depolama sunucusuna yonlendiriyor; `api_bytes` `Authorization` basligini oraya da tasiyor, depolama 401 donuyor.

## ROL
ARCHITECT + BUILDER: Devin. Bagimsiz inceleme: master'daki `review` workflow'u. Merge: operator.

## KAPSAM
- `scripts/review_runner.py`: `DropAuthRedirect` baska sunucuya yonlenirken `Authorization` basligini kaldirir, https'ten http'ye dususu reddeder. `api_bytes` ve `api_json` bunu kullanir (ilk inceleme Y-1).
- Self-test V13c: baska sunucuda token yok, ayni sunucuda var, https dusurulemez.
- `scripts/office_verifier_d908.ps1`: D-139 sablonunun kopyasi.

## KAPSAM DISI
Kapi kurallari, artifact dogrulamasi (digest, provenance) ve workflow'lar degismez.

## KABUL
`review_runner.py --self-test` exit 0; ubuntu ve windows yesil. Merge sonrasi #11'in yeniden incelenmesi onceki artifact'i indirebilir.

## RISKLER
- Bu is D-907'nin (PR #12, `f097b99`) tam duzeltmesidir. #12'nin imzali incelemesi YUKSEK 1 (Y-1: `api_json` acik), ORTA 2, DUSUK 3 verdi ve "merge etmeyin" dedi (kosu 52267063743, artifact 18038557797). #12'ye push edilseydi eski runner onceki artifact'i indiremeyip dururdu; ayri PR'in nedeni budur, olumsuz raporun yerine gecmez.
- Bu PR'i inceleyen surum yine master'daki ESKI runner'dir; ayni PR'in ikinci incelemesi durur.
- `scripts/github_app_check.py` ayni deseni tasiyor; kapsam disi, D-281'e devredildi.

## FULL_SECURE
Uygulamadan once bagimsiz review YAPILMADI.
