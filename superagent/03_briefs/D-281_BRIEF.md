# D-281 BRIEF — birleşik Actions provenance + zorunlu operatör onayı

## KARAR ID
D-281 · operatör kararı 2026-12-26: D-281 + D-282 taslağı TEK PR; korunan yola dokunan her PR'da Actions incelemesine ek olarak operatörün (`rubicanjr`) güncel HEAD'e GitHub onayı zorunlu. Bu artık gölge/taslak karar değildir.

## ROL
ARCHITECT + BUILDER ayni ajan; VERIFIER GitHub Actions; COMMITTER operator. FULL_SECURE zorunlu; bu dosyadaki hicbir self-test bagimsiz inceleme sayilmaz. Bu PR icin bagimsiz review kaydi henuz bilincli olarak YOK.

## HEDEF
Korunan-yol review kaydinin guvenilir `master` workflow'unda uretilen artifact'ten geldigini `ci_gate.py` mekanik dogrular. PR kodu review workflow'unda calistirilmaz. Korunan PR icin iki mekanik kosul birlikte aranir: (1) gecerli Actions artifact/attestation/digest/head_sha zinciri; (2) GitHub Reviews API'den dogrulanan OWNER + APPROVED + current-head operator onayi. BUILDER'in ekledigi legacy `claude`/`deepseek`/`human` kaydi korunan PR'i tek basina geçiremez.

## KAPSAM SOYACAGI
D-281'in provenance/attestation isi ile D-282 enforcement taslagı bu tek kararda birleşti. `D-282_BRIEF.md`, `D-282_REPORT.md`, `D-282_allowlist.json`, `qa_reports/D-282.json` ve `office_verifier_d282.ps1` bagimsiz bir D-282 karari olarak kapsama uymaz; tarihsel tasarlama kaniti olarak D-281'e katıldı. `TASLAK_D281_D282_BIRLESIK.md` de artik aktif taslak degil, karar gerekcesinin tarihsel ozetidir. `D-283_GATE_APP_TASLAK.md` gelecekteki ayri gate-spoof karari icin taslak kalir; bu PR'da uygulanmaz.

## KANIT VE RESMI BELGELER
- Attestation: Free/Pro/Team'de yalniz public repo; private/internal icin Enterprise Cloud: https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations
- Environment, environment secret ve deployment branch: Free'de yalniz public; private icin Pro/Team. Public->private donusunde protection rules ve environment secret'lari yok sayilir: https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments
- Branch protection private'ta Pro+: https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches
- `gh attestation verify` signer workflow/source-ref/digest politikasi: https://cli.github.com/manual/gh_attestation_verify ; signer prefix/source-ref case-fold CVE duzeltmesi icin gh >=2.102.0: https://github.com/cli/cli/releases/tag/v2.102.0
- ubuntu-24.04 runner-images main olcumu (26.12): image 20261129.29.1, GitHub CLI 2.106.0: https://github.com/actions/runner-images/blob/main/images/ubuntu/Ubuntu2404-Readme.md ; rolling image duserse validator fail-closed.
- Attestation API: public kaynak auth'suz okunabilir ama fine-grained tokenla `attestations:read` gerekir: https://docs.github.com/en/rest/repos/attestations
- Workflow runs REST `created` parametresi ISO8601/search-syntax araligi kabul eder ve filtreli sorgu bile en cok 1000 sonuc dondurur: https://docs.github.com/en/rest/actions/workflow-runs ve https://docs.github.com/en/search-github/getting-started-with-searching-on-github/understanding-the-search-syntax ; `head_sha` kullanilmaz cunku workflow_run head_sha'si PR degil default-dal SHA'sidir.
- PR reviews REST kayitlarinda `state`, `commit_id`, `user`, `author_association`, `submitted_at`, `id` alanlari vardir: https://docs.github.com/en/rest/pulls/reviews ; API liste siralamasi taahhut olarak kullanilmaz, kod `(submitted_at,id)` ile siralar.
Guncel inceleme durumu: koordinatorun ilettigi DeepSeek sonucu `32773bf` icin yuksek 2, orta 4, dusuk 3 idi; birleşik 9e7f91a sonrasi koordinator + 911e curutmesi onaysiz gecis bulamadi. Bu metin resmi review kaydi degildir; `D-281-review.json` bilincli yazilmadi.

## DONDURULMUS
Bu karar disindaki karar artefaktiklari, journal, verify kayitlari, `stable` ve `master` dogrudan yazilmaz.

## TRAP LISTESI
T1-T6 gecerli; ozellikle T5 limit payi, T6 verify artefakti BUILDER yazamaz.

