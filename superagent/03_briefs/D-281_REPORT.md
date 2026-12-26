# D-281 RAPOR — review provenance + enforcement + authoritative gate

Hedef: PR'in yazamayacagi bir kimlikten `agentos-gate` sonucu uretmek, operator onayini provenance'i dogrulanmis artifact raporunun hash'ine baglamak ve D-281/D-282/D-283 kapsamini tek kararda birlestirmek. Bu rapor bagimsiz inceleme sonucu UYDURMAZ; `qa_reports/D-281-review.json` bilincli yazilmadi.

## Dosya tablosu (satir / sha256-ilk16 / yol; rapor kendi hash'ini icermez)
| satir | sha256 | yol |
|---|---|---|
| 54 | 50b4f0f3172b22f8 | .github/workflows/authoritative-gate.yml |
| 72 | 3b518dd0d1b5b2a6 | .github/workflows/review.yml |
| 121 | 2ac128d385849550 | .github/workflows/verify.yml |
| 359 | c1040de74000693c | scripts/authoritative_gate.py |
| 1086 | f796afb954b9efd7 | scripts/ci_gate.py |
| 93 | c1b322695d6a96ea | scripts/ci_verify.sh |
| 304 | cc5f037513fb07f1 | scripts/github_app_check.py |
| 121 | 6bbddf18d78f2d5d | scripts/office_verifier_d281.ps1 |
| 121 | 1657775d58975869 | scripts/office_verifier_d282.ps1 |
| 168 | 274ab63e291030cd | scripts/review_bootstrap.py |
| 163 | d70ca4906ae6a4b7 | scripts/review_closing.py |
| 68 | 81281b6244899750 | scripts/review_harness.py |
| 853 | 0db766b88580d883 | scripts/review_provenance.py |
| 56 | bacb93a310a0c553 | scripts/review_provenance_testkit.py |
| 136 | 76e3a96c4966dbb9 | scripts/review_provider_probe.py |
| 1575 | bd4001945c8a1b9e | scripts/review_runner.py |
| 365 | a9bb74577e1eb0a0 | superagent/00_charter/DECISION_LOG.md |
| 12 | ea4059a6705ccbce | superagent/00_charter/REVIEWER_REGISTRY.json |
| 96 | 6d22d9ddd74eb970 | superagent/00_charter/ROLE_SEPARATION.md |
| 123 | 58c37024edfcd8a4 | superagent/03_briefs/D-281_BRIEF.md |
| 47 | c950da2761e7bc89 | superagent/03_briefs/D-281_OPERATOR_KURULUM.md |
| 63 | 6600cd95977503b7 | superagent/03_briefs/D-281_allowlist.json |
| 82 | c3d8bf270440e6c2 | superagent/03_briefs/D-282_BRIEF.md |
| 77 | bf35678b719b8dec | superagent/03_briefs/D-282_REPORT.md |
| 52 | cf1cce14f10660c6 | superagent/03_briefs/D-282_allowlist.json |
| 61 | a1e4d9f7582862c8 | superagent/03_briefs/D-283_GATE_APP_TASLAK.md |
| 42 | edbeb2b6bc1d5d07 | superagent/03_briefs/TASLAK_D281_D282_BIRLESIK.md |
| 17 | 9453913b2f36eab1 | superagent/04_docs_memory_context/qa_reports/D-281.json |
| 17 | 38c0ee755771bd42 | superagent/04_docs_memory_context/qa_reports/D-282.json |

