# D-905 BRIEF: inceleyici baglamina master kayit defteri (yalniz DENEME deposu)

## AMAC
Inceleyiciye `check_review` govdesi gosteriliyor, ama govdedeki `reg` degerinin kaynagi olan `REVIEWER_REGISTRY.json` gosterilmiyor. Inceleyici bu yuzden hangi reviewer'in zorunlu oldugunu bilmeden hukum veriyor (D-904 raporu, bulgu Y-1).

## ROL
ARCHITECT + BUILDER: Devin. Bagimsiz inceleme: master'daki `review` workflow'u.

## KAPSAM
- `scripts/review_runner.py` `gate_contract`: master calisma agacindaki defterin `reviewers` listesi sozlesmeye eklenir. Kapi defteri kabul etmeyecekse inceleme FAIL olur.
- Self-test V13b: defter sozlesmede; defter yok, bozuk, version!=1 ya da listesizse hata (kapinin kuraliyla ayni).
- `scripts/office_verifier_d905.ps1`: D-139 sablonunun kopyasi.

## KAPSAM DISI
Kapi kurallari, kayit defterinin icerigi ve workflow'lar degismez. Inceleyiciye hukum yonlendirmesi eklenmez; yalniz defterin kendisi verilir.

## KABUL
- `review_runner.py --self-test` tum kontroller [OK]; ubuntu ve windows yesil.

## RISKLER
- Sozlesme metni uzar (13,6 KB; self-test siniri 16 KB).
- Bu PR'i inceleyen surum master'daki ESKI runner'dir; duzeltme kendi incelemesinde etkili olmaz.
- `review_runner.py` inceleme sisteminin parcasidir; kapi operator GitHub onayi ister.

## FULL_SECURE
Uygulamadan once bagimsiz review YAPILMADI.
