# D-281 RAPOR — review provenance v7.4 (golge mod + artifact silme fail-closed)

Hedef: Actions `workflow_run` artifact provenance'ini mekanik olcmek; PR kodunu calistirmamak. v7.4 DeepSeek c0d6ff4 incelemesindeki Y-1/Y-2 ve B2 olcumlerine yanittir. Actions kaydi golge moddadur; korunan yolu tek basina acmaz. Bu rapor v7.4 icin bagimsiz inceleme sonucu UYDURMAZ.

## Dosya tablosu (satir / sha256-ilk16 / yol)
| satir | sha256 | yol |
|---|---|---|
| 55 | bc7e80d4c5ba5df4 | .github/workflows/review.yml |
| 111 | d022fb8eebd7b267 | .github/workflows/verify.yml |
| 1518 | e045cf45a673a532 | scripts/review_runner.py |
| 478 | 5603782b19dcc214 | scripts/review_provenance.py |
| 163 | 84f4b5c11c0347 | scripts/review_closing.py |
| 132 | 3a324ec216c57647 | scripts/review_provider_probe.py |
| 1068 | cbfadddfa8f4ad02 | scripts/ci_gate.py |
| 88 | 41bfa48d81bb78f4 | scripts/ci_verify.sh |
| 121 | 6bbddf18d78f2d5d | scripts/office_verifier_d281.ps1 |
| 12 | fe60059f5558c443 | superagent/00_charter/REVIEWER_REGISTRY.json |
| 61 | be91ec019415af44 | superagent/03_briefs/D-281_BRIEF.md |
| 40 | c742978a7c02f1b0 | superagent/03_briefs/D-281_allowlist.json |
| 17 | 1ef6484ac671ade0 | superagent/04_docs_memory_context/qa_reports/D-281.json |
| 363 | cd2e4df212f33c76 | superagent/00_charter/DECISION_LOG.md |

## v7.4 uygulanan duzeltmeler
1. B2 failover: `Retry-After` artik `ReviewError.retry_after` ile failover katmanina tasir; saglayici bazli `not_before`, yoksa 60/180 artan bekleme, diger saglayiciya hemen gecis, butceye sigmayan bekleyiste anlamli fail-closed. Tek-saglayici yolu degismez. Kapanis yollari modele gonderilmez; manifestte yalniz olgu olarak bildirilir.
2. Y-1 golge mod: `ci_gate.py` kritik PR'da `reviewer=github-actions` ve `zorunlu=false` ise FAIL verir. Negatif test AP1: Actions kaydi + korunan yol + golge -> FAIL. AP7 `zorunlu=true` fixture'i provenance OK iken PASS kalir. Y-1 kapandi denmez; etkisi golge modla sinirli, `[CAPABILITY_GAP: prompt_injection]` acik.
3. Y-2 artifact silme: `review.yml` run-name'e kaynak head SHA yazilir. Validator ayni SHA'li success review run'larini tarar; artifact-ureten run'da canli exact-name artifact yoksa/expired ise FAIL, onceki attempt success sonrasi rerun artifact'i varsa FAIL. Kapanis adimi `skipped` olan mesru skip/reuse run'i artifact uretmedigi icin PASS kalir.

## Test olcumleri (Linux, sahte API/saglayici)
- `python3 scripts/review_provenance.py --self-test`: 47/47 PASS; N34 silinmis artifact FAIL, N35 expired artifact FAIL, N36 onceki success attempt rerun FAIL, P9/P10/P11 mesru skip/artifact/failed-rerun PASS; N37 run-name SHA tasimiyor FAIL.
- Mutasyon: `review_run_artifact_missing` kontrolu kaldirilan kopya `rc=1`, N34/N35 FAIL, toplam 45/47; kontroller teste bagli.
- `python3 scripts/review_runner.py --self-test`: 81/81 PASS.
- `python3 scripts/ci_gate.py --self-test`: 113/113 PASS.
- `python3 scripts/review_closing.py --self-test`: 6/6 PASS; C5 zorunlu=true fixture, golge-mod red testi ci_gate AP1.
- Tam `scripts/ci_regression.txt`: 34/34 PASS (ayrinti teslim raporunda).
- `ci_gate --base 65afb9cb`: son commit sonrasinda teslim raporunda; beklenen tek neden bagimsiz inceleme kaydinin olmamasi.
- Node/Windows/gercek API/gercek Actions: bu VM'de node yok; UNVERIFIED.

## O/D bulgularinin olcumu
- O-1 ORTA: gate yalniz pull_request kosar (`verify.yml:51-52`); push'ta `ci_gate.py:629-631` bilincli PASS. Direct-push sonrasi PR baglami olmadigi icin kucuk workflow duzeltmesi anlamli denetim uretmez; stable promote direct-push'u reddeder (`verify.yml:99-103`). Branch protection esas kontrol, admin muafiyeti `[CAPABILITY_GAP: admin_bypass]`.
- O-2 ORTA: Private Free ortamda artifact attestation/environment required reviewers yok; golge mod etkiyi sinirlar ama plan ozelligi gap'i kalir `[CAPABILITY_GAP: plan_feature]`.
- D-1 DUSUK: teknik olarak yanlis bulgu. `verify.yml:74-79` validator'i `$RUNNER_TEMP/review_provenance.py` olarak kopyalar; `ci_gate.py:341` validator'i kendi dizininden (ayni `$RUNNER_TEMP`) yukler. Kopya olu degil, degisiklik yapilmadi.
- D-2 DUSUK: zorunlu=true gelecekte harness-degistiren PR'lari kilitleyebilir; isletim kurali brief'e yazildi. Harness degisikligi zaten harness_diff ile claude/deepseek/human ister; kod degisikligi gerekmedi.
- D-3 DUSUK: builder/builder_model PR beyanindan okunur (`review_runner.py:34-54`); commit author/API actor da yazarin secimi olabildigi icin kucuk guvenilir duzeltme yok. PR-beyanli kimlik gap'i acik.

## Acik gap'ler
`[CAPABILITY_GAP: prompt_injection]` acik; etkisi golge modla sinirli. `[CAPABILITY_GAP: artifact_delete]` acik: run'in KENDISI silinirse gorunmez, log silme ayri zayiflik, success run listesi 100'u asarsa fail-closed/operasyonel sinir, run-name yalniz head SHA tasidigi icin ayni head/farkli base muhafazakar over-block uretebilir. `[CAPABILITY_GAP: admin_bypass]`, `[CAPABILITY_GAP: plan_feature]`, `[CAPABILITY_GAP: llm_review_quality]`, builder kimliginin PR-beyanli olmasi acik.

## TRAP / durustluk
Test gevsetilmedi. Bagimsiz inceleme v7.4 icin yapilmadi; DeepSeek c0d6ff4 raporu onceki uc icin girdi olarak kullanildi. commit/verify/denetim BUILDER isi degildir; merge kullanicinindir.
