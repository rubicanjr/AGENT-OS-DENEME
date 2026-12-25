# D-281 BRIEF — Actions provenance'li bagimsiz review (GOLGE TASLAK)

## KARAR ID
D-281 · numara koordinator tarafindan D-281 olarak ayrildi.

## ROL
ARCHITECT + BUILDER ayni ajan; VERIFIER GitHub Actions; COMMITTER operator. FULL_SECURE zorunlu; bu dosyadaki hicbir self-test bagimsiz inceleme sayilmaz.

## HEDEF
Korunan-yol review kaydinin guvenilir `master` workflow'unda uretilen artifact'ten geldigini `ci_gate.py` mekanik dogrular. PR kodu review workflow'unda calistirilmaz. v7.5 iki katmanlidir: (1) her durumda run/artifact/digest/head_sha API zinciri; (2) public repoda artifact attestation ek katmani. Actions kaydi golge moddadir: `zorunlu=false` iken korunan yol icin tek basina yeterli degildir.

## KANIT VE RESMI BELGELER
- Attestation: Free/Pro/Team'de yalniz public repo; private/internal icin Enterprise Cloud: https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations
- Environment, environment secret ve deployment branch: Free'de yalniz public; private icin Pro/Team. Public->private donusunde protection rules ve environment secret'lari yok sayilir: https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments
- Required reviewers private'ta Free/Pro/Team'de yok (ayni environments belgesi). Branch protection private'ta Pro+: https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches
- `gh attestation verify` signer workflow/source ref/digest politikasi: https://cli.github.com/manual/gh_attestation_verify; signer-workflow prefix ve source-ref case-fold CVE duzeltmesi icin gh >=2.102.0 zorunlu: https://github.com/cli/cli/releases/tag/v2.102.0
- ubuntu-24.04 runner-images main olcumu (26.12): image 20261129.29.1, GitHub CLI 2.106.0, yani >=2.102.0: https://github.com/actions/runner-images/blob/main/images/ubuntu/Ubuntu2404-Readme.md ; image rollingdir, duserse validator fail-closed RED verir, gevseme yok; cikis yolu fixed image donmesini beklemek ya da cert-identity-exact alternatifini ayri guvenlik review ile dogrulamak, paket kurulumu/bypass yok
- Attestation API: public kaynak auth'suz okunabilir ama fine-grained tokenla `attestations:read` gerekir: https://docs.github.com/en/rest/repos/attestations ; gate job'unda acik `attestations: read` var
- Workflow runs REST `created` parametresi ISO8601/search-syntax araligi kabul eder ve filtreli sorgu bile en cok 1000 sonuc dondurur: https://docs.github.com/en/rest/actions/workflow-runs ve https://docs.github.com/en/search-github/getting-started-with-searching-on-github/understanding-the-search-syntax ; `head_sha` kullanilmaz cunku workflow_run head_sha'si PR degil default-dal SHA'sidir
Guncel inceleme durumu: koordinatorun ilettigi DeepSeek sonucu `32773bf` icin yuksek 2, orta 4, dusuk 3. Bu bulgular kapanmadan PASS review kaydi UYDURMA olur; `D-281-review.json` bilincli yazilmadi. Eski c0d6ff4 incelemesi yalniz onceki ucun tarihsel girdisidir.

## DONDURULMUS
Bu karar disindaki karar artefaktiklari, journal, verify kayitlari, `stable` ve `master` dogrudan yazilmaz.

## TRAP LISTESI
T1-T6 gecerli; ozellikle T5 limit payi, T6 verify artefakti BUILDER yazamaz.

## LIMIT + HEDEF (v7.6.2 olculen)
- `scripts/review_runner.py`: limit 1520, olculen 1518, pay 2
- `scripts/review_provenance.py`: limit 850, olculen 841, pay 9; beyanli LIMIT SUPERSESSION 480->620->850 (attestation + 21 senaryo + dal-gecmisi taramasi/fingerprint anti-shopping + 80 err mutasyon sweep kapatmalari)
- `scripts/review_closing.py`: limit 170, olculen 163, pay 7
- `scripts/review_provider_probe.py`: limit 140, olculen 136, pay 4
- `.github/workflows/review.yml`: limit 80, olculen 70, pay 10; beyanli LIMIT SUPERSESSION 60->80 (environment + iki attestation adimi)
- `.github/workflows/verify.yml`: limit 125, olculen 115, pay 10
- `scripts/ci_gate.py`: limit 1075, olculen 1070, pay 5
- `scripts/ci_verify.sh`: limit 95, olculen 89, pay 6

## ARTEFAKT LISTESI
`.github/workflows/review.yml`, `.github/workflows/verify.yml`, `scripts/review_runner.py`, `scripts/review_provenance.py`, `scripts/ci_gate.py`, `scripts/ci_verify.sh`, `scripts/review_closing.py`, `scripts/review_provider_probe.py`, `scripts/office_verifier_d281.ps1`, `REVIEWER_REGISTRY.json`, D-281 brief/allowlist/rapor/QA ve DECISION_LOG satiri.

