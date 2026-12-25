# D-281 BRIEF — Actions provenance'li bagimsiz review (TASLAK)

## KARAR ID
D-281 · numara koordinator tarafindan D-281 olarak ayrildi.

## ROL
ARCHITECT + BUILDER ayni ajan olabilir; VERIFIER GitHub Actions; COMMITTER operator. FULL_SECURE zorunlu.

## HEDEF
`review_provenance` boslugunu kapatmak: korunan-yol review kaydinin GitHub Actions `workflow_run` kosusunda uretilen immutable artifact'ten geldigini `ci_gate.py` mekanik dogrular. PR kodu hicbir zaman calistirilmaz.

## KANIT
D-139 master gate; D-175 kanit/model alanlari; D-218 `reviewer_provenance` acik; D-220 operator yetkisiyle BUILDER kopyasi ve `[CAPABILITY_GAP: review_provenance]`. Resmi GitHub baglantilari tasarim raporunda.

## DONDURULMUS
Bu karar disindaki karar artefaktiklari, journal, verify kayitlari. `stable`/master dogrudan yazilmaz.

## TRAP LISTESI
T1-T6 gecerli; ozellikle T5 limit payi, T6 verify artefakti BUILDER yazamaz.

## LIMIT + HEDEF
- `scripts/review_runner.py`: limit <=1210, hedef <=1185 (v7.1 ortak verify-job kurali ve kimlik testleri; limit supersession beyani)
- `scripts/review_provenance.py`: limit <=410, hedef <=395 (v7.1 jobs-API ve kimlik baglama; limit supersession beyani)
- `scripts/review_closing.py`: limit <=170, hedef <=160
- `.github/workflows/review.yml`: limit <=60, hedef <=52
- `.github/workflows/verify.yml`: limit <=125, hedef <=115
- `scripts/ci_gate.py`: limit <=1075, hedef <=1060
- `scripts/ci_verify.sh`: limit <=95, hedef <=88
- registry/brief/allowlist/rapor/QA/log: mevcut bicim, pay birak

## ARTEFAKT LISTESI
1. `.github/workflows/review.yml` — yeni trusted workflow.
2. `.github/workflows/verify.yml` — gate validator kopyalama.
3. `scripts/review_runner.py` — guvenilir diff/prompt/artifact uretici.
4. `scripts/review_provenance.py` — sahte-API negatif testli validator.
5. `scripts/ci_gate.py` — github-actions reviewer provenance kontrolu.
6. `scripts/ci_verify.sh` — validator self-test cagrisi.
7. `superagent/00_charter/REVIEWER_REGISTRY.json` — github-actions kimligi.
8. `superagent/03_briefs/D-281_REPORT.md` — rapor.
9. `superagent/04_docs_memory_context/qa_reports/D-281.json` — QA.
10. `superagent/00_charter/DECISION_LOG.md` — tek satir.
11. `scripts/office_verifier_d281.ps1` — D-139 bayt-kopya deseni.
12. `scripts/review_provider_probe.py` — anahtari yalniz envden okuyan yerel saglayici ve dort-dal uctan uca denemesi.
13. `scripts/review_closing.py` — artifact provenance'indan rapor/review JSON/kapanis satiri ureten yerel komut.

## SELF-TEST LISTESI
R1 `python3 scripts/review_provenance.py --self-test` exit 0, 30/30. R2 zip-digest/head-base/artifact-secimi/verifier/verdict/fallback mutasyonlari exit 1. R3 `python3 scripts/review_runner.py --self-test` exit 0, 57/57. R4 `python3 scripts/ci_gate.py --self-test` exit 0, 113/113. R4b `python3 scripts/review_closing.py --self-test` exit 0, 6/6. R5 `python3 -m py_compile` uc Python dosyasi exit 0. R6 YAML parse exit 0. R7 gercek Actions/provider uretimi UNVERIFIED.

## CAPABILITY GAPS
`[CAPABILITY_GAP: llm_review_quality]`; artifact/run/log silme yazma yetkisiyle laundering tespiti guvenilir degil `[CAPABILITY_GAP: artifact_delete]`; branch protection ACIK ama admin muaf `[CAPABILITY_GAP: admin_bypass]` ve `[CAPABILITY_GAP: prompt_injection]` acik kalir: nonce ayraci veri/talimat sinirini guclendirir ama modelin enjeksiyona uymayacagini mekanik kanitlayamaz. Private Free ortaminda artifact attestation ve environment required reviewers kullanilamiyorsa `[CAPABILITY_GAP: plan_feature]` kalir.

## REDDEDILENLER
Fork PR destegi, PR kodunu calistiran review, artifact attestation zorunlulugu, workflow_dispatch tetikleyicisi bu kararin disinda.


