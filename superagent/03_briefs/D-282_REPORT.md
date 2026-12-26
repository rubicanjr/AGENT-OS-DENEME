# D-282 RAPOR — Actions provenance enforcement (v4 review-order fix)

Durum notu (2026-12-26): bu rapor `5ff4e48` tarihsel D-282 snapshot'idir; bagimsiz D-282 karari acilmadi ve icerik D-281 tek-PR kapsamina katildi. Guncel dosya/hash/test olcumleri `D-281_REPORT.md` dosyasindadir.

Hedef: korunan yola dokunan PR'lerde BUILDER'in ekledigi legacy `claude`/`deepseek`/`human` review kaydini yetersiz birakmak; yalniz D-281 provenance zincirinden gecen `github-actions` kaydini kabul etmek. Bu rapor bagimsiz inceleme sonucu UYDURMAZ.

## Dosya tablosu (satir / sha256-ilk16 / yol)
| satir | sha256 | yol |
|---|---|---|
| 70 | 91c49ada248d8c5e | .github/workflows/review.yml |
| 117 | b5ab853ddce02f21 | .github/workflows/verify.yml |
| 1519 | caf0b3d051f07c50 | scripts/review_runner.py |
| 849 | 26132ed50fee4f92 | scripts/review_provenance.py |
| 163 | d70ca4906ae6a4b7 | scripts/review_closing.py |
| 132 | 3a324ec216c57647 | scripts/review_provider_probe.py |
| 1071 | 62258e71b2d0b55f | scripts/ci_gate.py |
| 136 | 11bd224a38c21779 | scripts/review_bootstrap.py |
| 64 | bea94cf44c36584c | scripts/review_harness.py |
| 56 | ed7a7f205ab24524 | scripts/review_provenance_testkit.py |
| 91 | a65137c99470b0de | scripts/ci_verify.sh |
| 121 | 6bbddf18d78f2d5d | scripts/office_verifier_d281.ps1 |
| 121 | 1657775d58975869 | scripts/office_verifier_d282.ps1 |
| 12 | 3c285bb2eae993dc | superagent/00_charter/REVIEWER_REGISTRY.json |
| 80 | 9424d628b2567f40 | superagent/03_briefs/D-282_BRIEF.md |
| 52 | cf1cce14f10660c6 | superagent/03_briefs/D-282_allowlist.json |
| 61 | a4edb26ecc8cc12e | superagent/03_briefs/D-283_GATE_APP_TASLAK.md |
| 17 | c34af1e95a667c03 | superagent/04_docs_memory_context/qa_reports/D-282.json |
| 366 | d080bee12ae333a6 | superagent/00_charter/DECISION_LOG.md |

## Uygulanan degisiklik
1. `superagent/00_charter/REVIEWER_REGISTRY.json`: `github-actions.zorunlu=true`, `bootstrap_operator=rubicanjr`; legacy kimlikler hala defterde `kritik=true` ama korunan PR icin enforcement'ta yetersiz.
2. `scripts/ci_gate.py`: AP6/AP7 enforcement; AP8 registry invarianti; AP9 registry tamper; AP10-AP13 yalniz tek `harness_diff` icin operator GitHub approval bootstrap'i. Ek provenance hatasi, onaysizlik, registry gevsetme ve yetki/harness degisikligi onay yokken RED kalir.
3. `scripts/review_bootstrap.py`: reviews API olcumunu ayri stdlib modulde yapar; login karsilastirmasi `casefold` ile yapilir. API hatasi, DISMISSED, eski SHA, yazar veya baska kullanici onayi fail-closed'dur. v4 duzeltmesi: operatorun APPROVED/CHANGES_REQUESTED/DISMISSED kayitlari `(submitted_at, id)` ile siralanir; submitted_at ISO8601/Z ya da id int degilse FAIL. API donus sirasina guvenilmez.
4. `scripts/review_harness.py` tek ortak harness kaynagi: workflow, `scripts/review_*`, `ci_verify`, `ci_gate`, `ci_protected_paths`, `REVIEWER_REGISTRY`, verifier sablonu ve kok/charter yetki belgeleri. `DECISION_LOG.md` her PR'da append edildigi icin bilincli olarak harictir.
5. `scripts/review_runner.py` harness PR'inda erken donus yerine artifact/provenance uretir ve `harness=true` yazar; runner master'dan koştugu icin PR kodu calismaz. `review_provenance.py` bu isareti gercek diff ile karsilastirir.
6. `verify.yml` gate job'u trusted helper'lari master'dan kopyalar ve `pull-requests: read` alir. Operator onayindan sonra gate kendiliginden yeniden kosmaz; operator `gate` job'unu Re-run eder. Daha genis `pull_request_review` tetikleyicisi bilincli secilmedi.
7. D-281 v7.6.1 ucu merge edildi. Bu D-282 bundle'i/stack'i D-281 dosyalarini da icerir; D-281 ayrilmazsa gate icin allowlist bu yigilmis farki kapsar.