## v7.5 TASARIM
1. Secret ayrimi: review job `environment: review` altindadir. `REVIEWER_*` secret'lari environment secret olmali; repo-secret olarak kalmamali. Deployment branch policy yalniz `master` olmalidir. Operator olcumu: mevcut `pilot` environment'i ayni desenle custom branch policy=master; `review` icin ayni kurulum yazilir. Kod secret degerini hic yazmaz.
2. Attestation: `actions/attest@1e69f48acb82d1966a394da916b4c1698aa569d6` (v4.2.2) `review.md` ve `provenance.json` icin ayri attestation uretir. Workflow genel permissions bos; job'da yalniz `contents:read`, `actions:read`, `id-token:write`, `attestations:write`.
3. Validator politikasi trusted master kopyasindadir; PR ya da review kaydi mod secemez. `repos/{repo}` `private=false` ise iki dosya icin `gh attestation verify --repo <repo> --signer-workflow <repo>/.github/workflows/review.yml --source-ref refs/heads/master --deny-self-hosted-runners` zorunlu. Attestation yoksa/yanlis signer/ref/digest ise RED. `private=true` ise sessiz gevseme yok: FAIL. Public->private gecis icin esdeger 0 USD isolation olculmemistir.
4. Taban zinciri bagimsiz kalir: workflow_run event/path/result, run-name head SHA+dal, artifact id/digest/ad/expiry, trusted-first artifact, PR created_at `created>=ISO8601` suzgeli sayfali success-run taramasi (10x100 ust sinir), ayni dalin tum `review-<sha>-<dal>` kosularinda silinmis/expired artifact tespiti, canli artifact fingerprint/hukum okumasi, artifact ureten <=20 / artifact uretmeyen skipped <=30 ayrimli cap, skip/reuse, zip digest/entry, rapor bayti, provenance alanlari, compare coverage, kaynak verify joblari ve PR/base/branch baglari.
5. Attestation neyi kapatir: artifact uretiminin master'daki review workflow'undan geldigini ve dosya digest'inin degismedigini guclendirir; run logu silinse bile imza iddiasi kalir. Neyi kapatmaz: artifact'in/run'in silinmesiyle kanit erisilemezligi, prompt injection, model kalitesi, admin/plan sinirlari. Bu gap'ler acik kalir.
6. Schema 6: attestation oncesi schema-5 artifact'ler reuse edilmez; eski attestation'siz artifact'in skip/reuse ile sessizce kabulu engellenir.

## PRIVATE GECIS PLANININ SINIRI
0 USD/private Free: environment secret, deployment branch, required reviewers, private branch protection ve private attestation yok; repo secret'ini yazma yetkili BUILDER okuyabilir. Ayri reviewer deposu/kimligi secenegi: public reviewer deposu private kaynak kod/diff'i sizdirma riski tasir, private Free reviewer deposunda ayni environment/branch-protection yoklugu tekrarlanir; esdeger guvenlik OLCULMEDI -> `[CAPABILITY_GAP: private_zero_cost_review_isolation]`. Pro secenegi environment/branch protection'i private icin acar ama attestation icin resmi belgeye gore Enterprise Cloud gerekir; Pro da attestation'i tek basina vermez. Repo private'a donerse D-281 validator'i FAIL verir.

## ZORUNLU ENFORCEMENT TASLAKI (AYRI KARAR; D-281'E KARISTIRILMAZ)
Kok neden acik: `zorunlu=false` iken BUILDER'in yazdigi iyi bicimli `deepseek`/`claude`/`human` kaydi korunan yolu hala acabilir; D-281 tek basina koku kapatmaz. Ayri enforcement PR'i `REVIEWER_REGISTRY.github-actions.zorunlu=true` yapmalidir (mevcut AP6/AP7 fixture'i). Beklenen etki: legacy claude/deepseek/human kaydi korunan PR'i geciremez; eski dogrulanamayan kayitlar yeni PR'da gecersiz olur. Harness degistiren PR'ler `harness_diff` nedeniyle Actions kaydini zaten reddeder; cikis yolu operator onayli claude/deepseek/human/human bootstrap review'dur, mekanizmanin kendi kendini onaylamasi degildir. Gate spoof threat (`pull_request` icinde PR workflow'u sahte yesil `gate` uretebilir) ayrica enforcement brief'inde ele alinacak.

