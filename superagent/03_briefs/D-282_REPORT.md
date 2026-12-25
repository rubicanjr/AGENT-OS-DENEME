# D-282 RAPOR — Actions provenance enforcement

Hedef: korunan yola dokunan PR'lerde BUILDER'in ekledigi legacy `claude`/`deepseek`/`human` review kaydini yetersiz birakmak; yalniz D-281 provenance zincirinden gecen `github-actions` kaydini kabul etmek. Bu rapor bagimsiz inceleme sonucu UYDURMAZ.

## Dosya tablosu (satir / sha256-ilk16 / yol)
| satir | sha256 | yol |
|---|---|---|
| 70 | 91c49ada248d8c5e | .github/workflows/review.yml |
| 115 | e47edb2c2ecde3a1 | .github/workflows/verify.yml |
| 1518 | 0731adf1576114e3 | scripts/review_runner.py |
| 841 | 9f9b27c77d3d74dd | scripts/review_provenance.py |
| 163 | d70ca4906ae6a4b7 | scripts/review_closing.py |
| 132 | 3a324ec216c57647 | scripts/review_provider_probe.py |
| 1074 | bbb43672fb926394 | scripts/ci_gate.py |
| 89 | 65abb82dd5986f98 | scripts/ci_verify.sh |
| 121 | 6bbddf18d78f2d5d | scripts/office_verifier_d281.ps1 |
| 121 | 1657775d58975869 | scripts/office_verifier_d282.ps1 |
| 12 | dd252ed37f6d82e0 | superagent/00_charter/REVIEWER_REGISTRY.json |
| 74 | 9b47c143615b7446 | superagent/03_briefs/D-282_BRIEF.md |
| 45 | 26bc28fc0c93e907 | superagent/03_briefs/D-282_allowlist.json |
| 17 | 0e365cc86d1b3a23 | superagent/04_docs_memory_context/qa_reports/D-282.json |
| 366 | d4b4e293457fb15a | superagent/00_charter/DECISION_LOG.md |

## Uygulanan degisiklik
1. `superagent/00_charter/REVIEWER_REGISTRY.json`: `github-actions.zorunlu=true`; legacy kimlikler hala defterde `kritik=true` ama korunan PR icin enforcement'ta yetersiz.
2. `scripts/ci_gate.py`: AP6/AP7 testleri enforcement anlamini olcer; AP8 production registry invarianti; AP9 PR icinde registry gevsetmenin TRUST registry uzerindeki enforcement'i kapatamadigini olcer.
3. D-281 v7.6.1 ucu merge edildi. Bu D-282 bundle'i/stack'i D-281 dosyalarini da icerir; D-281 ayrilmazsa gate icin allowlist bu yigilmis farki kapsar.

## Test ve mutasyon olcumleri (Linux, sahte fixture)
- `python3 scripts/ci_gate.py --self-test`: 115/115 PASS.
- AP6: zorunlu registry fixture'inda BUILDER'in ekledigi claude/deepseek/human kaydi korunan PR'i geciremedi.
- AP7: `github-actions` + enjekte provenance OK -> PASS.
- AP9: PR icinde registry `zorunlu=false` yapilinca bile TRUST registry nedeniyle deepseek kaydi `Actions-provenance zorunlu` nedeniyle FAIL.
- Mutasyon olcumu (`/home/ubuntu/d282-mutation.out`): baseline rc=0 `SELFTEST PASS (115/115)`; registry `zorunlu=false` mutant rc=1 `SELFTEST FAIL (114/115)`; enforcement kosulu kapali mutant rc=1 `SELFTEST FAIL (113/115)`.
- `python3 scripts/review_provenance.py --self-test`: 139/139 PASS; runner 81/81; closing 6/6; py_compile rc=0.
- Tam `scripts/ci_regression.txt`: 34/34 modul PASS.
- `ci_gate --base 56b7d3e`: rc=1; beklenen bloklayici `qa_reports/D-282-review.json` yok. Frozen/allowlist/protected-path olcumleri PASS.

## Threat model sonucu
1. Legacy self-record: enforcement merge sonrasi korunan PR'de kapanir.
2. Registry tamper: PR icindeki degisiklik enforcement'i etkilemez; yalniz merge sonrasi gelecegi etkiler.
3. Artifact sahteciligi: D-281 zinciri daraltir; prompt injection, run/log silme ve empty-change shopping acik kalir.
4. Gate spoof: mevcut `verify.yml` `pull_request` ile PR workflow tanimini kullanir; PR gercek gate olcumu yapmadan ayni adli yesil `gate` uretebilir. `pull_request_target` default-branch tanimini kullanir ama ayni-ad check ambiguity'sini tek basina kapatmaz; resmi protected-branches belgesi ayni job adinin birden cok workflow'da ambiguous sonuc verdigini soyler. Org/enterprise required workflow en guclu secenek ama kisisel repo icin uygulanabilirlik UNVERIFIED. CODEOWNERS insan onayidir, mekanik kapatma degildir. `[CAPABILITY_GAP: gate_job_spoof]` acik.

## Gecis, geriye uyumluluk ve rollback
- Merge oncesi TRUST registry hala `zorunlu=false`; D-282 bootstrap olarak operator onayli gercek legacy review ile kapanabilir. Merge sonrasi legacy yeni korunan PR'de yetersizdir.
- #118 (`968fe672`), #119 (`04eaf4bc`), #120 (`cb965341`) acikken enforcement merge edilirse eski legacy review kayitlari yeni korunan degisiklikte gecersiz olur; enforcement'tan once merge ya da D-281 Actions artifact zinciri gerekir. Harness-degistiren PR'lerde operator bootstrap review gerekir.
- Rollback: `zorunlu=false` revert PR'i. Actions workflow saglamsa rollback Actions provenance ile kapanabilir; workflow bozuksa gate fail-closed kalir, mekanik bypass yazilmaz.

## Gercek GitHub kabul test plani (kosulmadi)
1. BUILDER'in ekledigi eski tip deepseek kaydi -> gate RED.
2. Guvenilir workflow artifact'i -> KABUL.
3. `verify.yml`'i degistirip sahte yesil `gate` ureten PR merge edilememeli; temizleme: PR kapanir/dal silinir.
4. PR dalindaki workflow'dan review environment secret'ina erisim reddedilir; deger hic yazilmaz.
Sonuclar UNVERIFIED.

## TRAP / durustluk
Test gevsetilmedi. `ci_gate.py` limiti 1074/1075, pay 1. Gercek kaynak/secret/GitHub ayari kullanilmadi. Bagimsiz inceleme yapilmadi; sonuc uydurulmadi. Merge kullanicinindir.