## Test ve mutasyon olcumleri (Linux, sahte fixture)
- `python3 scripts/ci_gate.py --self-test`: 119/119 PASS.
- `python3 scripts/review_provenance.py --self-test`: 144/144 PASS.
- `python3 scripts/review_runner.py --self-test`: 83/83 PASS; W6/W7 harness artifact zinciri ve erken-donus kaldirilmasini olcer.
- `python3 scripts/review_bootstrap.py --self-test`: 21/21 PASS; B17 casefold yazari, B18/B19 ters-karisik sira, B20 bozuk submitted_at, B21 bozuk id kontrolleri.
- `python3 scripts/review_harness.py --self-test`: 2/2 PASS; `python3 scripts/review_closing.py --self-test`: 6/6 PASS.
- AP10: gercek validate + gercek runner siniflandirmasi ile `ci_verify.sh` +1 satir ve operator onayi yok -> FAIL.
- AP11: ayni gercek uctan uca zincirde gecerli operator onayi -> PASS; review_check stub'i degildir, sahte GitHub API ile production `validate` kosar.
- AP12: `harness_diff` yaninda ek provenance hatasi varsa onay yeterli degil -> FAIL. AP13: registry `zorunlu=false` yapan PR + temiz AI kaydi + onay yok -> FAIL.
- Mutasyon olcumu: runner erken-fail, harness alani, ortak registry sinifi, bootstrap casefold, provenance harness kontrolu ve gate ek-hata mutantlarinin altisi da KILLED; v4 siralama/ISO/id mutantlari da KILLED (`/home/ubuntu/d282-v4-mutation.out`; bundle disi olcum dosyasi).
- Tam `scripts/ci_regression.txt`: 34/34 modul PASS. py_compile rc=0; `bash -n` rc=0; `git diff --check` rc=0.
- `ci_gate --base 56b7d3e`: rc=1; beklenen tek bloklayici `qa_reports/D-282-review.json` yok. Frozen/allowlist/protected-path olcumleri PASS.
- Bu VM'de `node` yok; paket kurma yasak oldugundan tam `bash scripts/ci_verify.sh` yerelde kosulmadi. Linux self-test/regresyon kismi yukarida olculdu.

## Threat model sonucu
1. Legacy self-record: enforcement merge sonrasi korunan PR'de kapanir.
2. Registry/protected-path/AGENTS/role/review harness degisikligi: Actions artifact'i tek basina yeterli degildir; sabit operatorun guncel head'e mekanik olculen GitHub APPROVED kaydi gerekir.
3. Artifact sahteciligi: D-281 zinciri daraltir; prompt injection, run/log silme ve empty-change shopping acik kalir.
4. Gate spoof: mevcut `verify.yml` `pull_request` ile PR workflow tanimini kullanir; PR gercek gate olcumu yapmadan ayni adli yesil `gate` uretebilir. `pull_request_target` default-branch tanimini kullanir ama ayni-ad check ambiguity'sini tek basina kapatmaz; resmi protected-branches belgesi ayni job adinin birden cok workflow'da ambiguous sonuc verdigini soyler. Org/enterprise required workflow en guclu secenek ama kisisel repo icin uygulanabilirlik UNVERIFIED. CODEOWNERS insan onayidir, mekanik kapatma degildir. `[CAPABILITY_GAP: gate_job_spoof]` acik.

## Gecis, geriye uyumluluk ve rollback
- Merge oncesi TRUST registry hala `zorunlu=false`; D-282 bootstrap olarak operator onayli gercek legacy review ile kapanabilir. Merge sonrasi legacy yeni korunan PR'de yetersizdir.
- Ilk D-282 PR'i bu yeni bootstrap'i kendisi kullanamaz; helper, registry alani ve `harness=true` ureten runner master'a ancak merge sonrasi girer. Bu ilk PR ya eski bagimsiz insan/operator review kaydiyla ya da operatorun branch-protection disinda birleştirme karariyla kapanir; ikinci yol kalici kural degildir.
- #118 (`968fe672`), #119 (`04eaf4bc`), #120 (`cb965341`) acikken enforcement merge edilirse eski legacy review kayitlari yeni korunan degisiklikte gecersiz olur; enforcement'tan once merge ya da D-281 Actions artifact zinciri gerekir. Harness-degistiren PR'lerde operator bootstrap review gerekir.
- Regresyon listesi kuculmesi ayri ci_gate regresyon denetimiyle hard-fail'dir; operator onayi bunu acmaz.
- Rollback: `zorunlu=false` revert PR'i. Actions workflow saglamsa rollback Actions provenance ile kapanabilir; workflow bozuksa gate fail-closed kalir, mekanik bypass yazilmaz.

## v4 curutme kapanislari ve bilincli gap'ler
H-1 kapatildi: review listesi sirasina guven yok; tum operator kararlari submitted_at+id ile siralanir. H-2/H-3 gevsetilmedi: 30 first-parent reuse ufku + ayni fingerprint kilidi ve 20 artifact-ureten run cap'i uzun PR'i kilitleyebilir; kurtarma yeni PR acmaktir (`[CAPABILITY_GAP: long_pr_review_lock]`). H-6 gevsetilmedi: 100 review kaydi bootstrap'i fail-closed kilitler; kurtarma yeni PR acmaktir (`[CAPABILITY_GAP: review_scan_availability]`). H-4 tasarım karari aynen kalir: regresyon listesi kuculmesi operator onayiyla acilmaz.

## Gercek GitHub kabul test plani (kosulmadi)
1. BUILDER'in ekledigi eski tip deepseek kaydi -> gate RED.
2. Guvenilir workflow artifact'i -> KABUL.
3. `verify.yml`'i degistirip sahte yesil `gate` ureten PR merge edilememeli; temizleme: PR kapanir/dal silinir.
4. PR dalindaki workflow'dan review environment secret'ina erisim reddedilir; deger hic yazilmaz.
Sonuclar UNVERIFIED.

## TRAP / durustluk
Test gevsetilmedi. `ci_gate.py` 1071/1075, `review_bootstrap.py` 136/140 (beyanli supersession 130->140), `review_harness.py` 64/70, `review_provenance_testkit.py` 56/60, `verify.yml` 117/125, `ci_verify.sh` 91/95. Gercek kaynak/secret/GitHub ayari kullanilmadi. Bagimsiz inceleme yapilmadi; sonuc uydurulmadi. Merge kullanicinindir.