## SELF-TEST LISTESI
R1 `python3 scripts/review_provenance.py --self-test` exit 0, 139/139. R2 artifact-missing mutasyonu exit 1. R3 `python3 scripts/review_runner.py --self-test` exit 0, 81/81. R3b `python3 scripts/review_provider_probe.py --self-test` exit 0, P1 PASS. R4 `python3 scripts/ci_gate.py --self-test` exit 0, 113/113. R4b `python3 scripts/review_closing.py --self-test` exit 0, 6/6. R5 `python3 -m py_compile` exit 0. R6 tam `ci_regression` olcumu raporda. R7 gercek Actions/provider/attestation uretimi ve Windows UNVERIFIED.

## CAPABILITY GAPS
`[CAPABILITY_GAP: review_provenance]` KAPANDI yazilmaz; enforcement ve gercek GitHub kabul testleri sonrasina kadar ACIK. `[CAPABILITY_GAP: prompt_injection]`, `[CAPABILITY_GAP: artifact_delete]` (tespit genisledi; run/logun kendisi silinirse hala kapatilamaz), `[CAPABILITY_GAP: empty_change_verdict_shopping]` (bosluk/yorum fingerprint'i degistirirse ya da ayni dal/icerik icin yeni PR acilirsa taze zar engellenemez; yeni PR `created_at` scan baslangicini ilerlettigi icin hukum gecmisini sifirlar; onceki hukum gate ciktisinda gorunur ama kapanis raporuna otomatik yazilmaz), `[CAPABILITY_GAP: base_retarget_lock]`, `[CAPABILITY_GAP: admin_bypass]`, `[CAPABILITY_GAP: private_zero_cost_review_isolation]`, `[CAPABILITY_GAP: llm_review_quality]`, builder kimliginin PR-beyanli olmasi acik.

## REDDEDILENLER
Fork PR destegi, PR kodunu calistiran review, private sessiz gevsemesi, workflow_dispatch tetikleyicisi, bypass/env anahtari, repoda secret birakma.

## OPERATOR KURULUMU (en kisa; degerler sohbete yazilmaz)
1. Settings -> Environments -> `review` environment'i ac. SIRA SART: once environment + 2. adimdeki deployment branch korumasi, ancak ondan sonra secret. Not: workflow referansi varsa GitHub ortam ilk kosuda korumasiz otomatik yaratabilir; SECRET EKLEMEDEN ONCE 2. adim zorunlu. Resmi not: https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments
2. Deployment branches and tags -> custom branch policy -> yalniz `master` ekle/dogrula (mevcut `pilot` deseniyle ayni; UI metni UNVERIFIED).
3. Environment secrets altina `REVIEWER_API_KEY` ve varsa `REVIEWER_FALLBACK_API_KEY` ekle.
4. Repo-level Actions secrets icinde ayni adli secret VARSA sil; repo duzeyinde `REVIEWER_*` secret kalmamali. Mekanik dogrulama izinleri: deployment branch policies public repoda auth’suz ya da fine-grained `Actions:read` ile okunabilir (https://docs.github.com/en/rest/deployments/branch-policies); repo secret listesi collaborator erisimi + fine-grained `Secrets:read` ister (https://docs.github.com/en/rest/actions/secrets). Bu oturumda API/secret cagrisi yapilmadi, sonuc UNVERIFIED. Operator kontrolu: branch policy listesi yalniz `master` olmali; repo secret adlari arasinda `REVIEWER_` oneki olmamali. Izin genisletme yok.
5. Variables (repo veya environment): `REVIEWER_API_URL`, `REVIEWER_MODEL`, `REVIEWER_MAX_TOKENS`; opsiyonel fallback uc alani hep birlikte. Gizli olmayan URL/model adlari secret degildir.
6. Ilk gercek kosudan sonra Actions -> review run -> attestation ve artifact olusumunu kontrol et.
Rollback: `review` environment secret'larini silmek review'u fail-closed durdurur; kod rollback'i bu PR'in revert'idir. Repo secret'larini geri eklemek guvenlik gerilemesidir ve onerilmez.

## GERCEK GITHUB KABUL TEST PLANI (plandir, bu iste KOSULMAZ)
1. Enforcement sonrasi faz: BUILDER'in ekledigi eski tip deepseek kaydi -> gate RED kalmali; D-281 golge fazinda bu kayit bilincli olarak hala kabul edilebilir ve kok neden aciktir. Temizleme: test kaydini iceren deneme commit'i PR'dan dusurulur.
2. Guvenilir master review workflow'unun gecerli artifact+attestation zinciri -> validator KABUL; temizleme: test PR kapanir, artifact/attestation operator isterse silinir.
3. PR dalindaki workflow'dan `review` environment secret'ina erisim denemesi -> deployment branch policy nedeniyle reddedilir/bos kalir; deger hic loglanmaz. Temizleme: deneme workflow/PR silinir. Bu plan kosulmadi; sonuc UNVERIFIED.

## CIKTI
Dosya satir+SHA256 raporu; commit/verify/denetim BUILDER isi degildir. Merge kullanicinindir.
