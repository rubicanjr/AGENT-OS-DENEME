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

## CIKTI
Dosya satir+SHA256 raporu; commit/verify/denetim BUILDER isi degildir. Bu taslak prototip kanitidir; karar numarasi ve FULL_SECURE sonrasi uygulanir. Gecis: bootstrap PR shadow+dis bagimsiz review ile girer; github-actions kayitlari olculur ama legacy kritik reviewer kapanmaz. zorunlu=true ayri etkinlestirme kararidir ve o PR artik Actions artifact ile kapanabilir.