## LIMIT + HEDEF (birlesik uc olculen)
- `scripts/review_runner.py`: limit 1520, olculen 1519, pay 1
- `scripts/review_provenance.py`: limit 850, olculen 849, pay 1; beyanli LIMIT SUPERSESSION 480->620->850
- `scripts/review_closing.py`: limit 170, olculen 163, pay 7
- `scripts/review_provider_probe.py`: limit 140, olculen 136, pay 4
- `scripts/review_bootstrap.py`: limit 140, olculen 136, pay 4; beyanli LIMIT SUPERSESSION 130->140
- `scripts/review_harness.py`: limit 70, olculen 64, pay 6
- `scripts/review_provenance_testkit.py`: limit 60, olculen 56, pay 4
- `scripts/ci_gate.py`: limit 1075, olculen 1073, pay 2
- `scripts/ci_verify.sh`: limit 95, olculen 91, pay 4
- `.github/workflows/review.yml`: limit 80, olculen 70, pay 10
- `.github/workflows/verify.yml`: limit 125, olculen 117, pay 8
- `scripts/office_verifier_d281.ps1` ve `scripts/office_verifier_d282.ps1`: limit 130, olculen 121, pay 9

## ARTEFAKT LISTESI
Degisen tum yollar: `.github/workflows/review.yml`, `.github/workflows/verify.yml`, `scripts/ci_gate.py`, `scripts/ci_verify.sh`, `scripts/office_verifier_d281.ps1`, `scripts/office_verifier_d282.ps1`, `scripts/review_bootstrap.py`, `scripts/review_closing.py`, `scripts/review_harness.py`, `scripts/review_provenance.py`, `scripts/review_provenance_testkit.py`, `scripts/review_provider_probe.py`, `scripts/review_runner.py`, `REVIEWER_REGISTRY.json`, `ROLE_SEPARATION.md`, D-281/D-282 brief-rapor-allowlist-QA artefaktiklari, `TASLAK_D281_D282_BIRLESIK.md`, `D-283_GATE_APP_TASLAK.md` ve bu PR'in yeni DECISION_LOG satirlari.

## BIRLESIK TASARIM
1. Taban kanit zinciri: workflow_run event/path/result, run-name head SHA+dal, artifact id/digest/ad/expiry, trusted-first artifact, PR `created_at` ile daraltilmis sayfali scan, ayni dalin silinmis/expired artifact tespiti, canli artifact fingerprint/hukum okumasi, artifact ureten <=20 / skipped <=30 cap, zip digest/entry, rapor bayti, schema-6 provenance, compare coverage, kaynak verify joblari ve PR/base/branch baglari.
2. Attestation: public repoda `review.md` ve `provenance.json` icin zorunlu ek katmandir; signer workflow `.github/workflows/review.yml`, source-ref `refs/heads/master`, digest ve GitHub-hosted runner politkasi dogrulanir. Private'a donus sessiz gevseme degil FAIL'dir.
3. Enforcement: `REVIEWER_REGISTRY` TRUST/origin-master'dan okunur; `github-actions.zorunlu=true` ve `operator_onay_zorunlu=true`. PR icindeki registry gevsetmesi enforcement'i kapatamaz. Legacy reviewer kayitlari yeni korunan PR'da yetersizdir.
4. Operator onayi: sabit operator `rubicanjr`; `User` tipi, OWNER association, APPROVED state ve current head `commit_id` aranir. API hatasi, onay yoklugu, baska kullanici, PR yazarinin kendi onayi, eski SHA, DISMISSED/CHANGES_REQUESTED, bozuk timestamp/id ve 100-review scan cap FAIL. Login casefold. Operatorun kendi actigi korunan PR icin mekanik yol yoktur; bilincli availability bedelidir.
5. Harness: ortak `review_harness.py` workflow/CI/gate/review_*/registry/protected-path/yetki belgelerini kapsar. Runner master'dan kosar, PR kodunu checkout/calistirmaz; harness PR'ini inceler ve `harness=true` yazar. Tek hata tam-tek `harness_diff` ise operator onayiyla kabul edilir; ek provenance hatasi onayla silinmez. Regresyon listesi kuculmesi hard-fail kalir.
6. Onay sonrasi gate kendiliginden kosmaz; operator `verify` run icinde `gate` job'unu Re-run eder ya da yeni commit push eder. Onaydan sonraki push `commit_id` eslesmesini bozar ve RED uretir.
7. Ilk PR bootstrap'i: master henuz bu helper/registry/mekanizmayi icermedigi icin bu PR kendi yeni kapisini kullanamaz; master'in eski kapisiyla olculur. Kabul ancak operatorun bagimsiz incelemesi ve eski kapinin kabul ettigi gercek review yoluyla ya da operatorun bilincli birlestirme karariyla olur. Bu mekanizmanin kendini onaylamasi degildir.