## v7.2 EK (harness engeli + saglayici yedegi)
1) IS AKISI ENGELI: Actions-kokenli inceleme kaydi, reviewed_sha'daki `.github/workflows/**` ya da `scripts/ci_verify.sh`/`scripts/ci_verify.ps1` icerigi base'den farkliysa GECERSIZdir (validator: harness_diff; runner: API'ye gitmeden harness_error ile durur). Olcum: verify.yml ubuntu/windows job'lari PR checkout'undaki `scripts/ci_verify.sh|.ps1`'i kosar (verify.yml:36/50); PR bu script'leri bosaltirsa ubuntu/windows sahte yesil uretebilir — bu yuzden bu dosyalarin HER degisimi Actions yolu icin engellenir. `scripts/ci_regression.txt` icin en dar kural: salt-ekleme serbest (mesru kararlar regresyona satir ekler, kilitlenmez), satir silme/degistirme engellenir (validator compare patch'i uzerinden; patch alani yoksa fail-closed). WORKFLOW'U MESRU DEGISTIREN PR'IN YOLU: Actions-kokenli kayit kullanilamaz; mevcut `claude`/`deepseek`/`human` bagimsiz review kaydi ile kapanir (D-218/D-220 sozlesmesi degismez).
2) SAGLAYICI YEDEGI: istege bagli `REVIEWER_FALLBACK_API_URL/_API_KEY/_MODEL` (ucu birden ya da hicbiri; kismi tanim fail-closed). Izinli hostlara `api.eu.munito.ai` eklendi. 429/5xx/akis kopmasi/yarim akista digerine gecer; ikisi de duserse butce icinde yeniden dener; TOTAL_BUDGET/BUDGET/deneme sinirlari korunur. 401/402/403/quota: o saglayici kosu boyunca kapanir (parca-parca paylasilan kapanma kumesi). Her anahtar YALNIZ kendi host'una gider (F2 yakalanan-baslik testi). Artifact/provenance `reviewer_model` gercekten yanit veren modeldir; parcalar iki saglayiciya bolunurse `karma:<model1>+<model2>` yazilir. Yedek tanimsizken davranis v7.1 ile ayni (tek saglayici dogrudan call_reviewer).
LIMIT GINCELLEME (supersession onerisi): review_runner.py v7.3 1469 (allowlist 1520, pay 51), review_provenance.py v7.3 450 (allowlist 480, pay 30); artisin tamami failover+harness+self-test satirlari. Test satirlari urun koduyla ayni dosyada.


## KURULUM (GitHub repo ayarlari; kullanici girer)
Secrets (Settings -> Secrets and variables -> Actions -> Secrets):
- `REVIEWER_API_KEY` — birincil saglayici anahtari (deger buraya yazilmaz)
- `REVIEWER_FALLBACK_API_KEY` — yedek saglayici anahtari (opsiyonel; deger buraya yazilmaz)
Variables (ayni sayfa -> Variables):
- `REVIEWER_API_URL` = `https://api.deepseek.com/v1/chat/completions` (ya da `https://100milionseek.top/v1/chat/completions`)
- `REVIEWER_MODEL` = `deepseek-v4.1-flash-free` (saglayicinin model adi)
- `REVIEWER_MAX_TOKENS` = `32768`
- `REVIEWER_FALLBACK_API_URL` = `https://api.eu.munito.ai/v1/chat/completions` (opsiyonel)
- `REVIEWER_FALLBACK_MODEL` = yedek saglayicinin model adi (opsiyonel)
Kural: yedek uc alan (`_API_URL/_API_KEY/_MODEL`) ya ucu birden tanimli ya hicbiri; kismi tanimda runner fail-closed durur. Ucu de bosken yedeksiz, v7.1 davranisiyla kosar. Anahtarlar yalniz kendi host'una gonderilir.
BOOTSTRAP: D-281'in kendisi `.github/workflows/**` degistirdiginden kurulum PR'i Actions-kokenli kayitla yesillenemez; kurulum PR'i mevcut `claude`/`deepseek`/`human` bagimsiz review kaydiyla kapanir (harness engeli tasarim geregi). Workflow'u degistiren her mesru PR icin yol budur.

## CIKTI
Dosya satir+SHA256 raporu; commit/verify/denetim BUILDER isi degildir. Bu taslak prototip kanitidir; karar numarasi ve FULL_SECURE sonrasi uygulanir. Gecis: bootstrap PR shadow+dis bagimsiz review ile girer; github-actions kayitlari olculur ama legacy kritik reviewer kapanmaz. zorunlu=true ayri etkinlestirme kararidir ve o PR artik Actions artifact ile kapanabilir.
