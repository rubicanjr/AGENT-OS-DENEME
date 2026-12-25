# D-281 RAPOR — review provenance v7.6.2 (dal-gecmisi taramasi + schema/public/O-3 kucuk duzeltme)

Hedef: guvenilir master `review` workflow'unda uretilen bagimsiz review artifact'inin provenance'ini mekanik dogrulamak. v7.6.2 attestation'i TEK dayanak yapmaz: taban run/artifact/digest/head_sha API zinciri korunur, public repoda attestation zorunlu ek katmandir. Actions kaydi golge moddadur; korunan yolu tek basina acmaz. Bu rapor bagimsiz inceleme sonucu UYDURMAZ.

## Guncel bagimsiz inceleme durumu
Koordinatorun ilettigi DeepSeek sonucu `32773bf` icin yuksek 2, orta 4, dusuk 3. Bulgu ayrintilari bu oturumda yeniden olculmedi; ancak bu sonuc varken PASS review kaydi UYDURMA olur. `qa_reports/D-281-review.json` bilincli yazilmadi. Eski `c0d6ff4` incelemesi yalniz onceki ucun tarihsel girdisidir.

## Dosya tablosu (satir / sha256-ilk16 / yol)
| satir | sha256 | yol |
|---|---|---|
| 70 | 91c49ada248d8c5e | .github/workflows/review.yml |
| 115 | e47edb2c2ecde3a1 | .github/workflows/verify.yml |
| 1518 | 0731adf1576114e3 | scripts/review_runner.py |
| 841 | 9f9b27c77d3d74dd | scripts/review_provenance.py |
| 163 | d70ca4906ae6a4b7 | scripts/review_closing.py |
| 136 | 76e3a96c4966dbb9 | scripts/review_provider_probe.py |
| 1070 | 8c3f102c55426bd5 | scripts/ci_gate.py |
| 89 | 65abb82dd5986f98 | scripts/ci_verify.sh |
| 121 | 6bbddf18d78f2d5d | scripts/office_verifier_d281.ps1 |
| 12 | 072a817bc8ac412f | superagent/00_charter/REVIEWER_REGISTRY.json |
| 96 | 6d22d9ddd74eb970 | superagent/00_charter/ROLE_SEPARATION.md |
| 79 | 27c91a3fba4e2ae8 | superagent/03_briefs/D-281_BRIEF.md |
| 41 | 84c734e670b6aec1 | superagent/03_briefs/D-281_allowlist.json |
| 17 | 6e33aab891bcb007 | superagent/04_docs_memory_context/qa_reports/D-281.json |
| 365 | a7bdcf8a4b563111 | superagent/00_charter/DECISION_LOG.md |

