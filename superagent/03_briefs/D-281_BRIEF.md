# D-281 BRIEF — Actions provenance'li bagimsiz review (GOLGE TASLAK)

## KARAR ID
D-281 · numara koordinator tarafindan D-281 olarak ayrildi.

## ROL
ARCHITECT + BUILDER ayni ajan; VERIFIER GitHub Actions; COMMITTER operator. FULL_SECURE zorunlu; bu dosyadaki hicbir self-test bagimsiz inceleme sayilmaz.

## HEDEF
Korunan-yol review kaydinin GitHub Actions `workflow_run` kosusunda uretilen artifact'ten geldigini `ci_gate.py` mekanik dogrular. PR kodu review workflow'unda calistirilmaz. v7.4'te Actions kaydi golge moddadir: `zorunlu=false` iken korunan yola dokunan PR icin tek basina yeterli degildir; `claude`/`deepseek`/`human` kaydi aranir.

## KANIT
D-139 master gate; D-175 kanit/model alanlari; D-218 reviewer genislemesi; D-220 operator yetkisi; DeepSeek c0d6ff4 incelemesi (YUKSEK 2, ORTA 2, DUSUK 3). v7.4 yalniz bu bulgulara ve B2 olcumlerine yanittir; yeni bagimsiz inceleme sonucu uydurulmamistir.

## DONDURULMUS
Bu karar disindaki karar artefaktiklari, journal, verify kayitlari, `stable` ve `master` dogrudan yazilmaz.

## TRAP LISTESI
T1-T6 gecerli; ozellikle T5 limit payi, T6 verify artefakti BUILDER yazamaz.

## LIMIT + HEDEF (v7.4 olculen)
- `scripts/review_runner.py`: limit 1520, olculen 1518, pay 2
- `scripts/review_provenance.py`: limit 480, olculen 477, pay 3
- `scripts/review_closing.py`: limit 170, olculen 163, pay 7
- `.github/workflows/review.yml`: limit 60, olculen 55, pay 5
- `.github/workflows/verify.yml`: limit 125, olculen 111, pay 14
- `scripts/ci_gate.py`: limit 1075, olculen 1068, pay 7
- `scripts/ci_verify.sh`: limit 95, olculen 88, pay 7

## ARTEFAKT LISTESI
`.github/workflows/review.yml`, `.github/workflows/verify.yml`, `scripts/review_runner.py`, `scripts/review_provenance.py`, `scripts/ci_gate.py`, `scripts/ci_verify.sh`, `scripts/review_closing.py`, `scripts/review_provider_probe.py`, `scripts/office_verifier_d281.ps1`, `REVIEWER_REGISTRY.json`, D-281 brief/allowlist/rapor/QA ve DECISION_LOG satiri.

## v7.4 DEGISIMI
1. B2: failover artik Retry-After'i tasir; saglayici-bazli `not_before`, 60/180 artan bekleme, baska saglayiciya hemen gecis ve butceye sigmayan bekleyiste fail-closed vardir. Kapanis yollari modele gonderilmez; manifest bunu yonlendirme degil olgu olarak yazar.
2. Y-1: `github-actions` kaydi `zorunlu=false` iken korunan yol icin yeterli degildir. Negatif test: Actions kaydi + korunan yol + golge -> FAIL. Y-1 KAPANDI yazilmaz: etkisi golge modla sinirli, `[CAPABILITY_GAP: prompt_injection]` acik.
3. Y-2: review workflow run'i `run-name` icinde kaynak head SHA tasir. Validator ayni SHA'li basarili review run'larini tarar; artifact-ureten run icin canli exact-name artifact yoksa FAIL, artifact expired ise FAIL, onceki basarili attempt sonrasi rerun artifact'i varsa FAIL. Upload/kapanis adimi `skipped` olan mesru skip/reuse run'i artifact uretmedigi icin fail uretmez.
4. Y-2 sinirlari: run'in KENDISI silinirse API'de gorunmez; log silme ve 100'den fazla success run'li depoda sayfalama fail-closed/operasyonel sinir olarak kalir. Run-name yalniz head SHA tasidigi icin ayni head/farkli base durumunda muhafazakar over-block olabilir. Bunlar `[CAPABILITY_GAP: artifact_delete]` altinda acik kalir.

