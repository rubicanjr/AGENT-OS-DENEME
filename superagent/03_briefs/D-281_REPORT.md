# D-281 RAPOR — birleşik review provenance + enforcement

Hedef: guvenilir master `review` workflow'unda uretilen bagimsiz review artifact'inin provenance'ini mekanik dogrulamak ve korunan yolda buna ek olarak operatorun guncel-head GitHub onayini zorunlu kilmak. Bu rapor bagimsiz inceleme sonucu UYDURMAZ.

## Guncel bagimsiz inceleme durumu
Koordinatorun ilettigi DeepSeek sonucu eski `32773bf` icin yuksek 2, orta 4, dusuk 3 idi. Birlesik `9e7f91a` sonrasi koordinator ve 911e curutmesi onaysiz gecis bulamadi; bu metin resmi review kaydi degildir. `qa_reports/D-281-review.json` bilincli yazilmadi. DeepSeek/bagimsiz incelemeyi koordinator kosacak.

## Dosya tablosu (satir / sha256-ilk16 / yol)
| satir | sha256 | yol |
|---|---|---|
| 70 | 91c49ada248d8c5e | .github/workflows/review.yml |
| 117 | b5ab853ddce02f21 | .github/workflows/verify.yml |
| 1073 | 73c55b44e95f6398 | scripts/ci_gate.py |
| 91 | a65137c99470b0de | scripts/ci_verify.sh |
| 121 | 6bbddf18d78f2d5d | scripts/office_verifier_d281.ps1 |
| 121 | 1657775d58975869 | scripts/office_verifier_d282.ps1 |
| 136 | 11bd224a38c21779 | scripts/review_bootstrap.py |
| 163 | d70ca4906ae6a4b7 | scripts/review_closing.py |
| 64 | bea94cf44c36584c | scripts/review_harness.py |
| 849 | 26132ed50fee4f92 | scripts/review_provenance.py |
| 56 | bacb93a310a0c553 | scripts/review_provenance_testkit.py |
| 136 | 76e3a96c4966dbb9 | scripts/review_provider_probe.py |
| 1519 | caf0b3d051f07c50 | scripts/review_runner.py |
| 365 | 2cd995678f7583d9 | superagent/00_charter/DECISION_LOG.md |
| 12 | ea4059a6705ccbce | superagent/00_charter/REVIEWER_REGISTRY.json |
| 96 | 6d22d9ddd74eb970 | superagent/00_charter/ROLE_SEPARATION.md |
| 89 | ebc6214154c8876c | superagent/03_briefs/D-281_BRIEF.md |
| 56 | 1046df054850f392 | superagent/03_briefs/D-281_allowlist.json |
| 82 | c3d8bf270440e6c2 | superagent/03_briefs/D-282_BRIEF.md |
| 77 | bf35678b719b8dec | superagent/03_briefs/D-282_REPORT.md |
| 52 | cf1cce14f10660c6 | superagent/03_briefs/D-282_allowlist.json |
| 61 | a4edb26ecc8cc12e | superagent/03_briefs/D-283_GATE_APP_TASLAK.md |
| 42 | 53767f5d83642662 | superagent/03_briefs/TASLAK_D281_D282_BIRLESIK.md |
| 17 | 6e921000bb4d7a36 | superagent/04_docs_memory_context/qa_reports/D-281.json |
| 17 | 38c0ee755771bd42 | superagent/04_docs_memory_context/qa_reports/D-282.json |

## Uygulanan birlesik degisiklik
1. D-281 tabani korunur: schema-6 artifact, run/artifact/digest/head_sha API zinciri, public attestation, PR created_at ile daraltilmis scan, silinmis/expired artifact fail-closed, fingerprint anti-shopping, skipped/uretken cap ayrimi, kaynak verify/job ve compare coverage dogrulamasi.
2. D-282 enforcement bu karara katildi: `REVIEWER_REGISTRY` TRUST/origin-master'dan okunur, `github-actions.zorunlu=true`; legacy `claude`/`deepseek`/`human` kayitlari korunan PR'da yetersizdir. `D-282_*` artefaktiklari tarihsel snapshot olarak birakildi ve basliklarinda D-281'e katildiklari beyan edildi.
3. Operator onayi zorunlu: sabit operator `rubicanjr` icin `OWNER` + `APPROVED` + current-head `commit_id`; baska kullanici, PR yazari, eski SHA, DISMISSED/CHANGES_REQUESTED, API/JSON hatasi, 100-review scan cap, bozuk `submitted_at` ve int olmayan `id` FAIL. Kayitlar API siralamasina degil `(submitted_at,id)` siralamasina gore degerlendirilir. Login karsilastirmasi casefold.
4. Harness akisi: runner master workflow'undan kosar, PR kodunu checkout/calistirmaz; harness PR'ini inceler ve `harness=true` yazar. Tam-tek `harness_diff` operator onayiyla acilir; ek provenance hatasi acilmaz. Regresyon kuculmesi hard-fail kalir.
5. `verify.yml` gate job'u master'daki `ci_gate.py`, `review_provenance.py`, `review_bootstrap.py` ve `review_harness.py` kopyalarini kullanir; `pull-requests: read` ve `GH_TOKEN` yalniz gate job'undadir. Bu gate_job_spoof'u KAPATMAZ; PR workflow tanimi hala tehdit modelinde acik gap'tir.
6. Birlesik test guclendirmesi: AP15 normal korunan yolu stub degil, gercek production `review_provenance.validate` + gercek artifact zinciriyle PASS olcer. AP10/AP11 harness akisini gercek validate + gercek runner siniflandirmasiyla olcer.
7. Review ordering duzeltmesi: B18/B19 ters/karisik review listesi, B20 bozuk timestamp, B21 bozuk id. Mutasyonlar: operator zorunlulugu/registry alani/state/current-head/API-liste/PR-yazari/siralama/timestamp/id kontrolleri 9/9 KILLED (`combined-v2-mutation.out`, sha256 `3fc619c5f2fddd3fdb029f124f1c8db046ba9fd6a32f5ccb2cd82212c6c63d78`).