## B-1 ACIK DUSUK BULGU
911e'nin `office_pilot*` notu kismen yanlisti: `tools/office_pilot.py`, testleri ve pilot yardimcilari `scripts/ci_protected_paths.txt` icinde VAR. Gercek acik: `tools/agent_loop.py`, `tools/eval_runner.py`, `tools/respan_microtest.py` korunan listede YOK; bu PR'da liste degistirilmez. Etki: bu dosyalarda mekanik review/operator-onay zorunlulugu tetiklenmeyebilir. Onem: DUSUK, ayri kararla degerlendirilmeli.

## PRIVATE GECIS PLANININ SINIRI
0 USD/private Free: environment secret, deployment branch, required reviewers, private branch protection ve private attestation yok; repo secret'ini yazma yetkili BUILDER okuyabilir. Ayri reviewer deposu/kimligi esdeger guvenlik saglamadigi olculmedi -> `[CAPABILITY_GAP: private_zero_cost_review_isolation]`. Pro environment/branch protection acar ama attestation icin resmi belgeye gore Enterprise Cloud gerekir. Repo private'a donerse validator FAIL verir.

## SELF-TEST LISTESI
R1 `python3 scripts/review_provenance.py --self-test` exit 0, 144/144. R2 `python3 scripts/review_runner.py --self-test` exit 0, 83/83. R3 `python3 scripts/review_provider_probe.py --self-test` exit 0, P1 PASS. R4 `python3 scripts/ci_gate.py --self-test` exit 0, 120/120. R5 `python3 scripts/review_bootstrap.py --self-test` exit 0, 21/21. R6 `python3 scripts/review_harness.py --self-test` exit 0, 2/2. R7 `python3 scripts/review_closing.py --self-test` exit 0, 6/6. R8 `python3 -m py_compile` exit 0. R9 tam `ci_regression` 34/34. R10 `bash -n scripts/ci_verify.sh` exit 0. Gercek Actions/provider/attestation uretimi ve Windows UNVERIFIED.

## CAPABILITY GAPS
`[CAPABILITY_GAP: review_provenance]`, `[CAPABILITY_GAP: prompt_injection]`, `[CAPABILITY_GAP: gate_job_spoof]`, `[CAPABILITY_GAP: llm_review_quality]`, `[CAPABILITY_GAP: artifact_delete]`, `[CAPABILITY_GAP: empty_change_verdict_shopping]`, `[CAPABILITY_GAP: base_retarget_lock]`, `[CAPABILITY_GAP: admin_bypass]`, `[CAPABILITY_GAP: private_zero_cost_review_isolation]`, `[CAPABILITY_GAP: long_pr_review_lock]`, `[CAPABILITY_GAP: review_scan_availability]` acik. Prompt injection icin model ciktisi tek kanit olmaktan cikarildi ama risk KAPANMADI.

## REDDEDILENLER
Fork PR destegi, PR kodunu calistiran review, private sessiz gevsemesi, workflow_dispatch tetikleyicisi, bypass/env anahtari, repoda secret birakma, korunan listeyi bu PR'da genisletme.

## OPERATOR KURULUMU (en kisa; degerler sohbete yazilmaz)
1. Settings -> Environments -> `review` environment'i ac. Once environment + deployment branch korumasi, sonra secret.
2. Deployment branches and tags -> custom branch policy -> yalniz `master`.
3. Environment secrets altina `REVIEWER_API_KEY` ve varsa `REVIEWER_FALLBACK_API_KEY` ekle.
4. Repo-level Actions secrets icinde ayni adli secret VARSA sil; repo duzeyinde `REVIEWER_*` secret kalmamali.
5. Variables: `REVIEWER_API_URL`, `REVIEWER_MODEL`, `REVIEWER_MAX_TOKENS`; fallback uc alani hep birlikte.
6. Ilk gercek kosudan sonra Actions -> review run -> attestation ve artifact olusumunu kontrol et.
Rollback: `review` environment secret'larini silmek review'u fail-closed durdurur; kod rollback'i bu PR'in revert'idir.

## GERCEK GITHUB KABUL TEST PLANI (plandir, bu iste KOSULMAZ)
1. BUILDER'in ekledigi eski tip deepseek kaydi -> gate RED.
2. Guvenilir master review workflow'unun gecerli artifact+attestation zinciri + guncel operator onayi -> KABUL.
3. PR dalindaki workflow'dan `review` environment secret'ina erisim denemesi -> reddedilir/bos; deger loglanmaz.
4. `verify.yml`'i degistirip sahte yesil `gate` ureten PR merge edilememeli; `gate_job_spoof` kapanana kadar bu testin sonucu acik.

## CIKTI
Dosya satir+SHA256 raporu; commit/verify/denetim BUILDER isi degildir. Merge kullanicinindir.