## SELF-TEST LISTESI
R1 `python3 scripts/review_provenance.py --self-test` exit 0, 46/46. R2 artifact-missing mutasyonu exit 1 (N34/N35 yakalar). R3 `python3 scripts/review_runner.py --self-test` exit 0, 81/81. R4 `python3 scripts/ci_gate.py --self-test` exit 0, 113/113. R4b `python3 scripts/review_closing.py --self-test` exit 0, 6/6. R5 `python3 -m py_compile` exit 0. R6 tam `ci_regression` 34/34. R7 gercek Actions/provider uretimi ve Windows UNVERIFIED.

## O-1/O-2/D-1/D-2/D-3 OLcumleri
- O-1 ORTA: `verify.yml` gate yalniz `pull_request` kosar (satir 51-52); `ci_gate.py` push olayinda bilincli PASS der (629-631). Master'a dogrudan push sonrasi gate'i anlamli kosacak PR-bağlami yoktur; stable promote dogrudan push'u reddeder (verify.yml 99-103). Esas kontrol branch protection'dir; admin muafiyeti `[CAPABILITY_GAP: admin_bypass]`.
- O-2 ORTA: Private Free ortaminda artifact attestation/environment required reviewers yok; zincir mutable artifact/API'ye dayanir. Golge mod etkiyi sinirlar; attestation yoksa `[CAPABILITY_GAP: plan_feature]` acik.
- D-1 DUSUK: bulgu teknik olarak yanlistir. `verify.yml` 74-79 validator'i `$RUNNER_TEMP/review_provenance.py` olarak kopyalar; `ci_gate.py` 341 validator'i kendi dosya dizininden, yani ayni `$RUNNER_TEMP`'ten yukler. Kopya olu degildir; degisiklik yapilmadi.
- D-2 DUSUK: `zorunlu=true` gelecekte harness-degistiren PR'lari Actions yoluyla kilitleyebilir. Isletim kurali: harness degisikligi zaten harness_diff nedeniyle `claude`/`deepseek`/`human` ister; `zorunlu=true` ayri karar/PR ile ve ancak yazili risk kabuluyle acilir. Kod degisikligi gerekmedi.
- D-3 DUSUK: builder/builder_model PR'in QA/REPORT beyanindan okunur (`review_runner.py` 34-54); celiski/yokluk `bildirilmedi` olur ama kimlik dogrulanmaz. API actor/commit author da PR yazari tarafindan secilebildigi icin kucuk mekanik duzeltme yok; PR-beyanli kimlik gap'i acik.

## CAPABILITY GAPS
`[CAPABILITY_GAP: prompt_injection]` acik: nonce ayraci veri/talimat sinirini guclendirir ama modelin enjeksiyona uymayacagini kanitlamaz; etkisi golge modla sinirli. `[CAPABILITY_GAP: artifact_delete]` acik: run/log silme, sayfalama ve same-head/farkli-base sinirlari kalir. `[CAPABILITY_GAP: admin_bypass]`, `[CAPABILITY_GAP: plan_feature]`, `[CAPABILITY_GAP: llm_review_quality]`, builder kimliginin PR-beyanli olmasi acik.

## REDDEDILENLER
Fork PR destegi, PR kodunu calistiran review, artifact attestation zorunlulugu, workflow_dispatch tetikleyicisi, bypass/env anahtari.

## KURULUM (GitHub repo ayarlari; kullanici girer)
Secrets (Settings -> Secrets and variables -> Actions -> Secrets): `REVIEWER_API_KEY`, opsiyonel `REVIEWER_FALLBACK_API_KEY` (degerler buraya yazilmaz).
Variables: `REVIEWER_API_URL=https://100milionseek.top/v1/chat/completions`, `REVIEWER_MODEL=deepseek-v4.1-flash-free`, `REVIEWER_MAX_TOKENS=32768`; opsiyonel yedek `REVIEWER_FALLBACK_API_URL=https://api.eu.munito.ai/inference/v1/chat/completions`, `REVIEWER_FALLBACK_MODEL=deepseek-ai/deepseek-v4.1-flash-1214`. Yedek uc alan ya hep birlikte ya hic tanimlanmaz.
BOOTSTRAP: D-281 `.github/workflows/**` degistirdiginden kurulum PR'i Actions-kokenli kayitla yesillenemez; mevcut `claude`/`deepseek`/`human` bagimsiz review kaydiyla kapanir. `zorunlu=true` etkinlestirmesi ayri karar + ayri PR ister.

## CIKTI
Dosya satir+SHA256 raporu; commit/verify/denetim BUILDER isi degildir. Merge kullanicinindir.
