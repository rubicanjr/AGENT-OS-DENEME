# D-907 BRIEF: onceki inceleme raporunu indirirken GitHub token'i baska sunucuya gitmesin (yalniz DENEME deposu)

## AMAC
Ayni PR ikinci kez incelenirken `review` isi onceki artifact'i indiremeyip duruyor (kosu 52263913481, `HTTPError`). GitHub artifact zip'ini depolama sunucusuna yonlendiriyor; `api_bytes` `Authorization` basligini oraya da tasiyor, depolama 401 donuyor.

## ROL
ARCHITECT + BUILDER: Devin. Bagimsiz inceleme: master'daki `review` workflow'u. Merge: operator.

## KAPSAM
- `scripts/review_runner.py`: `DropAuthRedirect` baska sunucuya yonlenirken `Authorization` basligini kaldirir, https'ten http'ye dususu reddeder. `api_bytes` bunu kullanir.
- Self-test V13c: baska sunucuda token yok, ayni sunucuda var, https dusurulemez.
- `scripts/office_verifier_d907.ps1`: D-139 sablonunun kopyasi.

## KAPSAM DISI
Kapi kurallari, artifact dogrulamasi (digest, provenance) ve workflow'lar degismez.

## KABUL
`review_runner.py --self-test` exit 0; ubuntu ve windows yesil. Merge sonrasi #11'in yeniden incelenmesi onceki artifact'i indirebilir.

## RISKLER
Bu PR'i inceleyen surum master'daki ESKI runner'dir; ayni PR'da ilk inceleme basarili olduktan sonraki inceleme yine durur.

## FULL_SECURE
Uygulamadan once bagimsiz review YAPILMADI.