## B-1 acik DUSUK bulgu
911e'nin `office_pilot*` tespiti yanlisti: `tools/office_pilot.py` ve pilot yardimcilari protected listede VAR. Gercek eksik: `tools/agent_loop.py`, `tools/eval_runner.py`, `tools/respan_microtest.py` listede YOK. Bu PR'da degistirilmedi; etki mekanik review/operator-onay zorunlulugunun tetiklenmemesi, onem DUSUK, ayri karar gerekir.

## Ilk PR bootstrap durumu
Bu PR master'in eski kapisiyla olculur; master henuz yeni helper/registry/mekanizmayi icermedigi icin kendi zorunlu operator-onay yolunu kullanamaz. Kabul yolu operatorun bagimsiz incelemesi ve eski kapinin kabul ettigi gercek review yolu, ya da operatorun bilincli birlestirme kararidir. Bu mekanizmanin kendini onaylamasi degildir. Merge sonrasi korunan PR'lar yeni yolu kullanir.

## Test olcumleri (Linux, sahte API/saglayici/enjekte verifier)
- `python3 scripts/review_provenance.py --self-test`: 144/144 PASS.
- `python3 scripts/review_runner.py --self-test`: 83/83 PASS.
- `python3 scripts/ci_gate.py --self-test`: 120/120 PASS.
- `python3 scripts/review_bootstrap.py --self-test`: 21/21 PASS.
- `python3 scripts/review_harness.py --self-test`: 2/2 PASS.
- `python3 scripts/review_closing.py --self-test`: 6/6 PASS.
- `python3 scripts/review_provider_probe.py --self-test`: P1 PASS; probe schema 6 kullanir, schema 5 reddedilir.
- `python3 -m py_compile`: ilgili Python dosyalari rc=0.
- `bash -n scripts/ci_verify.sh`: rc=0.
- Tam `scripts/ci_regression.txt`: 34/34 modul PASS.
- `python3 scripts/ci_gate.py --root . --base 56b7d3e27b9519a1de73c9ff0e9003f9d807fc1c --head HEAD --branch d-281-review-provenance`: rc=1; tek beklenen FAIL `qa_reports/D-281-review.json` yok.
- Node/Windows/gercek API/gercek Actions/gercek attestation/environment secret izolasyonu: UNVERIFIED.

## Attestation ve operator onayinin sinirlari
Attestation artifact uretiminin master review workflow'undan geldigini ve digest degismedigini guclendirir; operator onayi model ciktisinin tek kanit olmasini engeller. Ikisi de prompt injection'in semantik riskini, model kalitesini, run/log silmeyi, admin/plan sinirlarini veya sahte yesil `gate` job riskini kapatmaz.

## Acik gap'ler
`[CAPABILITY_GAP: review_provenance]`, `[CAPABILITY_GAP: prompt_injection]`, `[CAPABILITY_GAP: gate_job_spoof]`, `[CAPABILITY_GAP: llm_review_quality]`, `[CAPABILITY_GAP: artifact_delete]`, `[CAPABILITY_GAP: empty_change_verdict_shopping]`, `[CAPABILITY_GAP: base_retarget_lock]`, `[CAPABILITY_GAP: admin_bypass]`, `[CAPABILITY_GAP: private_zero_cost_review_isolation]`, `[CAPABILITY_GAP: long_pr_review_lock]`, `[CAPABILITY_GAP: review_scan_availability]` acik. H-2/H-3/H-6 bilincli gevsetilmez; kurtarma yeni PR acmaktir.

## Operator kurulum ve rollback
Brief'teki sira zorunludur: once `review` environment + deployment branch yalniz master, sonra environment secret; repo-level `REVIEWER_*` secret kalmamali. Ilk gercek kosuda artifact+attestation kontrol edilir. Rollback: environment secret silinirse review fail-closed durur; kod rollback bu PR'in revert'idir.

## TRAP / durustluk
Test gevsetilmedi; test sayisi azaltilmadi. Gercek kaynak/secret/GitHub ayari kullanilmadi. Bu oturum bagimsiz inceleme uretmedi; review kaydi/raporu UYDURMA yok. Merge kullanicinindir.