## v7.5 uygulanan degisiklikler
1. Master `56b7d3e` merge edildi; DECISION_LOG'da D-281 + D-277/D-277b satirlarinin ucu de korunarak cakisik blok cozuldu. Rebase yok.
2. `review` job'u `environment: review` altina alindi; workflow genel `permissions: {}`, job izinleri yalniz `contents/actions/id-token/attestations`. Secret degerleri repo secret'i degil environment secret olmali; olculemeyen GitHub ayari UNVERIFIED.
3. `actions/attest@1e69f48acb82d1966a394da916b4c1698aa569d6` (v4.2.2) `review.md` ve `provenance.json` icin ayri attestation uretir. Validator `gh attestation verify` cagrisinda repo, signer workflow `.github/workflows/review.yml`, `refs/heads/master`, digest ve GitHub-hosted runner politikasini uygular; signer-workflow/source-ref CVE duzeltmesi icin gh>=2.102.0 sart. ubuntu-24.04 runner-images main olcumu image 20261129.29.1 / GitHub CLI 2.106.0 (https://github.com/actions/runner-images/blob/main/images/ubuntu/Ubuntu2404-Readme.md); rolling image duserse validator fail-closed; bypass yok, cert-identity-exact alternatifi ancak ayri guvenlik review ile degerlendirilir. Attestation API public kaynakta auth'suz okunabilir ama fine-grained tokenla `attestations:read` gerekir (https://docs.github.com/en/rest/repos/attestations); gate job'una acik `attestations: read` eklendi. Enjekte edilebilir runner ile offline test edildi.
4. Mod secimi PR/kayitta degil trusted master validatorindedir: `private=false` ise attestation zorunlu; yoksa RED. `private=true` ise sessiz gevseme yok, FAIL. Repo visibility alani okunamazsa FAIL.
5. Schema 6'ya cikildi; attestation oncesi schema-5 artifact'ler reuse adayi olmaz. Sayfalama/run-name/API-hata isi tamamlandi: 10x100 ust sinir, artifact ureten kosu icin 20, artifact uretmeyen skipped kosu icin 30 ayrimli tarama siniri, API 403/429/timeout fail-closed.
6. v7.6.2 kucuk duzeltmeleri: `review_provider_probe.py` schema 6 kullanir ve `--self-test` schema-5 reddini olcer (136/140, pay 4). `REVIEWER_REGISTRY.github-actions.yeterlilik` artik TASLAK degil: guncel DeepSeek sonucu yuksek 2 oldugu icin kapanis kaydi yoktur. `ROLE_SEPARATION` icindeki 2026-11-22 private/protection-yok paragrafi guncel operator olcumuyle bayatlandi: repo public, master/stable protected=true, zorunlu check ubuntu+windows+gate; degisikligi kimin yaptigi UNVERIFIED.
7. Private gecis plani: private Free'de environment/branch-protection/attestation yok; ayri reviewer deposu public ise kod sizintisi riski, private Free ise ayni yokluk; Pro environment/branch protection saglar ama attestation icin resmi belgeye gore Enterprise Cloud gerekir. 0 USD esdeger isolation `[CAPABILITY_GAP: private_zero_cost_review_isolation]`.

## v7.6 F-1..F-6 duzeltme ve karar olcumleri
1. F-2/F-1: tarama artik yalniz bugunku `review-<sha>-<dal>` degil, PR `created_at` degerinden itibaren ayni dalin tum basarili review kosularini tarar. Basarili artifact-ureten run icin canli artifact yoksa `review_run_artifact_missing`, expired ise ayri `review_run_artifact_expired`; iki metinde de kurtarma `yeni PR ac` yazar: ayni PR icinde yeni SHA + gecerli inceleme eski silinmis/expired kaydi ortadan kaldirmaz; yalniz yeni PR `created_at` scan baslangicini ilerletir. Run/logun kendisi silinirse API'de gorunemeyecegi icin bu alt gap acik kalir.
2. Ayni substantive fingerprint icin ikinci canli hukum (ayni ya da farkli verdict) `review_verdict_repeat` ile RED. Fingerprint degismisse yeniden inceleme mesru kabul edilir; onceki SHA+hukumler validator `history_out` uzerinden gate ciktisina basilir. Kapanis raporuna otomatik yazma yoktur; bu, bosluk/yorumla fingerprint degistirip taze zar atma ve ayni dal/icerik icin yeni PR acarak hukum gecmisini sifirlama `[CAPABILITY_GAP: empty_change_verdict_shopping]` olarak aciktir.
3. F-3: resmi REST belgesi `created` parametresinin ISO8601/search-syntax araligi oldugunu ve filtreli sorgunun bile en cok 1000 sonuc dondurdugunu soyler (https://docs.github.com/en/rest/actions/workflow-runs ; https://docs.github.com/en/search-github/getting-started-with-searching-on-github/understanding-the-search-syntax). `head_sha` bilincli kullanilmaz: workflow_run head_sha PR degil default-dal SHA'sidir. Query `created>=PR.created_at` ile daraltilir; 1000/sayfa eksigi yine fail-closed.
4. F-4: expired ile silinmis ayrildi; fail-closed korunur, metin kurtarma yolunu soyler. F-5 karari: base retarget/tarih yeniden yazma halinde fail-closed bilincli birakildi; cunku artifact overwrite:false ve provenance base/merge-binding'i sessizce yok saymak guvenlik gerilemesi olur. Operator cikis yolu PR'i kapatip yeni PR/kararla acmak ya da ayri tasarim karari almaktir; `[CAPABILITY_GAP: base_retarget_lock]`. F-6 karari: created suzgeci + 20 artifact-ureten/30 skipped aday capi API hacmini daraltir ama gercek GitHub zamanini olcmeden timeout riski UNVERIFIED kalir; gate 5 dk degistirilmedi. Worst-case scan cagri sayisi [ESTIMATED] kabaca 1 repo + 1 PR + <=10 run-liste sayfasi + <=50 jobs + <=20 artifact-listesi + <=20 artifact-zip + dogrudan artifact/source/compare cagrilari; seri `gh api` cagrisi 1-2 sn varsayimiyla 90-180 sn, artifact indirme boyutu ve GitHub gecikmesi UNVERIFIED. Bu nedenle 5 dk icin guvenli marj garantisi yoktur ama cap fail-closed durur.
5. Hata-kodu testleri: her negatif vaka beklenen hata kodunu assert eder. 80 `err(errors,...)` cagrisinin her biri kopyada `False and err(...)` ile etkisizlestirildi; son sweep `SWEEP total=80 survived=0 killed=80`. `no-summary` satirlari mutantin self-test harness'ini erken rc=1 ile cokerttigi sert kill'lerdir.
6. `workflow_runs` alaninin falsy bos obje olmasi `or []` ile maskeleniyordu; N110 bunu yakaladi, validator artik alani tur kontrolunden once oldugu gibi okur.

## Zorunlu 21 negatif senaryo eslemesi
Not: self-test exit kodu, beklenen negatifin dogru yakalandigini dogrulayan harness'in kodudur. #3 bilincli acik kok nedendir; enforcement ayri kararda kapatilacak.

| # | senaryo | test | beklenen | olculen | exit | durum |
|---|---|---|---|---|---|---|
| 1 | sahte reviewer kimligi | ci_gate R04/G59 | RED | RED | selftest rc=0 | PASS |
| 2 | builder/reviewer ayni yetki alani | ci_gate G61/G62/R09 | RED | RED kimlik duzeyinde; environment izolasyonu gercekte UNVERIFIED | selftest rc=0 | PARTIAL |
| 3 | BUILDER uretimi sahte legacy inceleme kaydi | ci_gate G14/AP5 | ideal RED | zorunlu=false golge modda PASS; kok neden acik | selftest rc=0 | OPEN |
| 4 | degistirilmis review raporu | ci_gate G80; provenance N4 | RED | RED | selftest rc=0 | PASS |
| 5 | yanlis SHA | ci_gate G24/G46; provenance N6/N49 | RED | RED | selftest rc=0 | PASS |
| 6 | eski commit review'u | ci_gate G16/G29 | RED | RED | selftest rc=0 | PASS |
| 7 | baska PR'a ait review | provenance N19; ci_gate G48 | RED | RED | selftest rc=0 | PASS |
| 8 | baska repository kaniti | ci_gate G34; provenance N48 | RED | RED | selftest rc=0 | PASS |
| 9 | yetkisiz reviewer | ci_gate R04/R09 | RED | RED | selftest rc=0 | PASS |
| 10 | yetkisiz workflow | provenance N1/N25/N44 | RED | RED | selftest rc=0 | PASS |
| 11 | eksik/expired artifact | provenance N34/N35/N56/N57 | RED | RED | selftest rc=0 | PASS |
| 12 | gecersiz/eksik inceleme yaniti | runner H4/H5/H9/V2 | RED | RED | selftest rc=0 | PASS |
| 13 | incelenmemis dosya | runner V4; provenance N14 | RED | RED | selftest rc=0 | PASS |
| 14 | bloklayici yuksek bulgu | ci_gate G15; provenance N8 | RED | RED | selftest rc=0 | PASS |
| 15 | review sonrasi urun kodu degisti | ci_gate G16/AP3 | RED | RED | selftest rc=0 | PASS |
| 16 | review sirasinda HEAD degisti | runner H7 | RED | RED | selftest rc=0 | PASS |
| 17 | reviewer servisi kullanilamiyor | runner F4 | FAIL-URETME | artifact/positive verdict uretmez | selftest rc=0 | PASS |
| 18 | timeout ve kota | runner H13/F15/F3/F9 | FAIL-URETME | butce fail-closed; kota provider kapanir | selftest rc=0 | PASS |
| 19 | yetkisiz fallback | runner H8 evil.example | RED | RED | selftest rc=0 | PASS |
| 20 | kanidin yeniden kullanilmasi | runner R2/R3; provenance N16/N58/N59 | RED | RED; mesru R1 skip/reuse PASS | selftest rc=0 | PASS |
| 21 | mekanizmanin kendini onaylamasi | runner W1; provenance N25 | RED | harness diff Actions kaydini RED; bootstrap operatorde | selftest rc=0 | PASS |

## Test olcumleri (Linux, sahte API/saglayici/enjekte verifier)
- `python3 scripts/review_provenance.py --self-test`: 139/139 PASS (attestation, dal-gecmisi scan, fingerprint anti-shopping, created suzgeci, history integrity, skipped/uretken scan cap ayrimi, yeni-PR kurtarma metni, fork/artifact/self-hosted ve hata-kodu assertleri dahil).
- Mutasyonlar: public-attestation/fork_pr/artifact_run/deny-self-hosted mutasyonlari onceki turde oldugu gibi dusuyor; yeni 80-cagri sweep `total=80 survived=0 killed=80`.
- `python3 scripts/review_runner.py --self-test`: 81/81 PASS.
- `python3 scripts/ci_gate.py --self-test`: 113/113 PASS.
- `python3 scripts/review_closing.py --self-test`: 6/6 PASS.
- `python3 scripts/review_provider_probe.py --self-test`: P1 PASS; schema 5 reddediliyor, probe schema 6 kullaniyor. `SCHEMA_VERSION` 5 yapilan mutasyon rc=1 FAIL, geri alinmis dosya rc=0 PASS.
- `python3 -m py_compile`: 5 Python dosyasi rc=0.
- Tam `scripts/ci_regression.txt`: 34/34 modul PASS. `ci_gate --base 56b7d3e`: rc=1, tek beklenen neden `qa_reports/D-281-review.json` yok; frozen/allowlist/protected-path olcumleri PASS.
- Node/Windows/gercek API/gercek Actions/gercek attestation/environment secret izolasyonu: UNVERIFIED.

## Attestation'in sinirlari
Attestation artifact uretiminin master review workflow'undan geldigini ve dosya digest'ini guclendirir. Run/artifact silinirse erisilebilirlik yine kaybolur; log silme, prompt injection, model kalitesi, admin yetkisi ve plan sinirlari kapanmaz. `[CAPABILITY_GAP: review_provenance]` enforcement + gercek GitHub kabul testleri tamamlanana kadar ACIK yazilir; hicbir belgede KAPANDI denmez.

## Kok neden ve enforcement taslaginin sinirlari
`zorunlu=false` iken BUILDER'in yazdigi iyi bicimli `deepseek`/`claude`/`human` kaydi korunan PR'i acabilir. D-281 bunu kapatmaz. Ayri enforcement karari `zorunlu=true` yapmalidir; harness-degistiren PR'in kabul yolu operator onayli bootstrap review'dur. Gate spoof threat: master `ci_gate.py` okunsa bile `pull_request` uzerindeki PR workflow'u ayni adli sahte yesil `gate` job'u uretebilir; bu enforcement brief'inde `pull_request_target`/workflow_run/CODEOWNERS secenekleriyle ayrica degerlendirilecek.

## Operator kurulum ve rollback
Brief'teki en kisa adimlar gecerlidir: `review` environment, deployment branch yalniz master, secret'lar environment altinda, repo-level `REVIEWER_*` secret yok. O-3 resmi belge sonucu: branch policy listesi public repoda auth’suz/`Actions:read` ile okunabilir; repo secret listesi collaborator + `Secrets:read` ister. Bu oturum API/secret cagrisi yapmadigi icin mekanik dogrulama UNVERIFIED; operator adimi brief'tedir, izin genisletme yok. Ilk kosuda attestation+artifact kontrol edilir. Rollback: environment secret silinirse review fail-closed durur; kod rollback PR revert'idir. Repo secret geri eklenmesi guvenlik gerilemesidir.

## TRAP / durustluk
Test gevsetilmedi; test sayisi azaltilmadi. Gercek kaynak/secret/GitHub ayari kullanilmadi. Bu oturum yeni bagimsiz inceleme uretmedi; mevcut yuksek-2 sonucu varken PASS kaydi yazilmadi/uyurulmadi. Merge kullanicinindir.