## Uygulanan kapsam
1. Authoritative gate: `.github/workflows/authoritative-gate.yml` yalniz default-branch tanimindan kosar; `workflow_run` (verify/review completed) ve `workflow_dispatch` tetiklenir. Job `environment: gate` kullanir ve workflow master checkout eder. PR kodu checkout edilmez/calistirilmaz; yalniz git nesnesi ve diff olarak okunur.
2. Olcum master'daki `ci_gate.py`, `review_provenance.py`, `review_bootstrap.py` ve `review_harness.py` uzerinden yapilir. Sonuc `scripts/authoritative_gate.py` ile schema-1 JSON'a yazilir; fork PR, unexpected workflow, PR schema/base/head bozuklugu, git fetch/diff hatasi ve gate nonzero fail-closed'dur.
3. Taban-dal korumasi: check-run commit SHA'ya yazildigi icin compute yalniz `base_ref=master` iken success uretebilir. Master disi tabanda sonuc failure'dir ve summary "tabani master yapip workflow_dispatch ile yeniden kos" der. Write adimi da son API okumasında `base.ref == "master"` dogrular. Ayni SHA+dal icin birden cok acik PR commit-fallback'de fail-closed'dur.
4. Gercek ci_gate reprosu: authoritative self-test G22, uretim `run_ci_gate` fonksiyonu ve gercek `ci_gate` subprocess'i ile ayni SHA'nin `taban`'a karsi PASS, master'a karsi FAIL oldugunu olcer; compute guard bu PASS'i success check'e donusturmez. Eski `gate` job'unda ayni zafiyet vardir fakat PR-controlled oldugu icin guvenlik anlaminda kucuk duzeltme yoktur; `gate_job_spoof` acik kalir.
5. Check yazimi `scripts/github_app_check.py` ile ozel GitHub App installation token'indan yapilir. JWT stdlib JSON + openssl RS256; private key argv'ye, loga ya da kalici dosyaya yazilmaz, openssl `/dev/stdin`'den okur. App ID `/app` cevabiyla esitlenmezse token kullanilmaz. JWT `exp=now+540`.
6. `agentos-gate` check-run'i yalniz `success`/`failure` yazilir; `neutral`/`skipped` reddedilir. Yazmadan once PR head ve base yeniden okunur; head degisti/kapandi/base master degilse success yazilmaz ve ayni head'deki eski app-owned sonuclar failure'a cekilir (merge edilmis PR haric). Ayni head'deki app-owned duplicate run'larin hepsi ayni sonuca PATCH edilir; liste eksikse/API hatasi/429/timeout/eksik key success yok. PATCH'lerden biri hata verse de kalanlar denenir. Workflow global concurrency kuyrugu `cancel-in-progress: false` kullanir.
7. PR/head cozulebildikten sonra fetch/gate/olcum hatasi artik sifir-SHA setup sonucu birakmaz; gercek head'e yazilacak failure result uretir. Trigger veya PR/head hic cozulemezse eski success kalabilir; bu gap acik birakildi.
8. `promote`: `AGENTOS_GATE_APP_ID` yoksa ya da sayisal degilse `stable` ilerlemez (ad-bazli `gate` yolu kaldirildi). Variable varsa ubuntu/windows success arti en son app-id-pinli `agentos-gate` success aranir; self-test G10 gercek betigi sahte `gh` ile kosar. Eski `gate` job'u bu PR'da kaldirilmadi.
9. Operator onayi: `RAPOR: <artifact rapor sha256 ilk16>` tam mantiksal satir olarak zorunlu; CRLF normalize edilir, trailing-space/uppercase/yok/yanlis/eski/birden cok farkli kod FAIL. Beklenen hash PR kaydindan veya committed rapor dosyasindan degil artifact zip `review.md` baytindan gelir. `ci_gate` bunu `BOOTSTRAP_RAPOR_SHA256=` olarak yazdirir; authoritative summary yalniz satir basindaki tek gecerli degeri kullanir, birden cok farkli/bozuk degerde kod gostermez. Artifact dogrulanmadiysa summary acikca "onaylamayin" der. YUKSEK>0 operator onayiyla bile acilmaz.
10. Runner prompt-injection riskini kapatmaz; PR'in ekledigi satirlarda verdict veya modele-talimat benzeri metinleri deterministik tarar ve job summary'de UYARI olarak gosterir. FAIL degildir; repo raporlari bu kaliplari mesru olarak icerir.
11. Harness kapsami: `.github/CODEOWNERS`, `tools/role_gate.py`, yeni authoritative helper'lar ve tum workflow dosyalari ortak `review_harness` kaynaginda korunur. `review.yml` master checkout eder ve `pull-requests: read` iznine sahiptir. `ci_verify.sh` artik authoritative helper self-test'lerini de kosar.
12. DECISION_LOG D-281 satiri dosyanin sonundadir; `56b7d3e` tabanina gore olcum `add_rows=1 del_rows=0` idi.

## App ID kaynak secimi
`AGENTOS_GATE_APP_ID` repo variable secildi. Neden: runtime'da registry/git-object degistirmeden operatorce rotate edilebilir, PR kodu tarafindan yazilamaz ve branch protection secimiyle ayni operator kontrol duzlemindedir. Registry alternatifi daha cok korunan kod diff'i gerektirirdi; repo variable'i bossa `stable` ilerlemez.

## Yigin PR etkisi
#118/#120 gibi master disi tabanli PR'lar authoritative success alamaz. Merge sirasinda taban master yapilip `workflow_dispatch` ile yeniden olculmeli ya da yigin bottom-up kapatilmalidir. Ayni SHA'li birden cok acik PR icin success yalniz master'a karsi olcumden uretilir; GitHub'un commit-duzeyi check'i diger PR'larda da gostermesi platform siniridir ve `base_retarget_lock` acik kalir.

## Resmi belge olcumleri
Kullanilan davranislar su resmi sayfalarla brief ve operator belgesine yazildi: `workflow_run`/`workflow_dispatch` default-branch davranisi, environment deployment branch, Checks API, check-suite/run grubu, branch protection required-check ve `app_id`, Reviews API. Bu oturumda gercek GitHub App, gercek check-run, gercek protection degisikligi veya gercek workflow kosusu yapilmadi; bu yuzden uctan uca GitHub davranisi UNVERIFIED.

## Test olcumleri (Linux, sahte API/saglayici; uretim fonksiyonlari)
- `python3 scripts/review_provenance.py --self-test`: 144/144 PASS.
- `python3 scripts/review_runner.py --self-test`: 87/87 PASS.
- `python3 scripts/ci_gate.py --self-test`: 122/122 PASS.
- `python3 scripts/review_bootstrap.py --self-test`: 30/30 PASS.
- `python3 scripts/review_harness.py --self-test`: 2/2 PASS.
- `python3 scripts/review_closing.py --self-test`: 6/6 PASS.
- `python3 scripts/review_provider_probe.py --self-test`: P1 PASS; probe schema 6 kullanir, schema 5 reddedilir.
- `python3 scripts/authoritative_gate.py --self-test`: 24/24 PASS.
- `python3 scripts/github_app_check.py --self-test`: 20/20 PASS.
- `python3 -m py_compile` ilgili 10 Python dosyasi: rc=0.
- `bash -n scripts/ci_verify.sh`: rc=0; authoritative/verify/review workflow `run` bloklari icin dogru girinti cikarimiyla `bash -n`: hepsi rc=0.
- `scripts/ci_regression.txt` dongusu: 34/34 modul PASS.
- `python3 scripts/ci_gate.py --root . --base 56b7d3e27b9519a1de73c9ff0e9003f9d807fc1c --head <bu-agac-temp-commit> --branch d-281-review-provenance`: rc=1; tek beklenen FAIL `qa_reports/D-281-review.json` yok.

## Mutasyon olcumu
`/tmp/d281_gate_mutations.py` uretim fonksiyonlarini sahte ag ile kullanir; dogrulama stub'lanmaz. Son kosu: `OZET killed=42 survived=0 total=42`. Cikti sha256 `0000ad1c95c41092c1db5d74c1cd0d1f4692fcc2f37c0879a7efb120c064030d`; betik sha256 `536211dff4ccab7a1850a21be1ce5522db6f96dc09d316a9740cf51309ce7d08`. Kapsam: neutral/skipped, head-race, base-ref compute/write guard, ayni-SHA coklu PR, stale-failure head yazimi, JWT exp, update/filter, key argv/stdin, app-id/token/liste eksigi, fork/unexpected workflow/gate-rc, workflow key/master/promote/concurrency/permission mutasyonlari, RAPOR hash kosullari, artifact-hash aktarimi/fallback, YUKSEK-onay reddi, harness tanimlari ve injection scanner.

## Acik bulgu ve gap'ler
O-2..O-6 ve D-2 davranis degisikligi olmadan acik birakildi. B-1/D-2: `tools/agent_loop.py`, `tools/eval_runner.py`, `tools/respan_microtest.py` protected listesinde yok; ayri karar gerekir. `[CAPABILITY_GAP: review_provenance]`, `[CAPABILITY_GAP: prompt_injection]`, `[CAPABILITY_GAP: gate_job_spoof]`, `[CAPABILITY_GAP: llm_review_quality]`, `[CAPABILITY_GAP: artifact_delete]`, `[CAPABILITY_GAP: empty_change_verdict_shopping]`, `[CAPABILITY_GAP: base_retarget_lock]`, `[CAPABILITY_GAP: admin_bypass]`, `[CAPABILITY_GAP: private_zero_cost_review_isolation]`, `[CAPABILITY_GAP: long_pr_review_lock]`, `[CAPABILITY_GAP: review_scan_availability]`, `[CAPABILITY_GAP: agentos_gate_stale_success]` acik. Stale-success metni daraltildi: PR/head cozulen olcum hatasi failure olur; trigger/PR cozulememesi, write key/API yoklugu, ve onay geri cekme/changes-request sonrasi yeni kosu olmamasi acik kalir.

## Operator kurulum/rollback
`D-281_OPERATOR_KURULUM.md` sira zorunludur: once PR merge, sonra App+`gate`/`review` environment ve secret'lar, sahte check/eski-SHA/environment-erisim/yanlis RAPOR/master-disi-taban negatifleri, ancak sonra zorunlu check `agentos-gate` + App ID'ye cevrilir. Protection API ciktisi tarih+master SHA ile O-6 kabul kaniti olarak kaydedilecek. Geri alma eski zorunlu-check duzeni + secret silme/App uninstall veya key rotation + PR revert'idir.

## Ilk PR bootstrap durumu
Bu PR master'in eski kapisiyla olculur; authoritative workflow ve yeni bootstrap ancak merge sonrasi master tanimindan kosabilir. Bu mekanizmanin kendini onaylamasi degildir. Bagimsiz review kaydi uydurulmadi; operatorun bilincli karari ve koordinatorun kosacagi bagimsiz inceleme gerekir. Merge kullanicinindir.

## TRAP / durustluk
Test gevsetilmedi; test sayisi azaltilmadi. Push/PR/merge/App olusturma/secret/ayar/gercek API/paket kurulumu yapilmadi. Node/Windows/gercek Actions/gercek attestation/environment secret izolasyonu/gercek GitHub App/check-run/branch protection UNVERIFIED.
